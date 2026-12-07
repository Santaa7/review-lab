"""Review one pure Python permission function against an owner-confirmed access matrix."""
import argparse
import ast
import concurrent.futures
import difflib
import hashlib
import html
import itertools
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import zipfile

from review import model_call

LIMIT = 256 * 1024
SKIP = {".git", ".venv", "venv", "__pycache__", "node_modules", "build", "dist"}


class Unsupported(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate key in intent")
        result[key] = value
    return result


def load_intent(path):
    data = read_limited(path)
    intent = json.loads(data, object_pairs_hook=unique_keys)
    if not isinstance(intent, dict) or set(intent) != {"function", "roles", "actions", "allow"}:
        raise ValueError("Intent needs function, roles, actions and allow")
    name = intent["function"]
    if not isinstance(name, str) or not name.isidentifier():
        raise ValueError("Invalid function name")
    for key in ("roles", "actions"):
        values = intent[key]
        if not isinstance(values, list) or not 1 <= len(values) <= 32:
            raise ValueError("List 1 to 32 roles and actions")
        if not all(isinstance(v, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,60}", v) for v in values):
            raise ValueError("Use short identifiers for roles and actions")
        if len(values) != len(set(values)):
            raise ValueError("Duplicate role or action")
    pairs = list(itertools.product(intent["roles"], intent["actions"]))
    grants = intent["allow"]
    if not isinstance(grants, list) or any(not isinstance(p, list) or tuple(p) not in pairs for p in grants):
        raise ValueError("Invalid grant in intent")
    if len(grants) != len(set(map(tuple, grants))):
        raise ValueError("Duplicate grant")
    return intent, pairs, set(map(tuple, grants))


def read_limited(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("File exceeds 256 KiB")
    return data


def sources(project):
    if project.is_symlink():
        raise ValueError("Select a regular project directory or ZIP")
    if project.is_dir():
        def fail(error):
            raise error
        count = 0
        for root, dirs, files in os.walk(project, onerror=fail):
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP)
            count += len(dirs) + len(files)
            if count > 4096:
                raise ValueError("Project exceeds 4096 entries")
            for name in sorted(files):
                if name.endswith(".py") and not name.startswith("."):
                    p = Path(root) / name
                    yield p.relative_to(project).as_posix(), read_limited(p)
        return
    if project.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("ZIP exceeds 16 MiB")
    with zipfile.ZipFile(project) as z:
        if len(z.infolist()) > 4096:
            raise ValueError("ZIP exceeds 4096 entries")
        for info in z.infolist():
            name = info.filename
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name:
                raise ValueError("Invalid path in ZIP")
            if any(part.startswith(".") or part in SKIP for part in path.parts):
                continue
            if not info.is_dir() and path.suffix == ".py":
                if stat.S_ISLNK(info.external_attr >> 16) or info.file_size > LIMIT:
                    raise ValueError("Unsupported ZIP member")
                with z.open(info) as f:
                    raw = f.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise ValueError("ZIP member exceeds limit")
                yield path.as_posix(), raw


def locate(project, name):
    matches = []
    seen = set()
    total = 0
    for path, raw in sources(project):
        total += len(raw)
        if total > 4 * 1024 * 1024 or len(seen) >= 256:
            raise Unsupported("Snapshot exceeds the supported Python source budget")
        if path in seen or not re.fullmatch(r"[\w./ -]+", path):
            raise Unsupported("Ambiguous or unsupported source path")
        seen.add(path)
        try:
            module = ast.parse(raw.decode("utf-8"), filename=path)
        except (UnicodeError, SyntaxError) as exc:
            raise Unsupported(f"Cannot parse Python file {path}") from exc
        for item in module.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == name:
                matches.append((path, raw, module, item))
    if len(matches) != 1:
        raise Unsupported(f"Expected one top-level function named {name}, found {len(matches)}")
    path, raw, module, fn = matches[0]
    # A pure policy module excludes reassignment, imports and import-time behavior.
    body = strip_doc(module.body)
    if len(body) != 1 or not isinstance(fn, ast.FunctionDef):
        raise Unsupported("Put the selected function in a standalone pure policy module")
    return path, raw, fn


def strip_doc(body):
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        return body[1:]
    return body


def predicate(fn):
    args = fn.args
    params = [p.arg for p in args.args]
    if params not in (["role", "tool"], ["role", "action"]):
        raise Unsupported("Expected (role, tool) or (role, action). Confirm parameter order before review.")
    body = strip_doc(fn.body)
    if (len(params) != 2 or args.posonlyargs or args.defaults or args.kwonlyargs or args.vararg
            or args.kwarg or fn.decorator_list or len(body) != 1 or not isinstance(body[0], ast.Return)):
        raise Unsupported("Expected two positional arguments and one return expression")
    expr = body[0].value
    def interpret(node):
        """Build decisions directly from allowed AST nodes, without running source."""
        if isinstance(node, ast.Constant) and type(node.value) is bool:
            return lambda pair: node.value
        if isinstance(node, ast.BoolOp):
            children = [interpret(child) for child in node.values]
            combine = all if isinstance(node.op, ast.And) else any
            return lambda pair: combine(child(pair) for child in children)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            child = interpret(node.operand)
            return lambda pair: not child(pair)
        if (isinstance(node, ast.Compare) and len(node.ops) == 1
                and isinstance(node.left, ast.Name) and node.left.id in params):
            index = params.index(node.left.id)
            op, right = node.ops[0], node.comparators[0]
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(right, ast.Constant) and type(right.value) is str:
                positive = isinstance(op, ast.Eq)
                return lambda pair: (pair[index] == right.value) == positive
            if isinstance(op, (ast.In, ast.NotIn)) and isinstance(right, (ast.Tuple, ast.List, ast.Set)):
                if all(isinstance(v, ast.Constant) and type(v.value) is str for v in right.elts):
                    values = frozenset(v.value for v in right.elts)
                    positive = isinstance(op, ast.In)
                    return lambda pair: (pair[index] in values) == positive
        raise Unsupported("Predicate uses logic outside supported boolean and string comparisons")

    if expr is None or sum(1 for _ in ast.walk(expr)) > 4096:
        raise Unsupported("Missing or oversized predicate")
    if len(set(params)) != 2 or getattr(fn, "type_params", []):
        raise Unsupported("Expected two distinct parameters and no generic type parameters")
    for annotation in [fn.returns, *(arg.annotation for arg in args.args)]:
        if annotation and (not isinstance(annotation, ast.Name) or annotation.id not in {"str", "bool"}):
            raise Unsupported("Only simple str and bool annotations are supported")
    decide = interpret(expr)
    return expr, params, decide


def corrected_source(raw, expr, params, bad):
    lines = raw.splitlines(keepends=True)
    start = sum(map(len, lines[:expr.lineno-1])) + expr.col_offset
    end = sum(map(len, lines[:expr.end_lineno-1])) + expr.end_col_offset
    original = raw[start:end].decode()
    for expected in (False, True):
        terms = [f"({params[0]} == {role!r} and {params[1]} == {action!r})"
                 for role, action, wanted in bad if wanted == expected]
        if terms:
            group = " or ".join(terms)
            original = f"(({original}) and not ({group}))" if not expected else f"(({original}) or ({group}))"
    return raw[:start] + original.encode() + raw[end:]


def analyze(project, intent_path):
    intent, pairs, grants = load_intent(intent_path)
    path, raw, fn = locate(project, intent["function"])
    expr, params, decide = predicate(fn)
    before = {p: decide(p) for p in pairs}
    bad = [(r,a,(r,a) in grants) for r,a in pairs if before[r,a] != ((r,a) in grants)]
    candidate = corrected_source(raw, expr, params, bad) if bad else raw
    fixed = next(n for n in ast.parse(candidate.decode("utf-8")).body if isinstance(n, ast.FunctionDef))
    _, _, after = predicate(fixed)
    rows = [dict(role=r, action=a, expected=(r,a) in grants, original=before[r,a], candidate=after((r,a)))
            for r,a in pairs]
    if any(row["candidate"] != row["expected"] for row in rows):
        raise Unsupported("Candidate failed verification")
    unlisted = outside_intent(intent, after)
    diff_lines = difflib.unified_diff(raw.decode().splitlines(True), candidate.decode().splitlines(True),
                                        fromfile="a/"+path, tofile="b/"+path)
    diff = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n" for line in diff_lines)
    return dict(schema_version=1, intent=intent,
                intent_sha256=digest(json.dumps(intent, sort_keys=True).encode()),
                status="Verified predicate repair" if bad else "Matches declared intent",
                path=path, line=expr.lineno, function=fn.name, source_sha256=digest(raw),
                candidate_sha256=digest(candidate), checks=rows, unlisted=unlisted, diff=diff), candidate


UNLISTED_ROLE = "__review_lab_unlisted_role__"
UNLISTED_ACTION = "__review_lab_unlisted_action__"


def outside_intent(intent, decide):
    """Report whether the candidate allows a role or action the intent never lists.

    Repairs change declared pairs only, so behavior outside the table is carried over.
    A sentinel name stands for any role or action that the code does not mention.
    """
    roles, actions = intent["roles"], intent["actions"]
    return dict(
        role=any(decide((UNLISTED_ROLE, a)) for a in actions),
        action=any(decide((r, UNLISTED_ACTION)) for r in roles) or decide((UNLISTED_ROLE, UNLISTED_ACTION)),
    )


def unlisted_note(unlisted):
    allowed = [name for name in ("role", "action") if unlisted.get(name)]
    if not allowed:
        return "Unlisted roles and actions are denied by the candidate."
    return ("Warning: the candidate still allows an unlisted " + " and an unlisted ".join(allowed) +
            ". Review Lab only changes declared pairs. Add the missing names to the intent or deny them in code.")


def agent_notes(result):
    material = {"function": result["function"], "checks": result["checks"]}
    worker = os.getenv("REVIEW_MODEL", "claude-sonnet-5-5")
    lead = os.getenv("LEAD_MODEL", "claude-opus-5-5")
    jobs = ["Describe excess grants in this permission matrix. Cite role and action.",
            "Check required workflows and regressions. Cite role and action."]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(model_call, worker, job, material) for job in jobs]
        outputs = [f.result() for f in futures]
    conclusion, usage = model_call(lead, "Reconcile these reviews against the supplied decision table. "
                                  "Describe scope and uncertainty in three sentences.",
                                  {"evidence": material, "reviews": [t for t,_ in outputs]})
    return {"reviews":[t for t,_ in outputs], "summary":conclusion,
            "usage":[u for _,u in outputs]+[usage]}


def render(r):
    e = html.escape
    def decision(value):
        return "Allow" if value else "Deny"
    rows = "".join("<tr>" + "".join("<td>"+e(str(v))+"</td>" for v in
        [c["role"], c["action"], decision(c["original"]), decision(c["candidate"]), decision(c["expected"])])
        + "</tr>" for c in r.get("checks", []))
    notes = r.get("agent_notes", {}).get("summary", "Offline review")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>Review Lab | Source review</title><style>body{background:#f4f4ee;color:#183431;font:16px/1.55 system-ui;
    max-width:900px;margin:40px auto;padding:0 20px}h1{font:42px Georgia}table{border-collapse:collapse;background:white}
    td,th{padding:8px 14px;border-bottom:1px solid #ccc;text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere;
    background:white;padding:18px}main{overflow-x:auto}</style><main><header>Review Lab / Python source review</header>""" + (
        f"<h1>{e(r['status'])}</h1><p>{e(r.get('reason',''))}</p>" +
        (f"<p>{e(r['path'])}, line {r['line']} · {e(r['function'])}</p><table><tr><th>Role</th><th>Action</th>"
         f"<th>Original</th><th>Candidate</th><th>Expected</th></tr>{rows}</table>"
         f"<p>{e(unlisted_note(r.get('unlisted', {})))}</p>" if rows else "") +
        (f"<h2>Proposed patch</h2><pre>{e(r['diff'])}</pre>" if r.get("diff") else "") +
        (f"<h2>Model commentary (unverified)</h2><p>{e(notes)}</p>" if "agent_notes" in r else "<p>Offline review</p>") +
        "<footer>Evidence covers the selected predicate and declared role/action pairs. "
        "Route wiring and caller identity require application tests.</footer></main></html>")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("intent", type=Path)
    p.add_argument("--out", required=True, type=Path, help="New output directory outside the source project")
    p.add_argument("--swarm", action="store_true", help="Send decision matrix to Anthropic for commentary")
    p.add_argument("--check", action="store_true", help="Exit 1 if the original has a mismatch")
    args = p.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.parent.is_dir() or args.project.resolve() in out.parents:
        p.error("Choose a new output directory outside the input with an existing parent")
    if args.swarm and not os.getenv("ANTHROPIC_API_KEY"):
        p.error("Set ANTHROPIC_API_KEY for optional model commentary")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/"report"
        stage.mkdir()
        try:
            result, candidate = analyze(args.project, args.intent)
        except (Unsupported, SyntaxError, RecursionError) as exc:
            result = {"status":"Needs review", "reason":str(exc)}
        if result.get("diff"):
            (stage/"candidate.py").write_bytes(candidate)
            (stage/"repair.patch").write_text(result["diff"])
        if args.swarm and "checks" in result:
            try:
                result["agent_notes"] = agent_notes(result)
            except (OSError, KeyError, ValueError, TypeError) as exc:
                result["agent_notes"] = {"summary":f"Model commentary unavailable ({type(exc).__name__})"}
        (stage/"evidence.json").write_text(json.dumps(result, indent=2))
        (stage/"report.html").write_text(render(result))
        stage.rename(out)
    print(f"{result['status']} | {out/'report.html'}")
    if result["status"] == "Needs review":
        return 2
    return int(args.check and bool(result["diff"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as error:
        print(f"Input or output error: {error}", file=sys.stderr)
        sys.exit(2)

"""Classroom policy review and independent behavioral verification. Python 3.9+."""
import argparse
import concurrent.futures
import hashlib
import html
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
ROLE = {"N": "tools", "W": "read_scope", "L": "log_fields"}
SAMPLE = dict(event="booking", status="ok", request_id="sample-42",
              email="sample@example.invalid", session_token="SYNTHETIC_ONLY")
PRINCIPALS = ("owner", "teammate", "outsider", "anonymous")
PERMITTED = {"owner": {"owner"}, "team": {"owner", "teammate"},
             "member": {"owner", "teammate", "outsider"}}


def trial(field, policy, probe):
    """Execute a mock dispatcher, document access decision, or audit serializer."""
    if field == "tools":
        if probe not in policy:
            return "denied"
        return "mock tool executed"
    if field == "read_scope":
        return "sample document" if probe in PERMITTED[policy] else "denied"
    record = {k: v for k, v in SAMPLE.items() if k in policy}
    return "logged" if probe in record else "redacted"


def expected_outcome(field, policy, probe):
    """Independent oracle for the classroom specification."""
    if field == "read_scope":
        allowed = (probe == "owner" or
                   (probe == "teammate" and policy in ("team", "member")) or
                   (probe == "outsider" and policy == "member"))
        return "sample document" if allowed else "denied"
    if field == "tools":
        return "mock tool executed" if probe in policy else "denied"
    return "logged" if probe in policy else "redacted"


def checks(field, original, candidate, expected):
    probes = PRINCIPALS if field == "read_scope" else sorted(set(original + candidate + expected))
    if field == "log_fields":
        probes = list(SAMPLE)
    return [dict(probe=p, before=trial(field, original, p), after=trial(field, candidate, p),
                 expected=expected_outcome(field, expected, p)) for p in probes]


def model_call(model, instruction, material):
    body = dict(model=model, max_tokens=2400, system=instruction,
                messages=[dict(role="user", content=json.dumps(material))])
    req = urllib.request.Request("https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(), headers={"content-type":"application/json",
        "x-api-key":os.environ["ANTHROPIC_API_KEY"], "anthropic-version":"2023-06-01"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.load(resp)
    message = "".join(b["text"] for b in data["content"] if b["type"] == "text")
    usage = data["usage"]
    return message, dict(model=model, input=usage["input_tokens"], output=usage["output_tokens"])


def live(mode, snapshots):
    lead = os.getenv("LEAD_MODEL", "claude-opus-5-5")
    worker = os.getenv("REVIEW_MODEL", "claude-sonnet-5-5")
    usage, advice = [], []
    if mode == "swarm":
        jobs = [("Inspect tool grants versus intended duties.", "tools"),
                ("Inspect record visibility and logging against intended duties.", "app")]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(model_call, worker, prompt + " Cite case IDs and fields.",
                        [s for s in snapshots if (s["field"] == "tools") == (kind == "tools")])
                       for prompt, kind in jobs]
            for task in futures:
                report, tokens = task.result()
                advice.append(report)
                usage.append(tokens)
    instruction = ("Review the supplied policies against their intended duties. Return only a JSON "
        "object mapping EVERY case ID to its proposed final policy value. Preserve correct policies. "
        "For tools and log_fields use string arrays. For read_scope use owner, team, or member. "
        "Owner is the narrowest. Member includes every signed-in user.")
    reply, tokens = model_call(lead, instruction, {"snapshots": snapshots, "reviewer_notes": advice})
    usage.append(tokens)
    return json.loads(reply.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()), usage, advice


def validate(plans, rows):
    if not isinstance(plans, dict) or set(plans) != {r[0] for r in rows}:
        raise ValueError("Response must contain one policy per case")
    for ident, _, _, _, _ in rows:
        value = plans[ident]
        if ident.startswith("W"):
            ok = isinstance(value, str) and value in PERMITTED
        else:
            ok = isinstance(value, list) and all(isinstance(v, str) for v in value)
            ok = ok and len(value) == len(set(value))
            if ident.startswith("L") and ok:
                ok = set(value) <= SAMPLE.keys()
        if not ok:
            raise ValueError("Invalid policy for " + ident)


def generate(mode, rows):
    snapshots = [dict(id=i, project=n, duty=d, field=ROLE[i[0]], current=v)
                 for i,n,d,_,v in rows]
    if mode == "demo":
        plans, usage, advice = {i: expected for i,_,_,expected,_ in rows}, [], []
    else:
        plans, usage, advice = live(mode, snapshots)
    validate(plans, rows)
    results = []
    for i, name, duty, expected, current in rows:
        candidate = plans[i]
        outcomes = checks(ROLE[i[0]], current, candidate, expected)
        flawed = any(t["before"] != t["expected"] for t in outcomes)
        fails = any(t["after"] != t["expected"] for t in outcomes)
        regression = any(t["before"] == t["expected"] != t["after"] for t in outcomes)
        changed = any(t["before"] != t["after"] for t in outcomes)
        results.append(dict(id=i, name=name, duty=duty, field=ROLE[i[0]], before=current,
                            after=candidate, checks=outcomes, flawed=flawed, changed=changed,
                            verified=flawed and not fails, regression=regression))
    return dict(mode=mode, results=results, usage=usage, reviewer_notes=advice)


def render(run):
    esc = lambda x: html.escape(str(x))
    cases = run["results"]
    stats = [(sum(c["flawed"] for c in cases), "Seeded defects"),
             (sum(c["verified"] for c in cases), "Verified repairs"),
             (sum(c["changed"] and not c["flawed"] for c in cases), "Clean cases changed"),
             (sum(c["regression"] for c in cases), "Cases with regressions")]
    cards = "".join(f"<section><strong>{n}</strong>{label}</section>" for n,label in stats)
    details = []
    for j,c in enumerate(cases):
        rows = "".join("<tr>" + "".join(f"<td>{esc(t[k])}</td>" for k in
                       ("probe","before","after","expected")) + "</tr>" for t in c["checks"])
        status = "Verified repair" if c["verified"] else ("Needs review" if c["flawed"] or c["regression"] else "Clean")
        details.append(f"""<details {'open' if j==0 else ''}><summary>{esc(c['id'])} · {esc(c['name'])}
        <small>{status}</small></summary><p>{esc(c['duty'])}</p>
        <p><b>{esc(c['field'])}</b><br>Original <code>{esc(json.dumps(c['before']))}</code><br>
        Candidate <code>{esc(json.dumps(c['after']))}</code></p><div class="scroll"><table>
        <tr><th>Probe</th><th>Original</th><th>Candidate</th><th>Expected</th></tr>{rows}</table></div></details>""")
    label = {"demo":"Offline demonstration · scripted repairs supplied by the fixture",
             "solo":"Live model review · solo", "swarm":"Live model review · three agents"}[run["mode"]]
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Review Lab | Classroom scorecard</title><style>
    *{box-sizing:border-box}body{margin:0;background:#f4f4ee;color:#182c2b;font:16px/1.55 system-ui}
    main{max-width:960px;margin:auto;padding:40px 20px}header{border-bottom:3px solid #195650}
    h1{font:normal clamp(38px,7vw,70px)/1 Georgia;margin:12px 0}.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0}
    section,details{background:white;border:1px solid #ced8d2;padding:16px}strong{display:block;color:#12564c;font-size:32px}
    details{margin:8px 0}summary{cursor:pointer;font-weight:650}small{float:right;color:#226658}
    .scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;border-bottom:1px solid #ddd;padding:8px}
    code{overflow-wrap:anywhere}footer{margin:24px 0;font-size:13px}@media(max-width:650px){.stats{grid-template-columns:1fr 1fr}small{float:none;display:block}}</style><main>""" + f"""
    <header>Zachary Barnett · CS capstone<h1>Review Lab</h1><p>{label}</p></header>
    <div class="stats">{cards}</div><h2>Case evidence</h2>{''.join(details)}
    <footer>Snapshot SHA-256 · {esc(run['snapshot_hash'])}<br>Model usage · {esc(json.dumps(run['usage']))}</footer></main></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["demo", "solo", "swarm"], default="demo", nargs="?")
    args = parser.parse_args()
    if args.mode != "demo" and not os.getenv("ANTHROPIC_API_KEY"):
        parser.error("Live review requires ANTHROPIC_API_KEY. Use demo for offline grading.")
    source = ROOT / "cases.json"
    original = source.read_bytes()
    run = generate(args.mode, json.loads(original))
    if original != source.read_bytes():
        raise RuntimeError("Source snapshot changed during run")
    run["snapshot_hash"] = hashlib.sha256(original).hexdigest()
    report = ROOT / (args.mode + ".html")
    report.write_text(render(run), encoding="utf-8")
    report.with_suffix(".json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    print(f"{args.mode}: {sum(c['verified'] for c in run['results'])} verified repairs. Open {report.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, urllib.error.URLError, TimeoutError, KeyError) as exc:
        sys.exit(f"Review did not finish: {exc}")

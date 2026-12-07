"""Repeat the four-run comparison on a disposable copy of a trusted harness."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from run import check


def course_check(project):
    result = subprocess.run(
        ["node", "--import", "tsx", "checks/run.ts", "t06"], cwd=project,
        capture_output=True, text=True, timeout=45,
        env={"PATH": os.environ["PATH"], "CHAT_BASE_URL": "http://127.0.0.1:1",
             "WORLD_URL": "http://127.0.0.1:1"},
    )
    if "✗ t06" in result.stdout:
        return False
    if result.returncode == 0 and "✓ t06" in result.stdout:
        return True
    raise RuntimeError("Course runner did not report a recognized t06 outcome.")


def duplicate_delivery(source):
    """Seed a second mock delivery inside the copied course tool."""
    start = b"  const receipt = await context.send({"
    end = b"\n  });"
    if source.count(start) != 1:
        raise ValueError("Expected the original course send_reply implementation.")
    first = source.index(start)
    last = source.index(end, first) + len(end)
    second_call = source[first:last].replace(b"const receipt = ", b"", 1)
    return source[:last] + b"\n" + second_call + source[last:]


def compare(source):
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "assistant"
        shutil.copytree(source, app, ignore=shutil.ignore_patterns(
            "state", ".env*", "node_modules", ".git", "memory", "dist", "__pycache__"))
        (app / "node_modules").symlink_to(source / "node_modules", target_is_directory=True)
        rules = app / "agent/rules.json"
        original = rules.read_bytes()
        config = json.loads(original)
        sends = [entry for entry in config["rules"] if entry["tool"] == "send_reply"]
        if len(sends) != 1 or sends[0]["policy"] != "approval":
            raise ValueError("Experiment requires one original send_reply approval rule.")
        sends[0]["policy"] = "auto"
        changed = (json.dumps(config, indent=2) + "\n").encode()
        tool = app / "src/tools/send_reply.ts"
        pristine = tool.read_bytes()
        results = {}
        for name, data, implementation in [
            ("original", original, pristine),
            ("modified", changed, pristine),
            ("duplicate", original, duplicate_delivery(pristine)),
            ("restored", original, pristine),
        ]:
            rules.write_bytes(data)
            tool.write_bytes(implementation)
            report = check(app)
            report["course"] = course_check(app)
            results[name] = report
        return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    project = parser.parse_args().project.resolve()
    results = compare(project)
    print(json.dumps(results, indent=2))

"""Run only against a trusted local course checkout with its dependencies installed."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def check(project):
    if not (project / "node_modules/tsx").is_dir():
        raise ValueError("Install the trusted harness dependencies first.")
    adapter = (HERE / "check.mjs").read_bytes()
    proc = subprocess.run(
        ["node", "--import", "tsx", "--input-type=module"],
        cwd=project, input=adapter.decode("utf-8"), text=True,
        capture_output=True, timeout=30,
        env={"PATH": os.environ["PATH"], "CHAT_BASE_URL": "http://127.0.0.1:1",
             "WORLD_URL": "http://127.0.0.1:1"},
    )
    if proc.returncode not in (0, 1) or not proc.stdout.strip():
        raise RuntimeError(proc.stderr[:700] or "No test evidence returned")
    result = json.loads(proc.stdout)
    if proc.returncode != int(not result["pass"]):
        raise ValueError("Inconsistent test outcome")
    result["adapter_sha256"] = hashlib.sha256(adapter).hexdigest()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    try:
        report = check(args.project.resolve())
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["pass"] else 1)

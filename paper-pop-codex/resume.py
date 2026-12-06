"""Verify checkpoints and enforce a local planning budget, not Codex quota."""
import argparse, hashlib, json
from pathlib import Path
import engine

STAGES = ("discover", "review", "brief", "scripts", "assets", "qa", "sync")

def inspect(root):
    root = Path(root)
    verified = []
    for stage in STAGES:
        marker = root / (stage + ".json")
        if not marker.is_file():
            return {"verified": verified, "next": stage, "reason": "missing"}
        try:
            data = engine.read(marker)
            path = Path(data["file"])
            if data["stage"] != stage or hashlib.sha256(path.read_bytes()).hexdigest() != data["sha256"]:
                raise ValueError("artifact changed")
        except (OSError, ValueError, KeyError, TypeError):
            return {"verified": verified, "next": stage, "reason": "invalid checkpoint"}
        verified.append(stage)
    return {"verified": verified, "next": None, "reason": "all artifacts intact; semantic QA separate"}

def preflight(config, estimate, revisions=0):
    if type(estimate) is not int or estimate < 0 or type(revisions) is not int or revisions < 0:
        raise ValueError("nonnegative integer estimates required")
    if config.get("paid_api_allowed") is not False or config.get("parallel_agents") is not False or config.get("auto_publish") is not False:
        raise ValueError("unsafe configuration")
    allowed = estimate <= config["target_tokens_per_paper"] and revisions <= config["max_ai_revision_rounds"]
    return {"allowed": allowed, "action": "continue" if allowed else "checkpoint_and_stop", "quota_verified": False}

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("inspect"); r.add_argument("--root", default=str(engine.WORK/"checkpoints"))
    b = sub.add_parser("preflight"); b.add_argument("estimate", type=int); b.add_argument("--revisions", type=int, default=0)
    a = p.parse_args()
    result = inspect(a.root) if a.cmd == "inspect" else preflight(engine.read(engine.ROOT/"config/budget.json"), a.estimate, a.revisions)
    print(json.dumps(result, ensure_ascii=False))
    return 2 if result.get("allowed") is False else 0

if __name__ == "__main__":
    raise SystemExit(main())

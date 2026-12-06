"""Summarize real Codex CLI JSONL counters; no auth tokens, no quota inference."""
import argparse,json,shutil
from pathlib import Path
import engine

def summarize(path):
    totals={k:0 for k in ("input_tokens","cached_input_tokens","output_tokens")}
    turns=0
    missing=0
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            event=json.loads(line)
            if event.get("type")!="turn.completed":continue
            usage=event.get("usage")
            if not isinstance(usage,dict) or not all(type(usage.get(k)) is int and usage[k]>=0 for k in totals):
                missing+=1;continue
            if usage["cached_input_tokens"]>usage["input_tokens"]:raise ValueError("cached count exceeds input")
            for k in totals:totals[k]+=usage[k]
            turns+=1
    return {"observed_turns":turns,"unobserved_turns":missing,**totals,"uncached_input_tokens":totals["input_tokens"]-totals["cached_input_tokens"],"measured":turns>0,"quota_remaining":None,"note":"observed event counters only; no plan limit or monetary cost inferred"}

def doctor():
    config=engine.ROOT/"config/notion.local.json"
    return {"codex_cli_present":bool(shutil.which("codex")),"ffmpeg_present":bool(shutil.which("ffmpeg")),"ffprobe_present":bool(shutil.which("ffprobe")),"espeak_ng_present":bool(shutil.which("espeak-ng")),"notion_local_mapping_present":config.is_file(),"codex_auth_verified":False,"notion_oauth_verified":False,"quota_verified":False}

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True);s.add_parser("doctor");q=s.add_parser("summarize");q.add_argument("trace");q.add_argument("--out");a=p.parse_args()
    r=doctor() if a.cmd=="doctor" else summarize(a.trace)
    if a.cmd=="summarize" and a.out:engine.write(a.out,r)
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__":main()

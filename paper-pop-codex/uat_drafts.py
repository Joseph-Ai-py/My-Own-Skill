"""Run offline media UAT against 5 real-paper drafts (NOT publication acceptance)."""
import argparse, json
from pathlib import Path
import engine, production, narrated

def run(out,font):
    out=Path(out);reports=[]
    for file in sorted((engine.ROOT/"examples/paper-drafts").glob("*.json")):
        doc=engine.read(file);production.require_valid(doc)
        if doc["status"]!="DRAFT" or doc.get("synthetic"):raise ValueError("expected actual-paper draft")
        d=out/file.stem
        ig=production.package(doc,d/"instagram","instagram")
        yt=production.package(doc,d/"youtube","youtube")
        images=production.png(doc,d/"instagram/png",font)
        thumb=production.png({**doc,"public_items":doc["public_items"][:1]},d/"youtube/thumbnail",font,(1280,720))
        # One narrated portrait master per paper; both channels receive the same research reference.
        video=narrated.build(doc,d/"narrated",font,"vertical")
        reports.append({"paper":file.stem,"doi":doc["sources"][0]["doi"],"access":doc["sources"][0]["access"],"png_count":len(images),"thumbnail_count":len(thumb),"video":video["video"],"duration":video["duration"],"audio":video["audio"],"status":"DRAFT_MEDIA_PASS","publication_acceptance":False})
    if len(reports)!=5:raise ValueError("expected five real-paper drafts")
    result={"draft_media_pass":len(reports),"publication_acceptance":0,"notes":"three papers with selected body sections inspected; two only discovery excerpts; no independent publication-status/human QA or live Codex UAT","papers":reports}
    engine.write(out/"uat-report.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--font",required=True);p.add_argument("--out",default=str(engine.WORK/"paper-draft-uat"));a=p.parse_args();print(json.dumps(run(a.out,a.font),ensure_ascii=False))

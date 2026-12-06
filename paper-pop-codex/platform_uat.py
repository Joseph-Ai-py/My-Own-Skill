"""Platform-distinct draft render; measure duration and keep out-of-target drafts flagged."""
import argparse,json
from pathlib import Path
import engine,narrated

def run(out,font):
    out=Path(out);root=engine.ROOT/"examples/platform-drafts";rows=[]
    for file in sorted(root.glob("*.json")):
        doc=engine.read(file);kind=file.stem.rsplit("-",1)[-1]
        if kind not in ("instagram","youtube","long"):raise ValueError("unknown platform")
        target={"instagram":(20,45),"youtube":(30,60),"long":(300,480)}[kind]
        report=narrated.build(doc,out/file.stem,font,"horizontal" if kind=="long" else "vertical")
        rows.append({"name":file.stem,"kind":kind,"duration":report["duration"],"within_target":target[0]<=report["duration"]<=target[1],"draft_only":True,"audio":report["audio"],"video":report["video"]})
    if len(rows)!=11:raise ValueError("expected 10 short drafts and one long draft")
    result={"media_generated":len(rows),"duration_target_met":sum(r["within_target"] for r in rows),"publication_acceptance":0,"drafts":rows}
    engine.write(out/"platform-uat.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--font",required=True);p.add_argument("--out",default=str(engine.WORK/"platform-uat"));a=p.parse_args();result=run(a.out,a.font);print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if result["duration_target_met"]==result["media_generated"] else 1)

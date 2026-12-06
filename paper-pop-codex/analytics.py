"""Platform metrics; no causal or viral prediction."""
import csv, math, statistics
from pathlib import Path

def rate(n,d):
    if n is None or d is None or d==0:return None
    if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in (n,d)):raise ValueError("invalid metrics")
    return round(100*n/d,3)

def engagement(record):
    return {"save_rate_reach":rate(record.get("saves"),record.get("reach")),"share_rate_reach":rate(record.get("shares"),record.get("reach")),
            "ctr_impressions":rate(record.get("clicks"),record.get("impressions"))}

def matched_relative(target,records):
    keys=("account","format","age_hours","traffic")
    if any(target.get(k) is None for k in keys) or not target.get("id"):raise ValueError("comparison keys missing")
    ids=set();values=[]
    for r in records:
        if not r.get("id") or r["id"]==target["id"] or r["id"] in ids:continue
        if all(r.get(k)==target[k] for k in keys):
            ids.add(r["id"]);values.append(r["views"])
    import engine
    return engine.relative(target["views"],values)

def retention(path,drop=10):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        rows=[(float(r["seconds"]),float(r["retention_percent"])) for r in csv.DictReader(f)]
    if len(rows)<2:raise ValueError("insufficient data")
    if any(not math.isfinite(t) or not math.isfinite(v) or t<0 or v<0 for t,v in rows) or any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError("invalid retention time series")
    return [{"start":a[0],"end":b[0],"drop_percentage_points":round(a[1]-b[1],3),"cause":"unknown; review transcript"} for a,b in zip(rows,rows[1:]) if a[1]-b[1]>=drop]

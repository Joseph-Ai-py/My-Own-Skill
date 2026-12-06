"""PAPER POP alpha: stdlib only, no paid LLM APIs."""
import argparse, datetime as dt, hashlib, html, json, math, re, sqlite3, statistics
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "workspace"

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def write(path, value):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(p.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    temp.replace(p)

def doi(value):
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(value).strip(), flags=re.I).lower()

def discover(query, days=30, limit=10, fetch=None):
    if not query.strip() or not 1 <= days <= 180 or not 1 <= limit <= 10:
        raise ValueError("LITE: query required, days 1..180, limit 1..10")
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    start = today-dt.timedelta(days=days-1)
    url = "https://api.crossref.org/works?"+urlencode({"query.bibliographic":query,"filter":f"from-pub-date:{start},until-pub-date:{today},type:journal-article","rows":limit})
    if fetch is None:
        def fetch(url):
            with urlopen(Request(url, headers={"User-Agent":"PaperPop/0.2"}), timeout=20) as response:
                return json.load(response)
    seen = set()
    result = []
    for x in fetch(url)["message"]["items"]:
        key = doi(x.get("DOI",""))
        if not re.fullmatch(r"10\.\d{4,9}/\S+",key) or key in seen: continue
        dates = []
        for field in ("published-online","published-print","published","issued"):
            parts = x.get(field,{}).get("date-parts",[[]])[0]
            if len(parts)==3:
                try: dates.append(dt.date(*parts))
                except ValueError: pass
        if dates and not start <= min(dates) <= today: continue
        seen.add(key)
        result.append({"doi":key,"title":(x.get("title") or [""])[0],"published":min(dates).isoformat() if dates else None,"url":"https://doi.org/"+key,"access":"metadata_only","update_status":"unknown","update_metadata":x.get("update-to",[])})
        if len(result)>=limit: break
    return {"as_of":str(today),"from":str(start),"coverage":"limited Crossref candidates; verify publisher and date","candidates":result}

def cache_put(key, value, db=None):
    p = Path(db or WORK/"cache.sqlite")
    p.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(p) as c:
        c.execute("create table if not exists cache (key text primary key, body text not null)")
        c.execute("insert into cache values (?,?) on conflict(key) do update set body=excluded.body",(key,json.dumps(value,ensure_ascii=False)))

def cache_get(key, db=None):
    p = Path(db or WORK/"cache.sqlite")
    if not p.exists(): return None
    with sqlite3.connect(p) as c:
        row = c.execute("select body from cache where key=?",(key,)).fetchone()
        return json.loads(row[0]) if row else None

def checkpoint(stage, path, root=None):
    if not re.fullmatch(r"[a-z0-9_-]+",stage): raise ValueError("bad stage")
    p=Path(path)
    if not p.is_file(): raise ValueError("artifact missing")
    data={"stage":stage,"file":str(p.resolve()),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    write(Path(root or WORK/"checkpoints")/(stage+".json"),data)
    return data

def hook(scores):
    if len(scores)!=6 or any(not math.isfinite(x) or not 0<=x<=100 for x in scores): raise ValueError("six finite scores 0..100")
    return round(.6*statistics.mean(scores)+.4*min(scores),2)

def relative(views, comparison):
    if not math.isfinite(views) or views<0 or any(not math.isfinite(x) or x<0 for x in comparison): raise ValueError("invalid views")
    if len(comparison)<10 or statistics.median(comparison)<=0: return {"status":"insufficient_data"}
    return {"status":"ok","ratio":round(views/statistics.median(comparison),3),"n":len(comparison),"note":"matched format, age and paid/organic required; not causal"}

def validate(doc):
    if not isinstance(doc,dict): return ["root must be object"]
    errors=[]
    ready=doc.get("status")=="READY_FOR_HUMAN_REVIEW"
    if doc.get("status") not in ("DRAFT","READY_FOR_HUMAN_REVIEW"): errors.append("invalid status")
    if ready and doc.get("synthetic"): errors.append("synthetic cannot be ready")
    def required(v): return isinstance(v,str) and bool(v.strip())
    def entries(key):
        items=doc.get(key)
        if not isinstance(items,list) or not items: errors.append(key+" required"); return []
        if any(not isinstance(x,dict) for x in items): errors.append(key+" entries must be objects")
        return [x for x in items if isinstance(x,dict)]
    sources={}
    for s in entries("sources"):
        k=doi(s.get("doi",""))
        if not re.fullmatch(r"10\.\d{4,9}/\S+",k) or k in sources: errors.append("invalid/duplicate DOI"); continue
        sources[k]=s
        if s.get("update_status") in ("retracted","unresolved_correction"): errors.append("blocked source "+k)
        if ready and (s.get("access")!="full_text" or s.get("update_status")!="clear" or not required(s.get("update_check_note"))): errors.append("source verification missing "+k)
    claims=set()
    for c in entries("claims"):
        k=c.get("id")
        if not required(k) or k in claims: errors.append("invalid/duplicate claim ID"); continue
        claims.add(k)
        source=sources.get(doi(c.get("doi","")))
        if not source or not required(c.get("locator")) or not required(c.get("text")): errors.append("claim evidence missing "+k)
        if c.get("kind") not in ("result","interpretation","analogy"): errors.append("claim kind invalid "+k)
        if c.get("causal_level") not in ("descriptive","association","causal","not_applicable"): errors.append("causal level invalid "+k)
        if c.get("causal_level")=="causal" and (not source or source.get("study_design") not in ("randomized_experiment","quasi_experiment") or not required(c.get("causal_justification"))): errors.append("unsupported causal claim "+k)
        if c.get("kind")=="analogy" and c.get("labeled_hypothetical") is not True: errors.append("unlabeled analogy "+k)
        if ready and c.get("verified") is not True: errors.append("unverified claim "+k)
    for i,item in enumerate(entries("public_items")):
        ids=item.get("claim_ids")
        if not required(item.get("text")): errors.append(f"empty public item {i}")
        if not isinstance(ids,list) or any(not isinstance(x,str) or x not in claims for x in ids): errors.append(f"invalid claim IDs {i}")
        elif not ids and not (item.get("nonfactual") is True and required(item.get("nonfactual_reason"))): errors.append(f"missing claim IDs {i}")
        if ready and item.get("checked") is not True: errors.append(f"unchecked item {i}")
    if ready:
        if not required(doc.get("citation_copy")) or not required(doc.get("limitations_copy")): errors.append("public citation/limitations required")
        qa=doc.get("qa") if isinstance(doc.get("qa"),dict) else {}
        if any(qa.get(k) is not True for k in ("source_verified","copyright_checked","copy_matches_evidence")): errors.append("manual QA fields missing")
    return errors

def render(doc,path):
    errors=validate(doc)
    if errors: raise ValueError("; ".join(errors))
    items=doc["public_items"]
    if len(items)!=8: raise ValueError("carousel needs 8 items")
    if any(len(x["text"])>160 for x in items): raise ValueError("slide text exceeds 160 characters; shorten and visually check")
    cards=[]
    for i,x in enumerate(items,1):
        cards.append(f'<section><header>PAPER POP. / {i:02d}</header><main>{html.escape(x["text"])}</main><footer>{html.escape(doc.get("citation_copy","DRAFT"))}</footer></section>')
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><title>PAPER POP</title><style>body{margin:0;background:#171717}section{box-sizing:border-box;position:relative;width:1080px;height:1350px;padding:90px;background:#F2F0E7;color:#171717;font-family:"Noto Sans KR",sans-serif;display:flex;flex-direction:column;justify-content:space-between;page-break-after:always}header{font-size:36px;font-weight:700}main{font-size:70px;font-weight:700;line-height:1.3;overflow-wrap:anywhere}footer{font-size:28px;overflow-wrap:anywhere;background:#D9F650;padding:18px}</style>'+''.join(cards)+'</html>',encoding="utf-8")
    return {"file":str(p),"status":"HTML_DRAFT","slides":len(cards),"note":"visual QA and PNG export not performed"}

def notion_plan(config,kind,record):
    if kind not in ("research","content","performance"): raise ValueError("unknown mapping")
    m=config.get("mapping",{}).get(kind,{})
    ds=m.get("data_source_id")
    if not ds or ds not in config.get("write_data_source_ids",[]) or not m.get("unique_property") or not m.get("fields"): raise ValueError("Notion mapping/allowlist not configured")
    key=record.get("key")
    if not isinstance(key,str) or not key.strip(): raise ValueError("unique key required")
    return {"status":"PLAN_ONLY","data_source_id":ds,"unique_property":m["unique_property"],"key":doi(key) if kind=="research" else key,"record":record,"next":"MCP query exact key, check current schema, human approve, write, re-fetch; never auto-create duplicates"}

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="cmd",required=True)
    d=s.add_parser("discover");d.add_argument("--query",required=True);d.add_argument("--days",type=int,default=30);d.add_argument("--limit",type=int,default=10);d.add_argument("--out")
    d=s.add_parser("validate");d.add_argument("file")
    d=s.add_parser("render");d.add_argument("file");d.add_argument("out")
    d=s.add_parser("checkpoint");d.add_argument("stage");d.add_argument("file")
    d=s.add_parser("hook");d.add_argument("scores",type=float,nargs=6)
    d=s.add_parser("relative");d.add_argument("views",type=float);d.add_argument("comparison",type=float,nargs="+")
    d=s.add_parser("notion-plan");d.add_argument("config");d.add_argument("kind");d.add_argument("record")
    a=p.parse_args()
    try:
        if a.cmd=="discover":
            r=discover(a.query,a.days,a.limit)
            if a.out: write(a.out,r)
        elif a.cmd=="validate":
            e=validate(read(a.file));r={"structural_pass":not e,"errors":e,"note":"not factual verification or publication approval"}
        elif a.cmd=="render": r=render(read(a.file),a.out)
        elif a.cmd=="checkpoint": r=checkpoint(a.stage,a.file)
        elif a.cmd=="hook": r={"score":hook(a.scores),"note":"manual dimensions; not viral prediction"}
        elif a.cmd=="relative": r=relative(a.views,a.comparison)
        else:r=notion_plan(read(a.config),a.kind,read(a.record))
        print(json.dumps(r,ensure_ascii=False,indent=2))
        return int(a.cmd=="validate" and not r["structural_pass"])
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as e:
        print(json.dumps({"status":"failed","error":str(e)},ensure_ascii=False));return 1

if __name__=="__main__": raise SystemExit(main())

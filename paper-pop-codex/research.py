"""Review gate; metadata and abstracts are not evidence for full-review approval."""
import datetime as dt, re
import engine

def rank(scores):
    keys={"evidence":25,"relevance":25,"method":20,"story":20,"freshness":10}
    if set(scores)!=set(keys) or any(type(x) not in (int,float) or not 0<=x<=100 for x in scores.values()):raise ValueError("invalid score")
    return round(sum(scores[k]*w/100 for k,w in keys.items()),2)

def review_gate(review):
    errors=[]
    required=("title","doi","publisher_url","published","access","study_design","method","sample","results","limitations","update_status","update_check_note")
    for k in required:
        if not review.get(k):errors.append("missing "+k)
    if review.get("access")!="full_text":errors.append("full text unavailable")
    if review.get("update_status")!="clear":errors.append("publication status not verified")
    if review.get("synthetic"):errors.append("synthetic review")
    try:
        d=dt.date.fromisoformat(review["published"])
        if d>dt.date.today():errors.append("future publication")
    except (ValueError,TypeError,KeyError):errors.append("publication date missing/invalid")
    for k in ("method","sample","results","limitations"):
        value=review.get(k)
        if not isinstance(value,dict) or not value.get("text") or not value.get("locator"): errors.append("missing evidence locator: "+k)
    return {"status":"DRAFT_ONLY" if errors else "REVIEW_STRUCTURE_PASS","errors":errors,"note":"human/Codex semantic verification is still required"}

def trend_gate(reviews):
    verified=[r for r in reviews if not review_gate(r)["errors"]]
    unique={engine.doi(r["doi"]) for r in verified}
    periods={r.get("data_period") for r in verified if r.get("data_period")}
    return {"status":"comparison_candidate" if len(unique)>=2 and len(periods)>=2 else "insufficient_data","papers":len(unique),"periods":len(periods),"note":"independence, comparability and direction require manual review"}

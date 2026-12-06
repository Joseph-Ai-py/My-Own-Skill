"""Scoped sync protocol; transport is supplied by Codex MCP or test double."""
import hashlib, json
from dataclasses import dataclass
import engine

class SyncError(ValueError): pass

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def contract(config, kind, record, schema):
    plan=engine.notion_plan(config,kind,record)
    mapping=config["mapping"][kind]
    fields=mapping["fields"]
    owned=set(mapping.get("agent_owned_properties",[]))
    keyprop=plan["unique_property"]
    if keyprop not in schema or schema[keyprop] not in ("rich_text","title"):
        raise SyncError("unique key must be text or title")
    values=record.get("values")
    if not isinstance(values,dict) or not values: raise SyncError("record values required")
    if not set(values)<=set(fields): raise SyncError("unmapped field")
    out={keyprop:plan["key"]}
    for k,v in values.items():
        prop=fields[k]
        if prop==keyprop or prop not in owned or prop not in schema: raise SyncError("protected or unknown property")
        typ=schema[prop]
        ok=(typ in ("title","rich_text","url","select","status","date") and isinstance(v,str)) or (typ=="checkbox" and type(v) is bool) or (typ=="number" and type(v) in (int,float))
        if not ok: raise SyncError("property type mismatch: "+prop)
        out[prop]=v
    return plan["data_source_id"],keyprop,plan["key"],out

def prepare(config,kind,record,transport):
    ds=engine.notion_plan(config,kind,record)["data_source_id"]
    schema=transport.schema(ds)
    ds,keyprop,key,desired=contract(config,kind,record,schema)
    rows=transport.query_exact(ds,keyprop,key)
    if len(rows)>1: raise SyncError("duplicate rows")
    row=rows[0] if rows else None
    if row and row.get("properties",{}).get(keyprop)!=key: raise SyncError("key mismatch")
    change={k:v for k,v in desired.items() if not row or row["properties"].get(k)!=v}
    return {"data_source_id":ds,"key_property":keyprop,"key":key,"desired":desired,"change":change,
            "action":"create" if not row else ("update" if change else "noop"),
            "page_id":row["id"] if row else None,"snapshot":digest(row) if row else None,"schema_hash":digest(schema)}

def apply(config,kind,record,plan,approved_hash,transport):
    if digest(plan)!=approved_hash: raise SyncError("approval hash mismatch")
    fresh=prepare(config,kind,record,transport)
    if fresh!=plan: raise SyncError("state changed; replan and reapprove")
    try:
        if plan["action"]=="create": transport.create(plan["data_source_id"],plan["desired"])
        elif plan["action"]=="update": transport.update(plan["page_id"],plan["change"])
        rows=transport.query_exact(plan["data_source_id"],plan["key_property"],plan["key"])
        if len(rows)!=1 or any(rows[0]["properties"].get(k)!=v for k,v in plan["desired"].items()): raise SyncError("readback mismatch")
        return {"status":"verified","page_id":rows[0]["id"],"action":plan["action"]}
    except Exception as exc:
        # Never blindly retry a write: uncertain outcome must be requeried.
        return {"status":"pending_sync","error":type(exc).__name__,"requery_before_retry":True}

def pending(path,plan,error):
    engine.write(path,{"plan":plan,"status":"pending_sync","error":str(error),"requery_before_retry":True})

def context(config, ids, transport):
    allowed=set(config.get("read_page_ids",[]))
    if not set(ids)<=allowed: raise SyncError("page outside approved scope")
    return [transport.fetch(i) for i in dict.fromkeys(ids)]

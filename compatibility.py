"""Consumer-defined schema, meaning and observed-value compatibility."""
import random,copy

BASE={
 "event_id":{"type":"string","nullable":False,"meaning":"invoice event key"},
 "amount":{"type":"integer","nullable":False,"unit":"INR minor","meaning":"gross invoice amount"},
 "status":{"type":"string","nullable":False,"domain":["OPEN","PAID"],"meaning":"settlement state"},
 "region":{"type":"string","nullable":False,"domain":["NORTH","SOUTH"],"meaning":"operating region"},
 "note":{"type":"string","nullable":True,"meaning":"optional note"},
}
CONSUMERS={
 "ledger":{"event_id":BASE["event_id"],"amount":BASE["amount"]},
 "audit":{"event_id":BASE["event_id"],"status":BASE["status"],"note":BASE["note"]},
 "analytics":{"event_id":BASE["event_id"],"amount":BASE["amount"],"region":BASE["region"]},
}
SCENARIOS=("add_field","narrow_status","drop_note","rename_amount","unit_change","enum_expansion",
           "nullable_amount","runtime_bad_type","runtime_bad_region","hidden_meaning")
EXPECTED={
 "add_field":set(),"narrow_status":set(),"drop_note":{"audit"},
 "rename_amount":{"ledger","analytics"},"unit_change":{"ledger","analytics"},
 "enum_expansion":{"audit"},"nullable_amount":{"ledger","analytics"},
 "runtime_bad_type":{"ledger","analytics"},"runtime_bad_region":{"analytics"},
 "hidden_meaning":{"ledger","analytics"}
}
def generate(seed=59,n=180,scenario="unit_change"):
    if scenario not in SCENARIOS or not 20<=n<=3000:raise ValueError("Invalid scenario")
    r=random.Random(seed);schema=copy.deepcopy(BASE);records=[]
    for i in range(n):
        records.append(dict(event_id=f"EV-{i+1:05}",amount=r.randint(600,800000),
            status=r.choice(["OPEN","PAID"]),region=r.choice(["NORTH","SOUTH"]),
            note=None if r.random()<.5 else "reviewed"))
    bad=r.randrange(n)
    if scenario=="add_field":
        schema["trace"]={"type":"string","nullable":False,"meaning":"batch trace"} 
        for rec in records:rec["trace"]="BATCH-DEMO"
    elif scenario=="narrow_status":
        schema["status"]["domain"]=["PAID"]
        for rec in records:rec["status"]="PAID"
    elif scenario=="drop_note":
        schema.pop("note")
        for rec in records:rec.pop("note")
    elif scenario=="rename_amount":
        schema["gross_amount"]=schema.pop("amount")
        for rec in records:rec["gross_amount"]=rec.pop("amount")
    elif scenario=="unit_change":
        schema["amount"]["unit"]="INR major"
        for rec in records:rec["amount"]//=100
    elif scenario=="enum_expansion":
        schema["status"]["domain"].append("REVERSED");records[bad]["status"]="REVERSED"
    elif scenario=="nullable_amount":
        schema["amount"]["nullable"]=True;records[bad]["amount"]=None
    elif scenario=="runtime_bad_type":
        records[bad]["amount"]=str(records[bad]["amount"])
    elif scenario=="runtime_bad_region":
        records[bad]["region"]="WEST"
    elif scenario=="hidden_meaning":
        # Producer lies/omits drift in declared semantics; valid-looking values.
        for rec in records:rec["amount"]=int(rec["amount"]*.88)
    return schema,records

def validate(contract,schema,records,sample_size):
    issues=[]; structural=[]; row_issues=[]; full_issues=[]
    for field,expected in contract.items():
        actual=schema.get(field)
        def issue(kind,detail):
            issues.append(dict(field=field,kind=kind,detail=detail))
        if actual is None:
            structural.append(field);issue("missing","Required key absent from producer");continue
        if actual["type"]!=expected["type"]:
            structural.append(field);issue("type",f"Expected {expected['type']}; producer {actual['type']}")
        if actual.get("nullable",True) and not expected["nullable"]:issue("nullability","Producer permits null; consumer does not")
        for prop in ("unit","meaning"):
            if expected.get(prop)!=actual.get(prop):issue(prop,f"Expected {expected.get(prop)}; producer {actual.get(prop)}")
        if "domain" in expected and ("domain" not in actual or not set(actual["domain"]).issubset(expected["domain"])):
            issue("domain","Producer domain is not a subset of accepted consumer values")
    def errors(rec):
        out=[]
        for f,e in contract.items():
            v=rec.get(f)
            reason=None
            if f not in rec:reason="key missing"
            elif v is None:
                if not e["nullable"]:reason="unexpected null"
            elif e["type"]=="integer" and type(v) is not int:reason="not an integer"
            elif e["type"]=="string" and not isinstance(v,str):reason="not a string"
            elif "domain" in e and v not in e["domain"]:reason="value outside consumer domain"
            if reason:out.append(dict(event=rec["event_id"],field=f,reason=reason))
        return out
    for i,rec in enumerate(records):
        findings=errors(rec);full_issues.extend(findings)
        if i<sample_size:row_issues.extend(findings)
    return dict(structural_hold=bool(structural),declared_hold=bool(issues),
        sampled_hold=bool(issues or row_issues),full_hold=bool(issues or full_issues),
        declaration_issues=issues,sampled_row_issues=row_issues,full_row_issues=full_issues)

def report(seed=59,n=180,scenario="unit_change",sample_size=20):
    s,r=generate(seed,n,scenario)
    if not 1<=sample_size<=n:raise ValueError("Invalid sample size")
    result=[]
    for name,c in CONSUMERS.items():
        d=validate(c,s,r,sample_size)
        result.append(dict(consumer=name,expected_impact=name in EXPECTED[scenario],contract=c,**d))
    return dict(seed=seed,n=n,scenario=scenario,sample_size=sample_size,producer=s,preview=r[:12],consumers=result)

def benchmark(repeats=30,n=180,sample_size=20):
    out={k:{"tp":0,"fp":0,"fn":0,"tn":0} for k in ("structural","declared","sampled","full")}
    by={}
    for scenario in SCENARIOS:
        by[scenario]={k:{"tp":0,"fp":0,"fn":0,"tn":0} for k in out}
        for seed in range(600,600+repeats):
            d=report(seed,n,scenario,sample_size)
            for r in d["consumers"]:
                for k in out:
                    status=("tp" if r[k+"_hold"] else "fn") if r["expected_impact"] else ("fp" if r[k+"_hold"] else "tn")
                    out[k][status]+=1;by[scenario][k][status]+=1
    return dict(repeats=repeats,n=n,sample_size=sample_size,comparisons=repeats*len(SCENARIOS)*len(CONSUMERS),overall=out,by_scenario=by)

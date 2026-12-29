from pathlib import Path
from io import StringIO
import csv
from fastapi import FastAPI,Query,HTTPException
from fastapi.responses import FileResponse,StreamingResponse
from typing import Literal
from compatibility import report
ROOT=Path(__file__).resolve().parent
app=FastAPI(title="Consumer Contract Evolution Gate",version="1.0")
Scenario=Literal["add_field","narrow_status","drop_note","rename_amount","unit_change","enum_expansion","nullable_amount","runtime_bad_type","runtime_bad_region","hidden_meaning"]
@app.get("/")
def home():return FileResponse(ROOT/"index.html")
@app.get("/style.css")
def css():return FileResponse(ROOT/"style.css")
@app.get("/ui.js")
def js():return FileResponse(ROOT/"ui.js")
@app.get("/api/report")
def api(seed:int=Query(59,ge=0,le=999999),n:int=Query(180,ge=20,le=3000),
        scenario:Scenario="unit_change",sample_size:int=Query(20,ge=1,le=3000)):
    if sample_size>n:raise HTTPException(422,"Sample cannot exceed cohort")
    return report(seed,n,scenario,sample_size)
@app.get("/api/evidence.csv")
def evidence(seed:int=Query(59,ge=0,le=999999),n:int=Query(180,ge=20,le=3000),
        scenario:Scenario="unit_change",sample_size:int=Query(20,ge=1,le=3000)):
    d=api(seed,n,scenario,sample_size);f=StringIO();w=csv.writer(f)
    w.writerow(["consumer","layer","event","field","finding"])
    for c in d["consumers"]:
        for issue in c["declaration_issues"]:w.writerow([c["consumer"],"declaration","",issue["field"],issue["kind"]+": "+issue["detail"]])
        for issue in c["full_row_issues"]:w.writerow([c["consumer"],"full scan",issue["event"],issue["field"],issue["reason"]])
    return StreamingResponse(iter([f.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=synthetic-contract-evidence.csv"})

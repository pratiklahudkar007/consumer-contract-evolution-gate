import unittest,json,csv,copy
from fastapi.testclient import TestClient
from app import app
from compatibility import report,generate,validate,benchmark,BASE,CONSUMERS

class Tests(unittest.TestCase):
    def c(self,scenario,name="ledger"):
        return next(x for x in report(scenario=scenario)["consumers"] if x["consumer"]==name)
    def test_additive_compatible(self):self.assertTrue(all(not x["full_hold"] for x in report(scenario="add_field")["consumers"]))
    def test_narrow_domain_compatible(self):self.assertFalse(self.c("narrow_status","audit")["full_hold"])
    def test_missing_nullable_key(self):self.assertTrue(self.c("drop_note","audit")["structural_hold"])
    def test_unused_field_drop(self):self.assertFalse(self.c("drop_note")["full_hold"])
    def test_rename_impact(self):
        self.assertTrue(self.c("rename_amount")["declared_hold"])
        self.assertFalse(self.c("rename_amount","audit")["full_hold"])
    def test_unit_drift(self):
        c=self.c("unit_change");self.assertFalse(c["structural_hold"]);self.assertTrue(c["declared_hold"])
        self.assertEqual(c["declaration_issues"][0]["kind"],"unit")
    def test_domain_expansion(self):self.assertTrue(self.c("enum_expansion","audit")["declared_hold"])
    def test_nullability(self):self.assertTrue(self.c("nullable_amount")["declared_hold"])
    def test_bad_type_full_scan(self):
        c=self.c("runtime_bad_type");self.assertFalse(c["declared_hold"]);self.assertTrue(c["full_hold"])
        self.assertEqual(len(c["full_row_issues"]),1)
    def test_bad_region_consumer_specific(self):
        self.assertTrue(self.c("runtime_bad_region","analytics")["full_hold"])
        self.assertFalse(self.c("runtime_bad_region")["full_hold"])
    def test_hidden_drift_missed(self):
        c=self.c("hidden_meaning");self.assertTrue(c["expected_impact"]);self.assertFalse(c["full_hold"])
    def test_sample_size_one_vs_full(self):
        a=report(seed=59,scenario="runtime_bad_type",sample_size=1)
        b=report(seed=59,scenario="runtime_bad_type",sample_size=180)
        self.assertEqual(a["consumers"][0]["full_row_issues"],b["consumers"][0]["sampled_row_issues"])
    def test_strict_integer_not_bool(self):
        row={"event_id":"X","amount":True};d=validate(CONSUMERS["ledger"],BASE,[row],1)
        self.assertTrue(d["full_hold"])
    def test_unknown_domain(self):
        schema=copy.deepcopy(BASE);schema["status"].pop("domain")
        self.assertTrue(validate(CONSUMERS["audit"],schema,[],1)["declared_hold"])
    def test_semantic_mismatch(self):
        schema=copy.deepcopy(BASE);schema["amount"]["meaning"]="net amount"
        self.assertTrue(validate(CONSUMERS["ledger"],schema,[],1)["declared_hold"])
    def test_generator_no_global_mutation(self):
        generate(scenario="enum_expansion");self.assertEqual(BASE["status"]["domain"],["OPEN","PAID"])
    def test_reproducibility(self):self.assertEqual(report(),report())
    def test_benchmark(self):
        b=benchmark()
        with open("benchmark.json") as f:self.assertEqual(b,json.load(f))
        self.assertEqual(b["comparisons"],900);self.assertEqual(b["overall"]["full"]["fn"],60)
    def test_api(self):
        with TestClient(app) as c:
            d=c.get("/api/report?n=50&sample_size=10&scenario=runtime_bad_region").json()
            self.assertEqual(d["sample_size"],10);self.assertEqual(len(d["consumers"]),3)
    def test_validation(self):
        with TestClient(app) as c:
            for q in ["n=1","n=20&sample_size=21","seed=-1","scenario=unknown","sample_size=0"]:
                self.assertEqual(c.get("/api/report?"+q).status_code,422)
    def test_csv(self):
        with TestClient(app) as c:
            r=c.get("/api/evidence.csv?scenario=unit_change")
            rows=list(csv.DictReader(r.text.splitlines()));self.assertEqual(len(rows),2)
            self.assertEqual({r["consumer"] for r in rows},{"ledger","analytics"})
    def test_assets(self):
        with TestClient(app) as c:
            for url in ["/","/style.css","/ui.js"]:self.assertEqual(c.get(url).status_code,200)
            self.assertEqual(c.get("/benchmark.json").status_code,404)

if __name__=="__main__":unittest.main()

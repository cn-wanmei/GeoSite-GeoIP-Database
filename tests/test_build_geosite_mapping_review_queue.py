import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from build_geosite_mapping_review_queue import build
V="v2fly/domain-list-community";S="SagerNet/sing-geosite"
SNAPS=[{"source_id":"geosite.v2fly.domain-list-community","upstream_commit":"a"*40,"upstream_repository":"v2fly/domain-list-community"},{"source_id":"geosite.sagernet.sing-geosite-stable","upstream_commit":"b"*40,"upstream_repository":"SagerNet/sing-geosite"},{"source_id":"geosite.sagernet.sing-geosite-unstable","upstream_commit":"c"*40,"upstream_repository":"SagerNet/sing-geosite"}]
def rec(fam,label,value,la=None,attrs=None):
 ids=[SNAPS[0]["source_id"]] if fam==V else [SNAPS[1]["source_id"],SNAPS[2]["source_id"]]
 return {"canonical_id":f"c:{fam}:{label}:{value}","source_family":fam,"target_label":label,"matcher_type":"domain_suffix","matcher_value":value,"label_attribute":la,"rule_attributes":attrs or [],"logical_context":[],"invert":False,"source_snapshots":[{"source_id":x} for x in ids]}
def cand(mid,kind,sl,vl,attr,counts):
 return {"mapping_id":mid,"mapping_type":kind,"sing_source_label":sl,"v2fly_base_label":vl,"attribute":attr,"v2fly_rule_count":counts[0],"sing_rule_count":counts[1],"exact_overlap_count":counts[2],"v2fly_only_count":counts[3],"sing_only_count":counts[4],"mapping_status":"candidate-review","public_export_allowed":False}
class QueueTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.m=self.root/"m.json";self.c=self.root/"c.jsonl"
 def tearDown(self): self.tmp.cleanup()
 def write(self,cs,rs):
  self.m.write_text(json.dumps({"summary":{"mapping_candidate_count":len(cs),"approved_mapping_count":0,"public_export_allowed":False,"source_snapshots":SNAPS},"candidates":cs}),encoding="utf-8")
  self.c.write_text("".join(json.dumps(x)+"\n" for x in rs),encoding="utf-8")
 def test_partial_overlap_and_samples(self):
  self.write([cand("1","same-name-base-label","a","a",None,(2,2,1,1,1))],[rec(V,"a","x"),rec(V,"a","y"),rec(S,"a","x"),rec(S,"a","z")])
  q=build(self.m,self.c,1);x=q["items"][0];self.assertEqual(x["review_class"],"partial-overlap");self.assertEqual(x["priority"],"normal");self.assertEqual(len(x["v2fly_only_samples"]),1)
 def test_attribute_variant_filters_target_attribute(self):
  self.write([cand("2","attribute-variant-to-base-label","b@ads","b","ads",(1,1,1,0,0))],[rec(V,"b","x",attrs=["ads","telemetry"]),rec(V,"b","y",attrs=["telemetry"]),rec(S,"b@ads","x",la="ads")])
  q=build(self.m,self.c);self.assertEqual(q["items"][0]["review_class"],"exact-set");self.assertEqual(q["items"][0]["rule_counts"]["v2fly"],1)
 def test_disjoint_is_high_priority(self):
  self.write([cand("3","same-name-base-label","c","c",None,(1,1,0,1,1))],[rec(V,"c","x"),rec(S,"c","y")])
  x=build(self.m,self.c)["items"][0];self.assertEqual(x["review_class"],"disjoint");self.assertEqual(x["priority"],"high")
 def test_exact_set_is_not_approved(self):
  self.write([cand("4","same-name-base-label","d","d",None,(1,1,1,0,0))],[rec(V,"d","x"),rec(S,"d","x")])
  q=build(self.m,self.c);self.assertEqual(q["items"][0]["review_class"],"exact-set");self.assertEqual(q["summary"]["approved_mapping_count"],0)
 def test_registry_count_mismatch_fails(self):
  self.write([cand("5","same-name-base-label","e","e",None,(2,1,0,2,1))],[rec(V,"e","x"),rec(S,"e","y")])
  with self.assertRaisesRegex(ValueError,"count mismatch"):build(self.m,self.c)
 def test_approved_registry_fails_closed(self):
  self.write([cand("6","same-name-base-label","f","f",None,(1,1,1,0,0))],[rec(V,"f","x"),rec(S,"f","x")]);d=json.loads(self.m.read_text());d["summary"]["approved_mapping_count"]=1;self.m.write_text(json.dumps(d))
  with self.assertRaisesRegex(ValueError,"review-only"):build(self.m,self.c)
 def test_snapshots_and_hashes_preserved(self):
  self.write([cand("7","same-name-base-label","g","g",None,(1,1,1,0,0))],[rec(V,"g","x"),rec(S,"g","x")]);q=build(self.m,self.c);self.assertEqual(len(q["summary"]["source_snapshots"]),3);self.assertEqual(len(q["summary"]["canonical_input_sha256"]),64)
if __name__=="__main__":unittest.main()

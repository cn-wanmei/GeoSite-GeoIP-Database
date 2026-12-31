import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from build_geosite_label_mapping_candidates import audit
class LabelMappingCandidateTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"candidates.jsonl"
 def tearDown(self):self.tmp.cleanup()
 def rec(self,family,label,value,attrs=None,label_attr=None):
  return {"source_family":family,"target_label":label,"matcher_type":"domain_suffix","matcher_value":value,
   "label_attribute":label_attr,"rule_attributes":attrs or [],"logical_context":[],"invert":False,
   "source_snapshots":[{"source_id":"id-"+family,"upstream_commit":"a"*40,"upstream_repository":family}]}
 def write(self,rows):self.path.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
 def test_same_name_base_mapping_candidate(self):
  self.write([self.rec("v2fly/domain-list-community","google","a.com"),self.rec("SagerNet/sing-geosite","google","a.com")])
  r=audit(self.path);self.assertEqual(r["summary"]["same_name_base_label_candidate_count"],1);self.assertEqual(r["candidates"][0]["exact_overlap_count"],1);self.assertEqual(r["summary"]["approved_mapping_count"],0)
 def test_attribute_variant_maps_to_base_with_attribute(self):
  self.write([self.rec("v2fly/domain-list-community","google","a.com",["ads"]),self.rec("SagerNet/sing-geosite","google@ads","a.com",label_attr="ads")])
  r=audit(self.path);x=r["candidates"][0];self.assertEqual(x["mapping_type"],"attribute-variant-to-base-label");self.assertEqual(x["attribute"],"ads");self.assertEqual(x["exact_overlap_count"],1)
 def test_unmatched_base_and_attribute_pairs_remain_unmapped(self):
  self.write([self.rec("v2fly/domain-list-community","kingdee","a.com"),self.rec("v2fly/domain-list-community","google","b.com",["telemetry"]),self.rec("SagerNet/sing-geosite","google@ads","c.com",label_attr="ads")])
  s=audit(self.path)["summary"];self.assertEqual(s["v2fly_only_base_labels"],["google","kingdee"]);self.assertEqual(s["v2fly_only_attribute_pair_count"],1)
 def test_rule_mismatch_stays_candidate_review(self):
  self.write([self.rec("v2fly/domain-list-community","google","a.com"),self.rec("SagerNet/sing-geosite","google","b.com")])
  x=audit(self.path)["candidates"][0];self.assertEqual(x["mapping_status"],"candidate-review");self.assertEqual(x["exact_overlap_count"],0);self.assertFalse(x["public_export_allowed"])
if __name__=="__main__":unittest.main()

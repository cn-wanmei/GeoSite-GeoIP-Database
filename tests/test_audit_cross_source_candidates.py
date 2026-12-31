import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from audit_cross_source_candidates import audit
class CrossSourceCandidateTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"canonical.jsonl"
 def tearDown(self):self.tmp.cleanup()
 def rec(self,family,label,value,attrs=None,matcher="domain_suffix"):
  return {"source_family":family,"target_label":label,"matcher_type":matcher,"matcher_value":value,"label_attribute":label.split("@",1)[1] if family=="SagerNet/sing-geosite" and "@" in label else None,"rule_attributes":attrs or [],"logical_context":[],"invert":False}
 def write(self,rows):self.path.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
 def test_exact_cross_source_candidate(self):
  self.write([self.rec("v2fly/domain-list-community","google","google.com"),self.rec("SagerNet/sing-geosite","google","google.com")])
  s=audit(self.path);self.assertEqual(s["cross_source_exact_candidate_group_count"],1);self.assertEqual(s["shared_label_count"],1)
 def test_different_label_is_not_candidate(self):
  self.write([self.rec("v2fly/domain-list-community","google","google.com"),self.rec("SagerNet/sing-geosite","google@ads","google.com")])
  self.assertEqual(audit(self.path)["cross_source_exact_candidate_group_count"],0)
 def test_different_attributes_are_not_candidate(self):
  self.write([self.rec("v2fly/domain-list-community","google","google.com",["ads"]),self.rec("SagerNet/sing-geosite","google","google.com",["cn"])])
  self.assertEqual(audit(self.path)["cross_source_exact_candidate_group_count"],0)
 def test_attribute_variant_matches_v2fly_base_rule_attribute(self):
  self.write([self.rec("v2fly/domain-list-community","google","a.com",["ads","cn"])],[self.rec("SagerNet/sing-geosite","google@ads","a.com")])
  s=audit(self.path);self.assertEqual(s["attribute_variant_exact_overlap_rule_count"],1);self.assertEqual(s["attribute_variant_pairs_with_both_sides"],1)
 def test_attribute_variant_mismatch_is_counted_not_merged(self):
  self.write([self.rec("v2fly/domain-list-community","google","a.com",["ads"])],[self.rec("SagerNet/sing-geosite","google@ads","b.com")])
  s=audit(self.path);self.assertEqual(s["attribute_variant_v2fly_only_rule_count"],1);self.assertEqual(s["attribute_variant_sing_only_rule_count"],1)
 def test_unexpected_family_fails_closed(self):
  self.write([self.rec("unknown","google","google.com")])
  with self.assertRaisesRegex(ValueError,"unexpected source family"):audit(self.path)
 def test_source_label_differences_are_preserved(self):
  self.write([self.rec("v2fly/domain-list-community","kingdee","a.com"),self.rec("SagerNet/sing-geosite","google@ads","b.com")])
  s=audit(self.path);self.assertEqual(s["v2fly_only_labels"],["kingdee"]);self.assertEqual(s["sing_only_labels"],["google@ads"])
if __name__=="__main__":unittest.main()

import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from compare_sing_geosite_snapshots import compare
class SingSnapshotDiffTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"rules.jsonl"
 def tearDown(self):self.tmp.cleanup()
 def rec(self,source,value,attribute=None,version=2,ctx=None,invert=False):
  return {"source_label":"google","base_label":"google","attribute":attribute,"rule_set_version":version,"rule_type":"domain","rule_value":value,"logical_context":ctx or [],"invert":invert,"source_snapshot":{"source_id":"geosite.sagernet.sing-geosite-"+source}}
 def write(self,rows):self.path.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
 def test_identical_semantics_common(self):
  self.write([self.rec("stable","a.com"),self.rec("unstable","a.com")]);r=compare(self.path);self.assertEqual(r["common_unique_rule_count"],1);self.assertEqual(r["added_in_unstable_record_count"],0)
 def test_added_and_removed(self):
  self.write([self.rec("stable","old.com"),self.rec("unstable","new.com")]);r=compare(self.path);self.assertEqual(r["added_in_unstable_record_count"],1);self.assertEqual(r["removed_from_unstable_record_count"],1)
 def test_attribute_is_part_of_semantics(self):
  self.write([self.rec("stable","a.com","ads"),self.rec("unstable","a.com","cn")]);r=compare(self.path);self.assertEqual(r["added_in_unstable_record_count"],1);self.assertEqual(r["removed_from_unstable_record_count"],1)
 def test_logical_context_is_part_of_semantics(self):
  self.write([self.rec("stable","a.com",ctx=[{"mode":"and","invert":False,"path":[0]}]),self.rec("unstable","a.com",ctx=[])]);r=compare(self.path);self.assertEqual(r["added_in_unstable_record_count"],1);self.assertEqual(r["removed_from_unstable_record_count"],1)
 def test_duplicate_multiplicity_is_preserved(self):
  self.write([self.rec("stable","a.com"),self.rec("stable","a.com"),self.rec("unstable","a.com")]);r=compare(self.path);self.assertEqual(r["duplicate_multiplicity_diff_count"],1);self.assertEqual(r["removed_from_unstable_record_count"],1)
 def test_binary_format_version_is_not_semantic(self):
  self.write([self.rec("stable","a.com",version=1),self.rec("unstable","a.com",version=2)]);r=compare(self.path);self.assertEqual(r["common_unique_rule_count"],1);self.assertEqual(r["added_in_unstable_record_count"],0)
 def test_logical_path_index_is_not_semantic(self):
  self.write([self.rec("stable","a.com",ctx=[{"mode":"and","invert":False,"path":[0]}]),self.rec("unstable","a.com",ctx=[{"mode":"and","invert":False,"path":[7]}])]);r=compare(self.path);self.assertEqual(r["common_unique_rule_count"],1);self.assertEqual(r["added_in_unstable_record_count"],0)
 def test_unknown_source_fails_closed(self):
  self.write([{"source_snapshot":{"source_id":"unknown"}}])
  with self.assertRaisesRegex(ValueError,"unknown or missing"):compare(self.path)
if __name__=="__main__":unittest.main()

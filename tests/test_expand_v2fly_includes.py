import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from expand_v2fly_includes import expand,matches
class V2FlyIncludeExpansionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.manifest=self.root/"manifest.json";self.jsonl=self.root/"rules.jsonl"
  self.manifest.write_text(json.dumps({"source_id":"geosite.v2fly.domain-list-community","commit_sha":"a"*40,"file_count":3,"files":[{"path":"data/a"},{"path":"data/b"},{"path":"data/c"}]}),encoding="utf-8")
 def tearDown(self):self.tmp.cleanup()
 def rec(self,source,kind,value,attrs=None,line=1):
  return {"schema_version":"1.0.0","record_id":source+":"+kind+":"+value+":"+str(line),"dataset_kind":"geosite","record_kind":"include-reference" if kind=="include" else "domain-rule","source_label":source,"rule_type":kind,"rule_value":value,"attributes":attrs or [],"source_snapshot":{"line_number":line,"source_id":"geosite.v2fly.domain-list-community","upstream_commit":"a"*40},"raw_line":value}
 def write(self,rows):self.jsonl.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
 def test_positive_and_negative_attribute_filter(self):
  self.assertTrue(matches(["ads","cn"],["ads","-telemetry"]));self.assertFalse(matches(["ads","telemetry"],["ads","-telemetry"]));self.assertFalse(matches(["cn"],["ads"]))
 def test_expansion_filters_but_does_not_add_attributes(self):
  self.write([self.rec("a","include","b",["ads","-telemetry"]),self.rec("b","domain","ad.example",["ads"]),self.rec("b","domain","track.example",["ads","telemetry"]),self.rec("b","domain","cn.example",["cn"])])
  records,report=expand(self.jsonl,self.manifest);a=[x for x in records if x["target_label"]=="a"]
  self.assertEqual([x["rule_value"] for x in a],["ad.example"]);self.assertEqual(a[0]["attributes"],["ads"]);self.assertEqual(a[0]["include_chain"][0]["attributes"],["ads","-telemetry"])
 def test_nested_include_chain(self):
  self.write([self.rec("a","include","b"),self.rec("b","include","c"),self.rec("c","domain","x.example")])
  records,_=expand(self.jsonl,self.manifest);a=next(x for x in records if x["target_label"]=="a")
  self.assertEqual([x["to_label"] for x in a["include_chain"]],["b","c"])
 def test_missing_target_fails_closed(self):
  self.write([self.rec("a","include","missing")])
  with self.assertRaisesRegex(ValueError,"missing targets or cycles"):expand(self.jsonl,self.manifest)
 def test_cycle_fails_closed(self):
  self.write([self.rec("a","include","b"),self.rec("b","include","a")])
  with self.assertRaisesRegex(ValueError,"missing targets or cycles"):expand(self.jsonl,self.manifest)
 def test_duplicate_contributions_are_not_silently_deduplicated(self):
  self.write([self.rec("a","include","b",line=1),self.rec("a","include","b",line=2),self.rec("b","domain","x.example")])
  records,report=expand(self.jsonl,self.manifest);a=[x for x in records if x["target_label"]=="a"]
  self.assertEqual(len(a),2);self.assertEqual(report["per_label"]["a"]["duplicate_contribution_count"],1)
if __name__=="__main__":unittest.main()

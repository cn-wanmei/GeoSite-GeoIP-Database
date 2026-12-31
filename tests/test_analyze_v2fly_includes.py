import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from analyze_v2fly_includes import analyze
class IncludeGraphTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  self.manifest=self.root/"manifest.json";self.jsonl=self.root/"rules.jsonl"
  self.manifest.write_text(json.dumps({"source_id":"geosite.v2fly.domain-list-community","commit_sha":"a"*40,"file_count":3,"files":[{"path":"data/a"},{"path":"data/b"},{"path":"data/c"}]}),encoding="utf-8")
 def tearDown(self):self.tmp.cleanup()
 def write(self,records):self.jsonl.write_text("".join(json.dumps(x)+"\n" for x in records),encoding="utf-8")
 def rec(self,source,kind,value,attrs=None):
  return {"source_label":source,"rule_type":kind,"rule_value":value,"attributes":attrs or [],"record_id":source+":"+kind+":"+value,"source_snapshot":{"line_number":1}}
 def test_graph_edges_and_attributes_preserved(self):
  self.write([self.rec("a","include","b",["ads"]),self.rec("b","domain","b.example")])
  r=analyze(self.jsonl,self.manifest);self.assertEqual(r["summary"]["node_count"],3);self.assertEqual(r["summary"]["include_edge_count"],1);self.assertEqual(r["edges"][0]["attributes"],["ads"]);self.assertFalse(r["summary"]["expansion_performed"])
 def test_missing_target_reported(self):
  self.write([self.rec("a","include","missing")]);r=analyze(self.jsonl,self.manifest);self.assertEqual(r["summary"]["missing_target_edge_count"],1)
 def test_cycles_reported(self):
  self.write([self.rec("a","include","b"),self.rec("b","include","a")]);r=analyze(self.jsonl,self.manifest);self.assertEqual(r["summary"]["cycle_component_count"],1);self.assertEqual(r["cycle_components"],[["a","b"]])
 def test_self_loop_reported(self):
  self.write([self.rec("a","include","a")]);r=analyze(self.jsonl,self.manifest);self.assertEqual(r["summary"]["self_loop_count"],1)
 def test_unknown_source_label_fails(self):
  self.write([self.rec("missing","include","a")])
  with self.assertRaisesRegex(ValueError,"unknown source label"):analyze(self.jsonl,self.manifest)
if __name__=="__main__":unittest.main()

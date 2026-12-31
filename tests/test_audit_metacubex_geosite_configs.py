import json,sys,tempfile,unittest,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from audit_metacubex_geosite_configs import audit,build_label_index,git_blob_sha
COMMIT="1c2632157e3aa3e80c66d0ac74a9bc620a61e18d"
class MetaCubeXConfigAuditTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);(self.root/"configs").mkdir()
  self.files={"configs/geosite.yaml":b"rules:\n  full:\n    from: [{base: google}]\n  extra:\n    from: [{url: https://raw.githubusercontent.com/xishang0128/rules/main/x.list}]\n    add: [example.com]\n  proxy:\n    from: [{include: full}]\n","configs/geosite-lite.yaml":b"rules:\n  lite:\n    from: [{file: ./community/data/apple}]\n"}
  manifest_files=[]
  for name,data in self.files.items():
   (self.root/name).write_bytes(data);manifest_files.append({"path":name,"size_bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"git_blob_sha":git_blob_sha(data)})
  self.manifest=self.root/"manifest.json";self.manifest.write_text(json.dumps({"source_id":"geosite.metacubex.meta-rules-dat-config-files","upstream_repository":"MetaCubeX/meta-rules-dat","commit_sha":COMMIT,"license":"GPL-3.0","license_scope":"repository","files":manifest_files}),encoding="utf-8")
 def tearDown(self):self.tmp.cleanup()
 def test_key_union_and_include_graph(self):
  r=audit(self.root,self.manifest);self.assertEqual(r["summary"]["unique_config_key_count"],4);self.assertEqual(r["summary"]["include_edge_count"],1)
 def test_unknown_xishang_source_is_review(self):
  r=audit(self.root,self.manifest);extra=next(e for c in r["configs"] for e in c["entries"] if e["key"]=="extra");self.assertEqual(extra["license_status"],"review")
 def test_v2fly_dependencies_are_approved(self):
  r=audit(self.root,self.manifest);full=next(e for c in r["configs"] for e in c["entries"] if e["key"]=="full");self.assertEqual(full["dependencies"][0]["license_status"],"approved")
 def test_source_manifest_integrity_mismatch_fails(self):
  (self.root/"configs/geosite.yaml").write_text("rules: {}\n",encoding="utf-8")
  with self.assertRaisesRegex(ValueError,"integrity mismatch"):audit(self.root,self.manifest)
 def test_unresolved_include_fails(self):
  data=b"rules:\n  proxy:\n    from: [{include: missing}]\n";(self.root/"configs/geosite.yaml").write_bytes(data)
  mf=json.loads(self.manifest.read_text());item=next(x for x in mf["files"] if x["path"]=="configs/geosite.yaml");item.update(size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),git_blob_sha=git_blob_sha(data));self.manifest.write_text(json.dumps(mf),encoding="utf-8")
  with self.assertRaisesRegex(ValueError,"unresolved generator config include"):audit(self.root,self.manifest)
 def test_transitive_review_dependency_propagates(self):
  data=b"rules:\n  gfw:\n    from: [{file: ./gfwlist2dnsmasq/temp-gfwlist.txt}]\n  geo:\n    from: [{include: gfw}]\n"
  (self.root/"configs/geosite.yaml").write_bytes(data)
  mf=json.loads(self.manifest.read_text());item=next(x for x in mf["files"] if x["path"]=="configs/geosite.yaml");item.update(size_bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),git_blob_sha=git_blob_sha(data));self.manifest.write_text(json.dumps(mf),encoding="utf-8")
  r=audit(self.root,self.manifest);geo=next(e for c in r["configs"] for e in c["entries"] if e["key"]=="geo")
  self.assertEqual(geo["direct_license_status"],"approved");self.assertEqual(geo["license_status"],"review")
 def test_generator_config_keys_emit_valid_metadata_index(self):
  from validate_geosite_label_index import validate_index
  r=audit(self.root,self.manifest);index=build_label_index(r)
  schema=json.loads((ROOT/"schemas"/"geosite-label-index.schema.json").read_text(encoding="utf-8"))
  self.assertEqual(len(index["records"]),4);self.assertEqual(validate_index(index,schema),[])
  self.assertTrue(all(x["record_kind"]=="generator-config-key" and x["public_export_allowed"] is False for x in index["records"]))
 def test_unexpected_manifest_commit_fails(self):
  mf=json.loads(self.manifest.read_text());mf["commit_sha"]="b"*40;self.manifest.write_text(json.dumps(mf),encoding="utf-8")
  with self.assertRaisesRegex(ValueError,"identity/commit mismatch"):audit(self.root,self.manifest)
if __name__=="__main__":unittest.main()

import hashlib,json,sys,tempfile,unittest
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from parse_v2fly_geosite import git_blob_sha,parse_rule_line,parse_tree
class V2FlyRuleParserTests(unittest.TestCase):
 def test_plain_domain_default(self): self.assertEqual(parse_rule_line("example.com"),("domain","example.com",[]))
 def test_explicit_rule_types(self):
  self.assertEqual(parse_rule_line("full:example.com"),("full","example.com",[]));self.assertEqual(parse_rule_line("keyword:example"),("keyword","example",[]));self.assertEqual(parse_rule_line("regexp:^a[.]example$"),("regexp","^a[.]example$",[]))
 def test_include_preserved(self):\n  self.assertEqual(parse_rule_line("include:child"),("include","child",[]))\n  self.assertEqual(parse_rule_line("include:36kr @ads"),("include","36kr",["ads"]))
 def test_attributes_preserved(self): self.assertEqual(parse_rule_line("example.cn @cn @ads"),("domain","example.cn",["cn","ads"]))
 def test_comments_and_blanks(self):
  self.assertIsNone(parse_rule_line(" # comment"));self.assertIsNone(parse_rule_line("  "));self.assertEqual(parse_rule_line("example.com # inline"),("domain","example.com",[]))
 def test_unknown_token_fails_closed(self):
  with self.assertRaisesRegex(ValueError,"unsupported trailing token"): parse_rule_line("example.com unknown")
 def test_empty_include_fails(self):
  with self.assertRaisesRegex(ValueError,"invalid include"): parse_rule_line("include:")
 def test_git_blob_header(self):
  data=b"abc\n";self.assertEqual(git_blob_sha(data),hashlib.sha1(b"blob 4\0abc\n").hexdigest())
 def test_manifest_integrity_and_provenance(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);data=root/"data";data.mkdir();payload=b"# demo\ninclude:child\nexample.com @cn\nfull:exact.example\n";(data/"demo").write_bytes(payload)
   m={"source_id":"geosite.v2fly.domain-list-community","upstream_repository":"v2fly/domain-list-community","commit_sha":"a"*40,"license":"MIT","license_scope":"repository","file_count":1,"files":[{"path":"data/demo","git_blob_sha":git_blob_sha(payload),"sha256":hashlib.sha256(payload).hexdigest(),"size_bytes":len(payload)}]}
   mp=root/"manifest.json";mp.write_text(json.dumps(m),encoding="utf-8");records,summary=parse_tree(data,mp)
   self.assertEqual(len(records),3);self.assertEqual(summary["include_reference_count"],1);self.assertTrue(all(x["source_snapshot"]["content_sha256"]==hashlib.sha256(payload).hexdigest() for x in records));self.assertTrue(all(x["public_export_allowed"] is False for x in records))
   schema=json.loads((ROOT/"schemas"/"geosite-rule-record.schema.json").read_text(encoding="utf-8"));v=Draft202012Validator(schema,format_checker=FormatChecker());self.assertTrue(all(not list(v.iter_errors(x)) for x in records))
 def test_manifest_sha_mismatch_fails(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);data=root/"data";data.mkdir();payload=b"example.com\n";(data/"demo").write_bytes(payload)
   m={"source_id":"geosite.v2fly.domain-list-community","upstream_repository":"v2fly/domain-list-community","commit_sha":"a"*40,"license":"MIT","license_scope":"repository","file_count":1,"files":[{"path":"data/demo","git_blob_sha":git_blob_sha(payload),"sha256":"0"*64,"size_bytes":len(payload)}]}
   mp=root/"manifest.json";mp.write_text(json.dumps(m),encoding="utf-8")
   with self.assertRaisesRegex(ValueError,"SHA256 mismatch"): parse_tree(data,mp)
 def test_unapproved_license_fails(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);data=root/"data";data.mkdir();mp=root/"manifest.json";mp.write_text(json.dumps({"source_id":"geosite.v2fly.domain-list-community","upstream_repository":"v2fly/domain-list-community","commit_sha":"a"*40,"license":"NOASSERTION","license_scope":"unknown","file_count":0,"files":[]}),encoding="utf-8")
   with self.assertRaisesRegex(ValueError,"reviewed repository-scoped MIT"): parse_tree(data,mp)
if __name__=="__main__": unittest.main()

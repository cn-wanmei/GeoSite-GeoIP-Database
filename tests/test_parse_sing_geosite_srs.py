import json,sys,unittest
from pathlib import Path
from jsonschema import Draft202012Validator,FormatChecker
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from parse_sing_geosite_srs import extract_domain_records,safe_srs_name
COMMIT="a"*40;BLOB="b"*40;SHA="c"*64;LIC="d"*40
class SingGeoSiteParserTests(unittest.TestCase):
 def test_stable_base_label_and_domain_suffix(self):
  rows,v=extract_domain_records({"version":2,"rules":[{"domain":["example.com"],"domain_suffix":["example.net"]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
  self.assertEqual(v,2);self.assertEqual([x["rule_type"] for x in rows],["domain","domain_suffix"]);self.assertEqual(rows[0]["source_snapshot"]["content_sha256"],SHA)
 def test_license_review_status_and_reason_are_propagated(self):
  rows,_=extract_domain_records({"version":2,"rules":[{"domain":["example.com"]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC,"review","snapshot license scope not confirmed")
  self.assertEqual(rows[0]["source_snapshot"]["license_status"],"review")
  self.assertEqual(rows[0]["source_snapshot"]["license_review_reason"],"snapshot license scope not confirmed")
 def test_attribute_variant_preserved(self):
  rows,_=extract_domain_records({"version":3,"rules":[{"domain_keyword":["track"]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"google@ads",BLOB,SHA,LIC)
  self.assertEqual(rows[0]["base_label"],"google");self.assertEqual(rows[0]["attribute"],"ads")
 def test_unstable_snapshot_identity_preserved(self):
  rows,_=extract_domain_records({"version":2,"rules":[{"domain":["example.com"]}]},"geosite.sagernet.sing-geosite-unstable",COMMIT,"example",BLOB,SHA,LIC)
  self.assertEqual(rows[0]["source_snapshot"]["source_id"],"geosite.sagernet.sing-geosite-unstable")
 def test_logical_context_and_invert_preserved(self):
  doc={"version":3,"rules":[{"type":"logical","mode":"and","invert":True,"rules":[{"domain":["example.com"]}]}]}
  rows,_=extract_domain_records(doc,"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
  self.assertEqual(rows[0]["logical_context"],[{"mode":"and","invert":True,"path":[0]}])
 def test_default_invert_preserved(self):
  rows,_=extract_domain_records({"version":2,"rules":[{"domain":["example.com"],"invert":True}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
  self.assertTrue(rows[0]["invert"])
 def test_unsupported_non_domain_fields_fail_closed(self):
  with self.assertRaisesRegex(ValueError,"non-domain fields"): extract_domain_records({"version":2,"rules":[{"domain":["example.com"],"ip_cidr":["1.1.1.0/24"]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
 def test_invalid_logical_rule_fails(self):
  with self.assertRaisesRegex(ValueError,"malformed logical"): extract_domain_records({"version":2,"rules":[{"type":"logical","mode":"xor","rules":[]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
 def test_empty_default_rule_fails(self):
  with self.assertRaisesRegex(ValueError,"no domain fields"): extract_domain_records({"version":2,"rules":[{"invert":True}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
 def test_record_matches_schema(self):
  rows,_=extract_domain_records({"version":2,"rules":[{"domain":["example.com"]}]},"geosite.sagernet.sing-geosite-stable",COMMIT,"example",BLOB,SHA,LIC)
  schema=json.loads((ROOT/"schemas"/"sing-geosite-rule-record.schema.json").read_text(encoding="utf-8"));v=Draft202012Validator(schema,format_checker=FormatChecker())
  self.assertEqual(list(v.iter_errors(rows[0])),[])
 def test_safe_file_name(self):
  self.assertEqual(safe_srs_name("geosite-google@ads.srs"),"geosite-google@ads.srs")
  with self.assertRaisesRegex(ValueError,"unsafe or unsupported"): safe_srs_name("../geosite-google.srs")
if __name__=="__main__":unittest.main()

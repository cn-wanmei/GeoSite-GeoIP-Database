import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"tools"))
from canonicalize_geosite_candidates import canonicalize,convert,main
from unittest.mock import patch
class CanonicalGeoSiteTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.v=self.root/"v.jsonl";self.s=self.root/"s.jsonl"
 def tearDown(self):self.tmp.cleanup()
 def vrec(self,label,value,attrs=None,chain=None):
  return {"target_label":label,"rule_type":"domain","rule_value":value,"attributes":attrs or [],
   "origin":{"source_label":"source-label","record_id":"v-id","source_snapshot":{"source_id":"geosite.v2fly.domain-list-community","upstream_repository":"v2fly/domain-list-community","upstream_commit":"a"*40,"source_path":"data/a","line_number":2,"git_blob_sha":"b"*40,"content_sha256":"c"*64,"license":"MIT","license_scope":"repository","license_status":"approved","license_evidence_url":"https://example.com/LICENSE"},"raw_line":value},"include_chain":chain or []}
 def srec(self,source_id,commit,label,value,version=1,path=[0]):
  return {"source_label":label,"base_label":label,"attribute":None,"rule_set_version":version,"rule_type":"domain","rule_value":value,"logical_context":[{"mode":"and","invert":False,"path":path}],"invert":False,"record_id":"s-"+source_id,
   "source_snapshot":{"source_id":source_id,"upstream_repository":"SagerNet/sing-geosite","upstream_commit":commit,"source_path":"geosite-"+label+".srs","git_blob_sha":"d"*40,"content_sha256":"e"*64,"license":"GPL-3.0-or-later","license_scope":"repository","license_status":"review","license_commit":"f"*40,"license_review_reason":"test fixture pending review","license_evidence_url":"https://example.com/LICENSE"}}
 def write(self,v,s):self.v.write_text("".join(json.dumps(x)+"\n" for x in v),encoding="utf-8");self.s.write_text("".join(json.dumps(x)+"\n" for x in s),encoding="utf-8")
 def test_v2fly_domain_maps_to_suffix_and_idna_lowercase(self):
  self.write([self.vrec("google","BÜCHER.example.")],[]);r,_=canonicalize(self.v,self.s);self.assertEqual(r[0]["matcher_type"],"domain_suffix");self.assertEqual(r[0]["matcher_value"],"xn--bcher-kva.example")
 def test_license_review_metadata_is_preserved(self):
  self.write([], [self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"example","example.com")])
  r,_=canonicalize(self.v,self.s)
  snap=r[0]["source_snapshots"][0]
  self.assertEqual(snap["license_status"],"review")
  self.assertEqual(snap["license_review_reason"],"test fixture pending review")
 def test_sing_domain_maps_to_exact_domain(self):
  self.write([], [self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"example","example.com")])
  r,_=canonicalize(self.v,self.s);self.assertEqual(r[0]["matcher_type"],"domain")
 def test_sing_domain_suffix_remains_suffix(self):
  x=self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"example","example.com")
  x["rule_type"]="domain_suffix"
  self.write([], [x]);r,_=canonicalize(self.v,self.s);self.assertEqual(r[0]["matcher_type"],"domain_suffix")
 def test_v2fly_domain_and_sing_domain_are_not_typed_overlap(self):
  self.write([self.vrec("example","example.com")],[self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"example","example.com")])
  r,summary=canonicalize(self.v,self.s)
  self.assertEqual(len(r),2)
  self.assertEqual({x["matcher_type"] for x in r},{"domain_suffix","domain"})
  self.assertEqual(summary["cross_source_exact_candidate_group_count"],0)
 def test_leading_dot_domain_suffix_is_preserved(self):
  x=self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"example",".alibaba",1);x["rule_type"]="domain_suffix"
  self.write([], [x])
  r,_=canonicalize(self.v,self.s);self.assertEqual(r[0]["matcher_value"],".alibaba")
 def test_full_maps_to_exact_domain(self):
  x=self.vrec("x","example.com");x["rule_type"]="full";self.write([x],[]);r,_=canonicalize(self.v,self.s);self.assertEqual(r[0]["matcher_type"],"domain")
 def test_stable_and_unstable_merge_with_both_snapshots(self):
  self.write([], [self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"google","a.com",1,[0]),self.srec("geosite.sagernet.sing-geosite-unstable","b"*40,"google","a.com",2,[9])])
  r,summary=canonicalize(self.v,self.s);self.assertEqual(len(r),1);self.assertEqual(len(r[0]["source_snapshots"]),2);self.assertEqual(summary["merged_duplicate_contribution_count"],1)
 def test_v2fly_and_sing_families_are_not_auto_merged(self):
  self.write([self.vrec("google","a.com")],[self.srec("geosite.sagernet.sing-geosite-stable","a"*40,"google","a.com")])
  r,summary=canonicalize(self.v,self.s);self.assertEqual(len(r),2);self.assertFalse(summary["cross_source_auto_merge_performed"])
 def test_provenance_is_merged_for_duplicate_v2fly_contributions(self):
  a=self.vrec("google","a.com");b=self.vrec("google","a.com",chain=[{"from_label":"google","to_label":"child","attributes":[],"include_record_id":"inc","include_line":1}]);self.write([a,b],[])
  r,summary=canonicalize(self.v,self.s);self.assertEqual(len(r),1);self.assertEqual(len(r[0]["provenance"]),2)
 def test_unsupported_matcher_fails_closed(self):
  x=self.vrec("google","a.com");x["rule_type"]="include";self.write([x],[])
  with self.assertRaisesRegex(ValueError,"unsupported rule type"):canonicalize(self.v,self.s)
 def test_v2fly_only_without_sing_input(self):
  self.write([self.vrec("google","a.com"),self.vrec("google","a.com")],[])
  r,summary=canonicalize(self.v)
  self.assertEqual(len(r),1)
  self.assertEqual(summary["input_families"],["v2fly/domain-list-community"])
  self.assertEqual(summary["cross_source_exact_candidate_group_count"],0)
  self.assertFalse(summary["public_export_allowed"])
  self.assertEqual(r[0]["source_snapshots"][0]["license_status"],"approved")
 def test_cli_v2fly_only_without_sing_flag(self):
  self.write([self.vrec("google","a.com")],[])
  out=self.root/"out.jsonl";summ=self.root/"summary.json"
  with patch.object(sys,"argv",["canonicalize","--v2fly",str(self.v),"--output",str(out),"--summary",str(summ)]):
   self.assertEqual(main(),0)
  self.assertEqual(len(out.read_text(encoding="utf-8").splitlines()),1)
  self.assertEqual(json.loads(summ.read_text(encoding="utf-8"))["input_families"],["v2fly/domain-list-community"])

 def crec(self,value,line=1):
  return {"source_label":"china-list","rule_type":"domain_suffix","rule_value":value,"attributes":[],"record_id":f"c-{line}","raw_line":f"server=/{value}/114.114.114.114","source_snapshot":{"source_id":"geosite.felixonmars.dnsmasq-china-list","upstream_repository":"felixonmars/dnsmasq-china-list","upstream_commit":"c"*40,"source_path":"accelerated-domains.china.conf","line_number":line,"git_blob_sha":"d"*40,"content_sha256":"e"*64,"license":"WTFPL","license_scope":"repository","license_status":"approved","license_evidence_url":"https://example.com/LICENSE"}}
 def test_china_list_only_canonical_dedup(self):
  c=self.root/"c.jsonl";c.write_text("".join(json.dumps(x)+"\n" for x in [self.crec("example.com",1),self.crec("EXAMPLE.com.",2),self.crec("cn",3)]),encoding="utf-8")
  r,summary=canonicalize(china_list_jsonl=c)
  self.assertEqual(len(r),2);self.assertEqual(summary["input_families"],["felixonmars/dnsmasq-china-list"])
  self.assertEqual({x["target_label"] for x in r},{"china-list"})
  self.assertEqual({x["matcher_type"] for x in r},{"domain_suffix"})
  dup=[x for x in r if x["matcher_value"]=="example.com"][0]
  self.assertEqual(len(dup["provenance"]),2)
  self.assertEqual(dup["source_snapshots"][0]["license"],"WTFPL")
  self.assertEqual(dup["source_snapshots"][0]["license_status"],"approved")
 def test_china_list_not_merged_into_cn(self):
  self.write([self.vrec("cn","example.com"),self.vrec("geolocation-cn","example.com")],[])
  c=self.root/"c.jsonl";c.write_text(json.dumps(self.crec("example.com"))+"\n",encoding="utf-8")
  r,summary=canonicalize(self.v,china_list_jsonl=c)
  self.assertEqual(len(r),3)
  self.assertEqual({x["target_label"] for x in r},{"cn","geolocation-cn","china-list"})
  self.assertFalse(summary["cross_source_auto_merge_performed"])
 def test_no_input_fails_closed(self):
  with self.assertRaisesRegex(ValueError,"at least one input"):canonicalize()
if __name__=="__main__":unittest.main()

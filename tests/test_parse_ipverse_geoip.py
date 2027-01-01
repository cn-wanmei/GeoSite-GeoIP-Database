import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from parse_ipverse_geoip import parse_prefix_document, parse_as_metadata_csv, verify_file, build_source_file_record, source_file_id, check_as_metadata_parity

def item(data):
 return {"size_bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"git_blob_sha":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\\0"+data).hexdigest()}

class IpverseGeoIPParserTests(unittest.TestCase):
 def test_as_ip_blocks_semantics_and_nullable_country(self):
  data=json.dumps({"asn":1234,"metadata":{"handle":"TEST","description":"Example","countryCode":None,"origin":"authoritative"},"prefixes":{"ipv4":["192.0.2.0/24"],"ipv6":["2001:db8::/32"]}}).encode()
  rows=parse_prefix_document("as-ip-blocks","as/1234/aggregated.json",data,"a"*40,item(data))
  prefixes=[x for x in rows if x["dataset_kind"]=="ip-prefix"]
  metadata=next(x for x in rows if x["dataset_kind"]=="asn-metadata")
  self.assertEqual([x["address_family"] for x in prefixes],[4,6])
  self.assertEqual(prefixes[0]["semantics"],"asn-origin-prefix")
  self.assertEqual(metadata["semantics"],"asn-origin-metadata")
  self.assertIsNone(metadata["country_code"])

 def test_country_delegation_is_distinct_from_registration_country(self):
  data=json.dumps({"country":"Example","countryCode":"EX","delegationStatus":["allocated"],"prefixes":{"ipv4":["192.0.2.0/24"],"ipv6":[]}}).encode()
  rows=parse_prefix_document("country-ip-blocks","country/ex/aggregated.json",data,"b"*40,item(data))
  prefix=next(x for x in rows if x["dataset_kind"]=="ip-prefix")
  metadata=next(x for x in rows if x["dataset_kind"]=="country-metadata")
  self.assertEqual(prefix["semantics"],"rir-delegated-country")
  self.assertEqual(prefix["delegation_status"],["allocated"])
  self.assertEqual(metadata["semantics"],"rir-delegated-country-metadata")

 def test_geo_registration_country_has_separate_semantics(self):
  data=json.dumps({"country":"Example","countryCode":"EX","exportMode":"aggregated","prefixes":{"ipv4":[],"ipv6":["2001:db8::/32"]}}).encode()
  rows=parse_prefix_document("geo-ip-blocks","country/ex/ex.json",data,"c"*40,item(data))
  prefix=next(x for x in rows if x["dataset_kind"]=="ip-prefix")
  metadata=next(x for x in rows if x["dataset_kind"]=="country-metadata")
  self.assertEqual(prefix["semantics"],"network-registration-country")
  self.assertEqual(metadata["semantics"],"network-registration-country-metadata")

 def test_rejects_asn_path_mismatch(self):
  data=json.dumps({"asn":1234,"metadata":{},"prefixes":{"ipv4":[],"ipv6":[]}}).encode()
  with self.assertRaisesRegex(ValueError,"ASN does not match"):
   parse_prefix_document("as-ip-blocks","as/4321/aggregated.json",data,"a"*40,item(data))

 def test_rejects_noncanonical_prefix(self):
  data=json.dumps({"country":"Example","countryCode":"EX","prefixes":{"ipv4":["192.0.2.1/24"],"ipv6":[]}}).encode()
  with self.assertRaises(ValueError):
   parse_prefix_document("geo-ip-blocks","country/ex/ex.json",data,"c"*40,item(data))

 def test_as_metadata_csv(self):
  data=b"asn,handle,description,country-code"+bytes([10])+b"64500,TEST-AS,Example Org,US"+bytes([10])
  rows=parse_as_metadata_csv("as.csv",data,"d"*40,item(data))
  self.assertEqual(rows[0]["asn"],64500)
  self.assertEqual(rows[0]["metadata"]["handle"],"TEST-AS")
  self.assertEqual(rows[0]["semantics"],"asn-registration-metadata")

 def test_as_metadata_parity_accepts_xx_null_mapping(self):
  csv_data=b"asn,handle,description,country-code"+bytes([10])+b"64500,TEST-AS,Example Org,US"+bytes([10])+b"64501,UNKNOWN-AS,Unknown Org,XX"+bytes([10])
  json_data=json.dumps([{"asn":64500,"metadata":{"handle":"TEST-AS","description":"Example Org","countryCode":"US"}},{"asn":64501,"metadata":{"handle":"UNKNOWN-AS","description":"Unknown Org","countryCode":None}}]).encode()
  result=check_as_metadata_parity(csv_data,json_data)
  self.assertEqual(result,{"row_count":2,"unknown_country_count":1})

 def test_as_metadata_parity_rejects_tampered_json(self):
  csv_data=b"asn,handle,description,country-code"+bytes([10])+b"64500,TEST-AS,Example Org,US"+bytes([10])
  for payload in (
   [{"asn":64500,"metadata":{"handle":"OTHER","description":"Example Org","countryCode":"US"}}],
   [{"asn":64500,"metadata":{"handle":"TEST-AS","description":"Example Org","countryCode":"CN"}}],
   [{"asn":64501,"metadata":{"handle":"TEST-AS","description":"Example Org","countryCode":"US"}}],
   [],
  ):
   with self.assertRaisesRegex(ValueError,"parity"):
    check_as_metadata_parity(csv_data,json.dumps(payload).encode())

 def test_verifies_file_hashes(self):
  import tempfile
  data=b"{}"
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/"sample.json"
   path.write_bytes(data)
   with self.assertRaisesRegex(ValueError,"SHA256 mismatch"):
    verify_file(path,{"size_bytes":len(data),"sha256":"0"*64,"git_blob_sha":"0"*40})

 def test_file_inventory_record_preserves_license_and_hash_evidence(self):
  summary={"license_scope":"dataset","captured_at":"2027-01-01T00:00:00Z","tree_sha":"a"*40,"license_file_sha256":"b"*64,"license_file_blob_sha":"c"*40,"readme_sha256":"d"*64,"readme_blob_sha":"e"*40}
  item={"git_blob_sha":"f"*40,"sha256":"1"*64,"size_bytes":123}
  row=build_source_file_record("country-ip-blocks","country/us/aggregated.json","2"*40,item,summary)
  self.assertEqual(row["license_scope"],"dataset")
  self.assertEqual(row["license_file_sha256"],"b"*64)
  self.assertEqual(row["git_blob_sha"],"f"*40)
  self.assertEqual(row["source_file_id"],source_file_id("geoip.ipverse.country-ip-blocks","2"*40,"country/us/aggregated.json"))

 def test_normalized_record_references_source_file_without_repeating_hashes(self):
  data=json.dumps({"country":"Example","countryCode":"EX","prefixes":{"ipv4":["192.0.2.0/24"],"ipv6":[]}}).encode()
  row=next(x for x in parse_prefix_document("geo-ip-blocks","country/ex/ex.json",data,"c"*40,item(data)) if x["dataset_kind"]=="ip-prefix")
  self.assertIn("source_file_id",row)
  self.assertNotIn("provenance",row)
  self.assertNotIn("source",row)

 def test_cli_imports_all_four_products_with_source_file_inventory(self):
  import subprocess
  import tempfile
  products={
   "as-ip-blocks":("a"*40,"as/1234/aggregated.json",json.dumps({"asn":1234,"metadata":{"handle":"TEST-AS","description":"Test","countryCode":None},"prefixes":{"ipv4":["192.0.2.0/24"],"ipv6":[]}}).encode()),
   "country-ip-blocks":("b"*40,"country/us/aggregated.json",json.dumps({"country":"United States","countryCode":"US","delegationStatus":["allocated"],"prefixes":{"ipv4":["198.51.100.0/24"],"ipv6":[]}}).encode()),
   "geo-ip-blocks":("c"*40,"country/us/us.json",json.dumps({"country":"United States","countryCode":"US","exportMode":"aggregated","prefixes":{"ipv4":[],"ipv6":["2001:db8::/32"]}}).encode()),
   "as-metadata":("d"*40,"as.csv",b"asn,handle,description,country-code"+bytes([10])+b"64500,TEST-AS,Test Org,US"+bytes([10])),
  }
  source_ids={"as-ip-blocks":"geoip.ipverse.as-ip-blocks","country-ip-blocks":"geoip.ipverse.country-ip-blocks","geo-ip-blocks":"geoip.ipverse.geo-ip-blocks","as-metadata":"geoip.ipverse.as-metadata"}
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); summary_root=root/"manifests/generated/geoip/ipverse"
   for product,(commit,source_path,data) in products.items():
    product_dir=summary_root/product; product_dir.mkdir(parents=True)
    entries=[]
    def add_file(path,content):
     source_dir=root/"sources/geoip/ipverse"/product/commit/Path(path).parent
     source_dir.mkdir(parents=True,exist_ok=True)
     (source_dir/Path(path).name).write_bytes(content)
     entries.append({"path":path,"git_blob_sha":hashlib.sha1(b"blob "+str(len(content)).encode()+bytes([0])+content).hexdigest(),"sha256":hashlib.sha256(content).hexdigest(),"size_bytes":len(content)})
    add_file(source_path,data)
    if product=="as-metadata":
     add_file("as.json",json.dumps([{"asn":64500,"metadata":{"handle":"TEST-AS","description":"Test Org","countryCode":"US"}}]).encode())
    else:
     if product=="as-ip-blocks":
      alternatives=[("as/1234/ipv4-aggregated.txt",b"# AS1234\\n192.0.2.0/24\\n"),("as/1234/ipv6-aggregated.txt",b"# AS1234\\n")]
     elif product=="country-ip-blocks":
      alternatives=[("country/us/ipv4-aggregated.txt",b"# Country: United States (US)\\n198.51.100.0/24\\n"),("country/us/ipv6-aggregated.txt",b"# Country: United States (US)\\n")]
     else:
      alternatives=[("country/us/us-ipv4.txt",b"# Country: United States (US)\\n"),("country/us/us-ipv6.txt",b"# Country: United States (US)\\n2001:db8::/32\\n")]
     for path,content in alternatives: add_file(path,content)
    manifest_rel=f"manifests/generated/geoip/ipverse/{product}/{commit}.jsonl"
    (root/manifest_rel).parent.mkdir(parents=True,exist_ok=True)
    (root/manifest_rel).write_text("".join(json.dumps(x)+chr(10) for x in entries),encoding="utf-8")
    summary={"source_id":source_ids[product],"product":product,"commit_sha":commit,"tree_sha":"e"*40,"captured_at":"2027-01-01T00:00:00Z","license":"CC0-1.0","license_scope":"repository" if product=="geo-ip-blocks" else "dataset","license_file_sha256":"f"*64,"license_file_blob_sha":"1"*40,"readme_sha256":"2"*64,"readme_blob_sha":"3"*40,"manifest_jsonl":manifest_rel,"data_file_count":len(entries),"manifest_record_count":len(entries),"data_total_bytes":sum(x["size_bytes"] for x in entries),"validation_record_count":2,"metadata_warning_count":0,"metadata_warning_file_count":0,"public_distribution_allowed":True}
    (product_dir/f"{commit}.json").write_text(json.dumps(summary),encoding="utf-8")
   out=root/"out"
   command=[sys.executable,str(ROOT/"tools/parse_ipverse_geoip.py"),"--source-root",str(root),"--summary-dir",str(summary_root),"--output-dir",str(out),"--schema",str(ROOT/"schemas/geoip-source-record.schema.json"),"--source-file-schema",str(ROOT/"schemas/geoip-source-file.schema.json")]
   result=subprocess.run(command,capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stdout+chr(10)+result.stderr)
   self.assertEqual(len(list(out.glob("*.source-files.jsonl"))),4)
   self.assertEqual(len(list(out.glob("*.records.jsonl"))),4)
   snapshots=json.loads((out/"source-snapshots.json").read_text())["sources"]
   self.assertEqual(len(snapshots),4)
   self.assertEqual(sum(len((out/f"{p}.records.jsonl").read_text().splitlines()) for p in products),7)
   self.assertEqual(snapshots[0]["source_files_verified"],3)

if __name__=="__main__": unittest.main()

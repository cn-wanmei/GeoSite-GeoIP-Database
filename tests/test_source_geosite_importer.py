import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from import_source_geosite_labels import convert_entry,import_jsonl,label_from_path

FIXTURE=ROOT/"tests"/"fixtures"/"source_geosite_file_manifests.jsonl"

class SourceGeoSiteImporterTests(unittest.TestCase):
 def test_v2fly_path_maps_to_base_label(self):
  self.assertEqual(label_from_path("geosite.v2fly.domain-list-community","data/google"),("base-label","google",None))
 def test_sing_attribute_path_preserves_attribute(self):
  self.assertEqual(label_from_path("geosite.sagernet.sing-geosite-stable","geosite-google@ads.srs"),("attribute-variant","google@ads","ads"))
 def test_imports_supported_sources_and_skips_review_only_other_source(self):
  index=import_jsonl([FIXTURE])
  self.assertEqual(len(index["records"]),2)
  self.assertEqual({x["source_label"] for x in index["records"]},{"google","google@ads"})
  self.assertTrue(all(x["public_export_allowed"] is False for x in index["records"]))
 def test_does_not_fabricate_content_sha256(self):
  index=import_jsonl([FIXTURE])
  for record in index["records"]:
   self.assertIsNone(record["source_snapshot"]["content_sha256"])
   self.assertEqual(record["source_snapshot"]["content_state"],"not-collected")
 def test_rejects_unresolved_obligation_ids(self):
  entry=json.loads(FIXTURE.read_text().splitlines()[0])
  entry["license_review"]["status"]="approved-with-obligations"
  with self.assertRaisesRegex(ValueError,"explicit obligation IDs required"):
   convert_entry(entry)
 def test_rejects_invalid_git_blob_sha(self):
  entry=json.loads(FIXTURE.read_text().splitlines()[0])
  entry["snapshot"]["tree_or_blob_sha"]="bad"
  with self.assertRaisesRegex(ValueError,"invalid Git blob SHA"):
   convert_entry(entry)
 def test_rejects_non_root_v2fly_paths(self):
  with self.assertRaisesRegex(ValueError,"unsupported v2fly GeoSite path"):
   label_from_path("geosite.v2fly.domain-list-community","data/nested/google")
 def test_rejects_duplicate_records(self):
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/"duplicate.jsonl"
   line=FIXTURE.read_text().splitlines()[0]
   path.write_text(line+"\n"+line+"\n",encoding="utf-8")
   with self.assertRaisesRegex(ValueError,"duplicate record_id"):
    import_jsonl([path])

if __name__=="__main__": unittest.main()

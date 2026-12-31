import copy
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from validate_geosite_label_index import DEFAULT_SCHEMA,validate_index

SCHEMA=json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))
FIXTURE=ROOT/"tests"/"fixtures"/"geosite_label_index.json"

def load():
 return json.loads(FIXTURE.read_text(encoding="utf-8"))

class GeoSiteLabelIndexTests(unittest.TestCase):
 def test_fixture_contains_base_attribute_and_generator_config_records(self):
  doc=load()
  self.assertEqual(validate_index(doc,SCHEMA),[])
  self.assertEqual({x["record_kind"] for x in doc["records"]},{"base-label","attribute-variant","generator-config-key"})
 def test_attribute_variant_must_match_base_and_attribute(self):
  doc=load()
  doc["records"][1]["source_label"]="google@cn"
  errors=validate_index(doc,SCHEMA)
  self.assertTrue(any("source_label must equal base_label@attribute" in x for x in errors))
 def test_base_label_cannot_have_attribute(self):
  doc=load()
  doc["records"][0]["attribute"]="ads"
  self.assertTrue(any("base-label must not carry attribute" in x for x in validate_index(doc,SCHEMA)))
 def test_generator_config_key_cannot_be_normalized_as_a_domain_rule(self):
  doc=load()
  doc["records"][2]["mapping"]["status"]="approved"
  self.assertTrue(any("mapping must be not-applicable" in x for x in validate_index(doc,SCHEMA)))
 def test_approved_mapping_requires_evidence(self):
  doc=load()
  m=doc["records"][0]["mapping"]
  m.update({"status":"approved","normalized_label_id":"google","normalized_label":"google","evidence_refs":[]})
  self.assertTrue(any("approved mapping requires" in x for x in validate_index(doc,SCHEMA)))
 def test_not_collected_content_cannot_claim_sha256(self):
  doc=load()
  doc["records"][0]["source_snapshot"]["content_sha256"]="a"*64
  self.assertTrue(any("not-collected content cannot claim" in x for x in validate_index(doc,SCHEMA)))
 def test_public_export_is_always_disabled_for_label_index_records(self):
  doc=load()
  doc["records"][0]["public_export_allowed"]=True
  self.assertTrue(validate_index(doc,SCHEMA))
 def test_duplicate_record_id_is_rejected(self):
  doc=load()
  doc["records"].append(copy.deepcopy(doc["records"][0]))
  self.assertTrue(any("duplicate record_id" in x for x in validate_index(doc,SCHEMA)))

if __name__=="__main__": unittest.main()

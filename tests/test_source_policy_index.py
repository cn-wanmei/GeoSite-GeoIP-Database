import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from validate_source_policy_index import validate_policy_index, revision_for

class SourcePolicyIndexTests(unittest.TestCase):
 def fixture(self,root,status="review",public=False):
  source_id="geosite.sagernet.sing-geosite-stable"
  commit="a"*40
  row={"source_id":source_id,"upstream":{"commit_sha":commit},"license_review":{"status":status},"collection_policy":{"public_distribution_allowed":public},"tags":["geosite",f"license-{status}"]}
  manifest=root/f"{source_id}@{commit}.policy-{revision_for([row])}.jsonl"
  manifest.write_text(json.dumps(row)+"\n",encoding="utf-8")
  index={"schema_version":"1.0.0","index_type":"mutable-current-license-policy-pointer","sources":[{"source_id":source_id,"upstream_commit":commit,"policy_revision":revision_for([row]),"manifest_path":manifest.name,"license_status":status,"public_distribution_allowed":public}]}
  return index,manifest

 def test_accepts_current_review_pointer(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); index,_=self.fixture(root)
   self.assertEqual(validate_policy_index(index,root),[])

 def test_rejects_stale_approved_manifest_when_index_says_review(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); index,manifest=self.fixture(root,status="approved",public=True)
   index["sources"][0]["license_status"]="review"
   index["sources"][0]["public_distribution_allowed"]=False
   errors=validate_policy_index(index,root)
   self.assertTrue(any("license status differs" in x for x in errors))
   self.assertTrue(any("public_distribution_allowed differs" in x for x in errors))

 def test_rejects_missing_manifest(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); index,_=self.fixture(root)
   (root/index["sources"][0]["manifest_path"]).unlink()
   self.assertTrue(any("manifest missing" in x for x in validate_policy_index(index,root)))

 def test_rejects_path_traversal(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp); index,_=self.fixture(root)
   index["sources"][0]["manifest_path"]="../outside.jsonl"
   self.assertTrue(any("unsafe" in x for x in validate_policy_index(index,root)))

if __name__=="__main__": unittest.main()

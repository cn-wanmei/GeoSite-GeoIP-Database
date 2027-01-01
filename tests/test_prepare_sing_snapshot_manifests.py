import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.prepare_sing_snapshot_manifests import build_manifest, git_blob_sha


class PrepareSingSnapshotManifestsTest(unittest.TestCase):
    def test_manifest_entries_and_review_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "geosite-cn.srs").write_bytes(b"abc")
            (root / "geosite-github.srs").write_bytes(b"defg")
            (root / "README.md").write_bytes(b"ignore")
            manifest = build_manifest(root, "rule-set", "7" * 40)
            self.assertEqual(manifest["file_count"], 2)
            self.assertEqual(manifest["license_status"], "review")
            self.assertFalse(manifest["public_export_allowed"])
            entry = manifest["files"][0]
            self.assertEqual(entry["path"], "geosite-cn.srs")
            self.assertEqual(entry["sha256"], hashlib.sha256(b"abc").hexdigest())
            self.assertEqual(entry["git_blob_sha"], git_blob_sha(b"abc"))
            self.assertEqual(entry["size_bytes"], 3)

    def test_rejects_bad_branch_commit_and_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                build_manifest(root, "main", "7" * 40)
            with self.assertRaises(ValueError):
                build_manifest(root, "rule-set", "xyz")
            with self.assertRaises(ValueError):
                build_manifest(root, "rule-set", "7" * 40)


if __name__ == "__main__":
    unittest.main()

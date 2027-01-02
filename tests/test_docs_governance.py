"""文档治理一致性守卫（2027-01-02）：README 当前状态与实测真值一致。

只断言公开摘要口径（计数/状态/底线），不含任何 mapping 明细。
真值变更时须同步更新 README 当前状态段与本测试。
"""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class DocsGovernanceTest(unittest.TestCase):
    def test_readme_current_status(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("当前状态（2027-01-02，单一事实源）", readme)
        for token in ("2,005", "pending **30**" if "pending **30**" in readme else "pending 30",
                      "185,655", "public_export=false", "review"):
            self.assertIn(token, readme)
        self.assertNotIn("GEBSITE", readme)

    def test_license_mit_scope(self):
        lic = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", lic)
        self.assertIn("cn-wanmei", lic)
        self.assertIn("does not relicense", lic)

    def test_archive_index_and_no_geb_legacy(self):
        # 2027-01-02 清理守卫：归档索引存在、根日志链向归档、旧拼写报告与
        # workflow 生成路径引用不得复活。
        self.assertTrue((ROOT / "docs/archive/README.md").is_file())
        self.assertTrue((ROOT / "docs/archive/development-log").is_dir())
        log = (ROOT / "DEVELOPMENT_LOG.md").read_text(encoding="utf-8")
        self.assertIn("docs/archive/", log)
        self.assertFalse((ROOT / "reports/SING_GEBSITE_STABLE_UNSTABLE_DIFF.md").exists())
        wf = (ROOT / ".github/workflows/parse-sing-geosite-srs.yml").read_text(encoding="utf-8")
        self.assertNotIn("GEBSITE", wf)
        self.assertIn("reports/SING_GEOSITE_STABLE_UNSTABLE_DIFF.md", wf)


if __name__ == "__main__":
    unittest.main()

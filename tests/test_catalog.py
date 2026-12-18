import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from catalog import DataError, initialize, load_data, select_resume, validate


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data(EXAMPLES)
        self.versions = {item["id"]: item for item in self.data["versions"]}

    def test_init_preserves_existing_files_and_starts_blank(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(len(initialize(root)), 4)
            self.assertTrue((root / "sources").is_dir())
            profile = root / "profile.json"
            self.assertEqual(json.loads(profile.read_text(encoding="utf-8"))["name"], "")
            profile.write_text('{"name":"Keep me"}', encoding="utf-8")
            self.assertEqual(initialize(root), [])
            self.assertEqual(profile.read_text(encoding="utf-8"), '{"name":"Keep me"}')

    def test_duplicate_json_keys_report_filename(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            initialize(root)
            (root / "profile.json").write_text('{"name":"A","name":"B"}', encoding="utf-8")
            with self.assertRaisesRegex(DataError, "profile.json.*duplicate JSON key"):
                load_data(root)

    def test_roles_select_different_bullets_and_skills(self):
        analog = select_resume(self.data, self.versions["analog"])
        eda = select_resume(self.data, self.versions["eda"])
        tia = next(p for p in self.data["project_catalog"] if p["id"] == "tia")
        self.assertIn(tia["bullets"], [p["bullets"] for p in analog["projects"]])
        self.assertIn(tia["variants"]["automation"], [p["bullets"] for p in eda["projects"]])
        self.assertEqual(analog["skills"][0]["label"], "Circuit design")
        self.assertEqual(eda["skills"][0]["label"], "Automation")

    def test_private_notes_and_unselected_variants_stay_out(self):
        for project in self.data["project_catalog"]:
            project["evidence"] = ["Private evidence"]
            project["variants"]["unused"] = ["Private draft"]
        for job in self.data["jobs"]:
            job["gaps"] = ["Private assessment"]
        validate(self.data)
        for version in self.versions.values():
            self.assertNotIn("Private", json.dumps(select_resume(self.data, version)))

    def test_project_only_candidate_and_default_summary(self):
        self.data["profile"].update(education=[], experience=[], skills=[])
        for version in self.versions.values():
            version.update(skill_order=[], summary="")
        validate(self.data)
        resume = select_resume(self.data, self.versions["analog"])
        self.assertEqual(resume["summary"], self.data["profile"]["summary"])
        self.assertEqual(resume["skills"], [])
        self.assertTrue(resume["projects"])

    def test_unknown_project_and_variant(self):
        pick = self.versions["analog"]["projects"][0]
        for field in ("id", "variant"):
            with self.subTest(field=field):
                old = pick[field]
                pick[field] = "unknown"
                with self.assertRaisesRegex(DataError, f"{field} references unknown"):
                    validate(self.data)
                pick[field] = old

    def test_duplicate_project_id(self):
        projects = self.data["project_catalog"]
        projects.append(projects[0])
        with self.assertRaisesRegex(DataError, "project_catalog.json.*repeats"):
            validate(self.data)

    def test_unsafe_version_ids(self):
        for value in ("../output", "con", "A B", "x" * 64):
            with self.subTest(value=value):
                self.versions["analog"]["id"] = value
                with self.assertRaisesRegex(DataError, "safe ID"):
                    validate(self.data)

    def test_unknown_profile_field(self):
        self.data["profile"]["emial"] = "typo@example.org"
        with self.assertRaisesRegex(DataError, "unknown fields emial"):
            validate(self.data)

    def test_project_needs_evidence(self):
        self.data["project_catalog"][0]["evidence"] = []
        with self.assertRaisesRegex(DataError, "evidence.*nonempty"):
            validate(self.data)

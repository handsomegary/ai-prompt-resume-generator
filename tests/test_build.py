"""Exercise the public CLI and all formats without touching a real candidate's files."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from docx import Document

from catalog import DataError, load_data, validate
import resume


class BuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = load_data(Path(__file__).resolve().parents[1] / "examples")
        self.output = self.root / "outputs"

    def test_private_notes_never_in_resumes(self):
        self.data["jobs"][1]["authorization"] = "INTERNAL ELIGIBILITY"
        self.data["project_catalog"][0]["evidence"] = ["INTERNAL NOTE"]
        self.data["profile"]["name"] = "Example <script> & Co."
        validate(self.data)
        paths = resume.build(self.data, self.output)
        expected = {f"{role}.{ext}" for role in ("analog", "eda")
                    for ext in ("docx", "tex", "html", "txt")}
        self.assertEqual({p.name for p in paths}, expected | {"review.md", "catalog.md"})
        for path in paths:
            if path.suffix == ".md":
                continue
            if path.suffix == ".docx":
                doc = Document(path)
                self.assertFalse(doc.core_properties.author)
                self.assertFalse(doc.core_properties.last_modified_by)
                self.assertFalse(doc.tables)
                text = "\n".join(p.text for p in doc.paragraphs)
                self.assertIn("Example <script> & Co.", text)
            else:
                text = path.read_text(encoding="utf-8")
            if path.suffix == ".html":
                self.assertIn("&lt;script&gt; &amp; Co.", text)
                self.assertNotIn("<script>", text)
            self.assertNotIn("INTERNAL", text)
            self.assertEqual("Scripted an OCEAN sweep" in text, path.stem == "eda")
        self.assertIn("INTERNAL ELIGIBILITY", (self.output / "review.md").read_text(encoding="utf-8"))
        self.assertIn("INTERNAL NOTE", (self.output / "catalog.md").read_text(encoding="utf-8"))

    def test_format_selection(self):
        formats_by_choice = {"default": {"docx", "tex"}, "both": {"docx", "tex"},
                             "docx": {"docx"}, "latex": {"tex"}}
        for fmt, formats in formats_by_choice.items():
            args = [] if fmt == "default" else ["--format", fmt]
            for command in ("demo", "build"):
                with self.subTest(command=command, fmt=fmt):
                    root = self.root / fmt / command
                    with (
                        patch.object(resume, "ROOT", root),
                        patch.object(resume, "load_data", return_value=self.data),
                        redirect_stdout(StringIO()),
                    ):
                        resume.main([command, "--version", "analog", *args])
                    output = root / "outputs" / ("demo" if command == "demo" else "")
                    names = {f"analog.{ext}" for ext in formats | {"html", "txt"}}
                    self.assertEqual({p.name for p in output.iterdir()},
                                     names | {"review.md", "catalog.md"})

    def test_no_docx_and_format_are_mutually_exclusive(self):
        for command in ("demo", "build"):
            with self.subTest(command=command), patch.object(resume, "ROOT", self.root):
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exc:
                    resume.main([command, "--no-docx", "--format", "docx"])
                self.assertEqual(exc.exception.code, 2)
                self.assertFalse(self.output.exists())

    def test_unknown_version_writes_nothing(self):
        with self.assertRaisesRegex(DataError, "Unknown version"):
            resume.build(self.data, self.output, "missing")
        self.assertFalse(self.output.exists())

    def test_render_error_preserves_previous_files(self):
        self.output.mkdir()
        previous = self.output / "analog.txt"
        previous.write_text("prior version", encoding="utf-8")
        with patch("renderers.render_docx", side_effect=OSError("mock failure")):
            with self.assertRaises(OSError):
                resume.build(self.data, self.output)
        self.assertEqual(list(self.output.iterdir()), [previous])
        self.assertEqual(previous.read_text(encoding="utf-8"), "prior version")

    def test_new_candidate_in_another_field_without_projects(self):
        profile = dict(name="Example Candidate", contact=["candidate@example.org"], summary="",
                       education=[], skills=[], experience=[dict(
                           title="Library Assistant", date="", subtitle="Community library",
                           bullets=["Cataloged bilingual books and maintained the reading room."])])
        job = dict(id="library", company="Sample Library", title="Assistant", url="", checked="",
                   required=["Catalog books"], preferred=[], constraints=[], authorization="",
                   project_matches=[], gaps=[], recommendation="Lead with the cataloging work.")
        version = dict(id="assistant", job="library", headline="Library Assistant", summary="",
                       projects=[], skill_order=[])
        content = dict(profile=profile, project_catalog=[], jobs=[job], versions=[version])
        with patch.object(resume, "ROOT", self.root), redirect_stdout(StringIO()):
            resume.main(["init"])
            for key, value in content.items():
                file = self.root / "private" / f"{key}.json"
                file.write_text(json.dumps(value), encoding="utf-8")
            resume.main(["check"])
            resume.main(["build", "--version", "assistant", "--no-docx"])
        text = (self.output / "assistant.txt").read_text(encoding="utf-8")
        self.assertIn("Cataloged bilingual books", text)
        for word in ("Projects", "Skills", "Jordan", "Education", "ADC", "SPICE"):
            self.assertNotIn(word, text)
        self.assertEqual({p.name for p in self.output.iterdir()},
                         {"assistant.txt", "assistant.html", "assistant.tex", "catalog.md", "review.md"})

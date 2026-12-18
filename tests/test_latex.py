import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from catalog import DataError, load_data
from renderers import render_latex
from resume import build


class LatexTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data(Path(__file__).resolve().parents[1] / "examples")

    def test_fields_are_literal_and_optional_sections_are_omitted(self):
        tex = render_latex({
            "name": "Example & Co.",
            "contact": ["first_last@example.org"],
            "summary": r"C# 90% $5 ~ ^ {X} \input{ignored}",
            "projects": [{"title": "A_B", "bullets": ["[Check] R&D"]}],
        })
        self.assertIn(r"Example \& Co.", tex)
        self.assertIn(r"first\_last@example.org", tex)
        self.assertIn(r"C\# 90\% \$5 \textasciitilde{} \textasciicircum{} \{X\}", tex)
        self.assertNotIn(r"\input{ignored}", tex)
        self.assertIn(r"\textbackslash{}input\{ignored\}", tex)
        self.assertIn(r"\item {[Check] R\&D}", tex)
        self.assertNotIn(r"\ResumeSection{Education}", tex)
        self.assertNotIn(r"\usepackage{xeCJK}", tex)
        self.assertIn(r"\usepackage{xeCJK}", render_latex({"name": "中文範例"}))

    def test_pdf_is_opt_in_and_keeps_auxiliary_files_private(self):
        def compiler(args, cwd, **kwargs):
            self.assertIn("-no-shell-escape", args)
            self.assertTrue((cwd / "resume.tex").exists())
            (cwd / "resume.pdf").write_bytes(b"%PDF-test")
            (cwd / "resume.aux").write_text("scratch", encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, stdout=b"")

        with TemporaryDirectory() as temp, patch("resume.shutil.which", return_value="xelatex"), \
                patch("resume.subprocess.run", side_effect=compiler) as run:
            output = Path(temp)
            build(self.data, output, "eda", docx=False)
            run.assert_not_called()
            build(self.data, output, "eda", docx=False, pdf=True)
            run.assert_called_once()
            self.assertEqual({p.name for p in output.iterdir()},
                             {"eda.tex", "eda.pdf", "eda.txt", "eda.html", "catalog.md", "review.md"})

    def test_missing_engine_and_failed_compile_preserve_previous_files(self):
        with TemporaryDirectory() as temp:
            output = Path(temp)
            prior = output / "analog.tex"
            prior.write_text("old", encoding="utf-8")
            with patch("resume.shutil.which", return_value=None), self.assertRaisesRegex(DataError, "missing"):
                build(self.data, output, "analog", docx=False, pdf=True)
            failed = subprocess.CompletedProcess([], 1, stdout=b"! Example failure")
            with patch("resume.shutil.which", return_value="xelatex"), \
                    patch("resume.subprocess.run", return_value=failed), \
                    self.assertRaisesRegex(DataError, "Example failure"):
                build(self.data, output, "analog", docx=False, pdf=True)
            self.assertEqual([prior], list(output.iterdir()))
            self.assertEqual(prior.read_text(encoding="utf-8"), "old")

    def test_docx_only_rejects_pdf(self):
        with TemporaryDirectory() as temp, self.assertRaisesRegex(DataError, "--pdf"):
            build(self.data, Path(temp), latex=False, pdf=True)

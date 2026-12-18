"""Local resume builder. Run python resume.py --help for commands."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from catalog import DataError, initialize, load_data, select_resume

ROOT = Path(__file__).resolve().parent


def md(value):
    """Display single-line input as plain Markdown, including untrusted job text."""
    return re.sub(r"([\\\x60*_{}\[\]()<>#+!|~&])", r"\\\1", value)


def review(data):
    """Include all postings, even those that were screened out."""
    lines = ["# Job review", "", "Private working notes. Configured versions may still need a build.", ""]
    titles = {p["id"]: p["title"] for p in data["project_catalog"]}
    for job in data["jobs"]:
        lines += [f"## {md(job['company'])} — {md(job['title'])}", ""]
        if job["url"]:
            lines += [md(job["url"]), ""]
        lines += ["**Checked**  " + md(job["checked"] or "Unverified"), ""]
        for key, label in (("required", "Requirements"), ("preferred", "Preferences"),
                           ("constraints", "Constraints"), ("gaps", "Gaps")):
            lines += [f"### {label}", ""]
            lines += ["- " + md(item) for item in job[key]] or ["None recorded."]
            lines.append("")
        lines += ["### Work authorization", "", md(job["authorization"] or "Unverified"), "",
                  "### Matching projects", ""]
        lines += [f"- {md(titles[pid])} ({pid})" for pid in job["project_matches"]] or ["None recorded."]
        lines += ["", "### Recommendation", "", md(job["recommendation"]), "", "### Configured versions", ""]
        versions = [v for v in data["versions"] if v["job"] == job["id"]]
        for v in versions:
            choices = [pick["id"] + (f" ({pick['variant']})" if pick["variant"] else "")
                       for pick in v["projects"]]
            lines.append(f"- **{v['id']}** — " + (" → ".join(choices) or "No projects selected"))
        if not versions:
            lines.append("No version configured.")
        lines.append("")
    return "\n".join(lines)


def portfolio(data):
    lines = ["# Project catalog", "", "Private working notes. Check sources before sharing claims.", ""]
    for p in data["project_catalog"]:
        lines += [f"## {md(p['title'])} ({p['id']})", ""]
        details = [p["subtitle"], p["date"], ", ".join(p["tags"])]
        lines += [md(" · ".join(t for t in details if t)), ""]
        groups = [("Default wording", p["bullets"]), *p["variants"].items(), ("Evidence", p["evidence"])]
        for label, entries in groups:
            lines += [f"### {md(label)}", ""]
            lines += ["- " + md(entry) for entry in entries]
            lines.append("")
    return "\n".join(lines)


def compile_pdf(source: Path) -> None:
    """Compile a freshly rendered, self-contained source in an empty directory."""
    engine = shutil.which("xelatex")
    if not engine:
        raise DataError("XeLaTeX is missing. Install it or rerun without --pdf to generate the source.")
    with TemporaryDirectory(dir=source.parent) as temp:
        work = Path(temp)
        shutil.copyfile(source, work / "resume.tex")
        try:
            result = subprocess.run(
                [engine, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "resume.tex"],
                cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise DataError(f"XeLaTeX timed out for {source.name}. Check your TeX installation.") from None
        pdf = work / "resume.pdf"
        output = result.stdout.decode("utf-8", errors="replace")
        if result.returncode or not pdf.is_file():
            detail = next((s for s in output.splitlines() if s.startswith("!")), "Check your TeX packages.")
            raise DataError(f"XeLaTeX failed for {source.name}. {detail} Rerun without --pdf for source.")
        if "Missing character:" in output:
            raise DataError(f"Missing glyphs in {source.name}. Rerun without --pdf and choose a suitable font.")
        if "Overfull \\hbox" in output or "Overfull \\vbox" in output:
            print(f"Warning - check for overflow in {source.stem}.pdf", file=sys.stderr)
        pdf.replace(source.with_suffix(".pdf"))


def build(data, destination: Path, version_id=None, *, docx=True, latex=True, pdf=False):
    from renderers import render_docx, render_html, render_latex, render_text

    if pdf and not latex:
        raise DataError("--pdf requires the LaTeX output. Choose --format both or --format latex.")

    versions = [v for v in data["versions"] if version_id is None or v["id"] == version_id]
    if not versions:
        options = ", ".join(v["id"] for v in data["versions"])
        raise DataError(f"Unknown version {version_id!r}. Choose from {options}.")
    destination.mkdir(parents=True, exist_ok=True)
    # Finish rendering the whole selection before replacing any existing files.
    with TemporaryDirectory(dir=destination) as temp:
        staging = Path(temp)
        for version in versions:
            resume = select_resume(data, version)
            base = staging / version["id"]
            base.with_suffix(".txt").write_text(render_text(resume), encoding="utf-8")
            base.with_suffix(".html").write_text(render_html(resume), encoding="utf-8")
            if docx:
                render_docx(resume, base.with_suffix(".docx"))
            if latex:
                source = base.with_suffix(".tex")
                source.write_text(render_latex(resume), encoding="utf-8")
                if pdf:
                    compile_pdf(source)
        (staging / "review.md").write_text(review(data), encoding="utf-8")
        (staging / "catalog.md").write_text(portfolio(data), encoding="utf-8")
        paths = []
        for source in sorted(staging.iterdir()):
            target = destination / source.name
            source.replace(target)
            paths.append(target)
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Create blank private JSON files and sources/, skipping existing files")
    sub.add_parser("check", help="Validate personal data, IDs and variant choices")
    for name, help_text in (("demo", "Render the fictional examples into outputs/demo/"),
                            ("build", "Render personal versions into outputs/")):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("--version", metavar="ID", help="Render only this resume version")
        formats = command.add_mutually_exclusive_group()
        formats.add_argument("--format", choices=("both", "docx", "latex"), default="both",
                             help="Editable formats to write alongside HTML and TXT (default: both)")
        formats.add_argument("--no-docx", action="store_const", dest="format", const="latex",
                             help="Alias for --format latex. No third-party Python packages required")
        command.add_argument("--pdf", action="store_true", help="Also compile .tex with local XeLaTeX")
    args = parser.parse_args(argv)
    private = ROOT / "private"
    if args.command == "init":
        created = initialize(private)
        print("Created in private/ - " + ", ".join(created) if created else "No JSON files changed.")
        print("Use examples/ for structure. Fill private/ with your own data, then run python resume.py check.")
        return
    if getattr(args, "pdf", False) and args.format == "docx":
        parser.error("--pdf needs --format both or --format latex")
    demo = args.command == "demo"
    data = load_data(ROOT / "examples" if demo else private)
    if args.command == "check":
        print("Valid structure. Versions - " + ", ".join(v["id"] for v in data["versions"]))
        return
    output = ROOT / "outputs"
    if demo:
        output /= "demo"
    for path in build(data, output, args.version, docx=args.format != "latex",
                      latex=args.format != "docx", pdf=args.pdf):
        print(path.relative_to(ROOT).as_posix())
    print("Review the layout before sharing. Keep review.md and catalog.md private.")


if __name__ == "__main__":
    try:
        main()
    except ModuleNotFoundError as exc:
        if exc.name != "docx":
            raise
        sys.exit("Install python-docx with python -m pip install -r requirements.txt or use --no-docx.")
    except (DataError, OSError) as exc:
        sys.exit(f"Error - {exc}")

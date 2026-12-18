"""Render a normalized resume as DOCX, LaTeX, self-contained HTML, or plain text.

All outputs preserve input order and omit empty optional sections. The
DOCX and print stylesheet target a compact, single-column US Letter resume;
they never truncate content or force long resumes onto one page.  No network,
local profile, environment variable, or system-user information is consulted.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from html import escape
from os import PathLike
import re
from typing import Any, BinaryIO, TypedDict

__all__ = ["render_docx", "render_latex", "render_html", "render_text"]


class _Entry(TypedDict):
    title: str
    subtitle: str
    date: str
    bullets: list[str]


class _Skill(TypedDict):
    label: str
    items: list[str]


class _Resume(TypedDict):
    name: str
    contact: list[str]
    headline: str
    summary: str
    skills: list[_Skill]
    education: list[_Entry]
    experience: list[_Entry]
    projects: list[_Entry]


_SECTIONS = (
    ("education", "Education"),
    ("skills", "Skills"),
    ("experience", "Experience"),
    ("projects", "Projects"),
)
_INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _string(value: Any, field: str, *, required: bool = False) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    if _INVALID_XML.search(value):
        raise ValueError(f"{field} contains an unsupported control character")
    # Fields are plain text, not markup or paragraphs.  Preserve punctuation,
    # spelling, units, and Unicode; normalize only display whitespace.
    value = " ".join(value.split())
    if required and not value:
        raise ValueError(f"{field} must not be empty")
    return value


def _list(value: Any, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError(f"{field} must be a list")
    return value


def _strings(value: Any, field: str) -> list[str]:
    values = _list(value, field)
    return [text for i, item in enumerate(values)
            if (text := _string(item, f"{field}[{i}]"))]


def _prepare(resume: Mapping[str, Any]) -> _Resume:
    """Copy and validate input so all formats share the same visible content."""
    if not isinstance(resume, Mapping):
        raise TypeError("resume must be a mapping")
    result: _Resume = {
        "name": _string(resume.get("name", ""), "name", required=True),
        "contact": _strings(resume.get("contact", []), "contact"),
        "headline": _string(resume.get("headline", ""), "headline"),
        "summary": _string(resume.get("summary", ""), "summary"),
        "skills": [], "education": [], "experience": [], "projects": [],
    }
    for i, item in enumerate(_list(resume.get("skills", []), "skills")):
        field = f"skills[{i}]"
        if not isinstance(item, Mapping):
            raise TypeError(f"{field} must be a mapping")
        label = _string(item.get("label", ""), f"{field}.label")
        items = _strings(item.get("items", []), f"{field}.items")
        if items:
            result["skills"].append({"label": label, "items": items})
    for key in ("education", "experience", "projects"):
        for i, item in enumerate(_list(resume.get(key, []), key)):
            field = f"{key}[{i}]"
            if not isinstance(item, Mapping):
                raise TypeError(f"{field} must be a mapping")
            result[key].append({
                "title": _string(item.get("title", ""), f"{field}.title", required=True),
                "subtitle": _string(item.get("subtitle", ""), f"{field}.subtitle"),
                "date": _string(item.get("date", ""), f"{field}.date"),
                "bullets": _strings(item.get("bullets", []), f"{field}.bullets"),
            })
    return result


def _skill_text(skill: _Skill) -> str:
    prefix = f"{skill['label']}: " if skill["label"] else ""
    return prefix + ", ".join(skill["items"])


def render_text(resume: Mapping[str, Any]) -> str:
    """Return UTF-8-ready plain text with explicit headings and bullet markers."""
    data = _prepare(resume)
    lines = [data["name"]]
    if data["contact"]:
        lines.append(" | ".join(data["contact"]))
    if data["headline"]:
        lines.append(data["headline"])
    if data["summary"]:
        lines.extend(["", data["summary"]])
    for key, heading in _SECTIONS:
        if not data[key]:
            continue
        lines.extend(["", heading])
        if key == "skills":
            lines.extend(_skill_text(skill) for skill in data["skills"])
            continue
        for i, entry in enumerate(data[key]):
            if i:
                lines.append("")
            lines.append(entry["title"] + (" | " + entry["date"] if entry["date"] else ""))
            if entry["subtitle"]:
                lines.append(entry["subtitle"])
            lines.extend("- " + bullet for bullet in entry["bullets"])
    return "\n".join(lines) + "\n"


_LATEX_ESCAPES = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#",
    "$": r"\$", "%": r"\%", "&": r"\&", "_": r"\_",
    "^": r"\textasciicircum{}", "~": r"\textasciitilde{}",
    "≤": r"\ensuremath{\leq}", "≥": r"\ensuremath{\geq}", "≈": r"\ensuremath{\approx}",
    "→": r"\ensuremath{\rightarrow}", "−": r"\ensuremath{-}",
    "Ω": r"\ensuremath{\Omega}", "μ": r"\ensuremath{\mu}",
})


def _tex(text: str) -> str:
    """Treat source fields as literal text, including TeX commands and special characters."""
    # Translate once so that the backslashes produced by escaping stay intact.
    def word(token: str) -> str:
        if len(token) <= 32:
            return token.translate(_LATEX_ESCAPES)
        # Permit long links and identifiers to wrap without inserting visible characters.
        return "".join(char.translate(_LATEX_ESCAPES) + (r"\allowbreak{}" if char in "/._-@?=&" else "")
                       for char in token)
    return " ".join(word(token) for token in text.split(" "))


_TEX_HEADER = r"""% !TeX program = xelatex
% Edit this file directly or regenerate it from your private JSON files.
\documentclass[10pt,letterpaper]{article}
\usepackage[letterpaper,top=0.55in,bottom=0.55in,left=0.62in,right=0.62in]{geometry}
\usepackage{fontspec}
\usepackage{xcolor}
\usepackage{enumitem}
\usepackage{needspace}
\setmainfont{TeX Gyre Heros}[Ligatures=NoCommon,RawFeature={-tlig}]
\definecolor{ink}{HTML}{153B5B}
\definecolor{muted}{HTML}{33485A}
\definecolor{ruleblue}{HTML}{AAC1D0}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\setlist[itemize]{leftmargin=12pt,label=\textbullet,itemsep=2.5pt,parsep=0pt,topsep=2pt,partopsep=0pt}
\newcommand{\ResumeSection}[1]{%
  \par\Needspace{56pt}\addvspace{10pt}%
  {\color{ink}\fontsize{11}{13}\selectfont\bfseries\MakeUppercase{#1}\par}%
  \nobreak\vspace{2pt}{\color{ruleblue}\hrule height 0.5pt}\nobreak\vspace{5pt}}
\newcommand{\ResumeEntry}[2]{%
  \par\Needspace{39pt}%
  {\fontsize{11}{13}\selectfont\bfseries #1}\hfill
  {\fontsize{10}{12}\selectfont #2}\par\nobreak}
\newcommand{\ResumeDetail}[1]{%
  {\color{muted}\fontsize{10}{12}\selectfont #1\par}\nobreak}
"""


_TEX_CJK = r"""\usepackage{xeCJK}
% Select an installed CJK font if the document needs additional glyphs.
\IfFontExistsTF{Noto Sans CJK TC}{\setCJKmainfont{Noto Sans CJK TC}}{%
  \IfFontExistsTF{Microsoft JhengHei}{\setCJKmainfont{Microsoft JhengHei}}{%
    \IfFontExistsTF{PingFang TC}{\setCJKmainfont{PingFang TC}}{%
      \setCJKmainfont{FandolHei-Regular.otf}[BoldFont=FandolHei-Bold.otf]}}}
"""


def render_latex(resume: Mapping[str, Any]) -> str:
    """Create one UTF-8 XeLaTeX document with no project-specific file dependencies."""
    data = _prepare(resume)
    lines = [
        r"\begin{document}",
        r"\raggedright\fontsize{10.5}{13.5}\selectfont",
        r"{\color{ink}\fontsize{22}{25}\selectfont\bfseries " + _tex(data["name"]) + r"\par}",
        r"\vspace{4pt}{\color{ink}\hrule height 0.9pt}\vspace{5pt}",
    ]
    if data["contact"]:
        contact = r" \textbar{} ".join(_tex(t) for t in data["contact"])
        lines.append(r"{\fontsize{10}{12}\selectfont " + contact + r"\par}")
    if data["headline"]:
        lines.append(r"\vspace{5pt}{\fontsize{11}{13}\selectfont\bfseries "
                     + _tex(data["headline"]) + r"\par}")
    if data["summary"]:
        lines.append(r"\vspace{4pt}{" + _tex(data["summary"]) + r"}\par")
    for key, title in _SECTIONS:
        if not data[key]:
            continue
        lines.extend(["", r"\ResumeSection{" + title + "}"])
        if key == "skills":
            for skill in data["skills"]:
                label = r"\textbf{" + _tex(skill["label"]) + ":} " if skill["label"] else ""
                lines.append(label + "{" + _tex(", ".join(skill["items"])) + r"}\par\vspace{2pt}")
            continue
        for index, item in enumerate(data[key]):
            if index:
                lines.append(r"\addvspace{7pt}")
            lines.append(r"\ResumeEntry{" + _tex(item["title"]) + "}{" + _tex(item["date"]) + "}")
            if item["subtitle"]:
                lines.append(r"\ResumeDetail{" + _tex(item["subtitle"]) + "}")
            if item["bullets"]:
                lines.append(r"\begin{itemize}")
                lines.extend(r"  \item {" + _tex(bullet) + "}" for bullet in item["bullets"])
                lines.append(r"\end{itemize}")
    lines.append(r"\end{document}")
    body = "\n".join(lines) + "\n"
    cjk = _TEX_CJK if re.search(r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff01-\uff60]", body) else ""
    return _TEX_HEADER + cjk + "\n" + body


_CSS = """
@page { size: Letter; margin: 0.53in 0.62in; }
* { box-sizing: border-box; }
html { background: #eef0f3; color: #111; }
body { margin: 0; font: 10.5pt/1.25 Arial, Helvetica, sans-serif; }
.resume { max-width: 8.5in; margin: 24px auto; padding: 0.53in 0.62in;
  background: #fff; box-shadow: 0 2px 18px #00000012; }
h1 { margin: 0 0 5pt; color: #153b5b; font-size: 22pt; line-height: 1.08;
  border-bottom: 1pt solid #467898; padding-bottom: 4pt; }
.contact { margin: 0 0 5pt; font-size: 10pt; line-height: 1.2;
  overflow-wrap: anywhere; }
.headline { margin: 5pt 0; font-size: 11pt; font-weight: 700; }
.summary { margin: 5pt 0 0; }
section { margin-top: 11pt; }
h2 { margin: 0 0 6pt; color: #153b5b; font-size: 11pt; line-height: 1.15;
  border-bottom: 0.5pt solid #aac1d0; padding-bottom: 2pt;
  letter-spacing: 0.45pt; text-transform: uppercase;
  break-after: avoid-page; page-break-after: avoid; }
.entry + .entry { margin-top: 8pt; }
.entry-row { display: flex; align-items: baseline; justify-content: space-between;
  gap: 12pt; break-after: avoid-page; page-break-after: avoid; }
h3 { margin: 0; color: #000; font-size: 11pt; line-height: 1.12;
  font-weight: 700; overflow-wrap: anywhere; }
.date { flex-shrink: 0; max-width: 42%; font-size: 10pt;
  text-align: right; overflow-wrap: anywhere; }
.entry-meta { margin: 2pt 0; font-size: 10pt; line-height: 1.12; color: #33485a;
  break-after: avoid-page; page-break-after: avoid; }
p { margin: 0 0 1.5pt; overflow-wrap: anywhere; orphans: 2; widows: 2; }
ul { margin: 2pt 0 0; padding-left: 0.15in; list-style-type: disc; }
li { margin: 0 0 3pt; padding-left: 0.015in; overflow-wrap: anywhere;
  break-inside: avoid-page; page-break-inside: avoid; orphans: 2; widows: 2; }
.skill { margin: 0 0 2pt; break-inside: avoid-page; page-break-inside: avoid; }
@media screen and (max-width: 720px) {
  .resume { margin: 0; padding: 22px 20px; box-shadow: none; }
  .entry-row { gap: 8pt; }
}
@media print {
  html, body { background: #fff; }
  .resume { max-width: none; margin: 0; padding: 0; box-shadow: none; }
}
"""


def render_html(resume: Mapping[str, Any]) -> str:
    """Return standalone, escaped HTML suitable for browser Print to PDF.

    There is no JavaScript, external stylesheet, remote font, image, or inferred
    hyperlink.  Resume strings are always text, including contact information.
    """
    data = _prepare(resume)
    e = escape
    parts = [
        "<!doctype html>", '<html lang="en">', "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" '
        'content="default-src \'none\'; style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">',
        f"<title>{e(data['name'])} | Resume</title>",
        f"<style>{_CSS}</style>", "</head>", "<body>",
        '<main class="resume">', "<header>", f"<h1>{e(data['name'])}</h1>",
    ]
    if data["contact"]:
        parts.append(f'<p class="contact">{e(" | ".join(data["contact"]))}</p>')
    if data["headline"]:
        parts.append(f'<p class="headline">{e(data["headline"])}</p>')
    if data["summary"]:
        parts.append(f'<p class="summary">{e(data["summary"])}</p>')
    parts.append("</header>")
    for key, heading in _SECTIONS:
        if not data[key]:
            continue
        parts.extend([f'<section aria-labelledby="{key}-heading">',
                      f'<h2 id="{key}-heading">{heading}</h2>'])
        if key == "skills":
            for skill in data["skills"]:
                label = f"<strong>{e(skill['label'])}:</strong> " if skill["label"] else ""
                parts.append(f'<p class="skill">{label}{e(", ".join(skill["items"]))}</p>')
        else:
            for entry in data[key]:
                parts.extend(['<article class="entry">', '<div class="entry-row">',
                              f"<h3>{e(entry['title'])}</h3>"])
                if entry["date"]:
                    parts.append(f'<span class="date">{e(entry["date"])}</span>')
                parts.append("</div>")
                if entry["subtitle"]:
                    parts.append(f'<p class="entry-meta">{e(entry["subtitle"])}</p>')
                if entry["bullets"]:
                    parts.append("<ul>")
                    parts.extend(f"<li>{e(bullet)}</li>" for bullet in entry["bullets"])
                    parts.append("</ul>")
                parts.append("</article>")
        parts.append("</section>")
    parts.extend(["</main>", "</body>", "</html>"])
    return "\n".join(parts) + "\n"


def _estimated_width(text: str, size: float, *, bold: bool = False) -> float:
    """Conservative point-width estimate used only to move long dates below titles."""
    narrow, wide = "ijlI.,:;'|! ", "MW@%&"
    units = sum(0.3 if c in narrow else 0.95 if c in wide
                else 0.68 if c.isupper() else 0.56 if c.isascii() else 1.0
                for c in text)
    return units * size * (1.12 if bold else 1.06)


def render_docx(resume: Mapping[str, Any], path: str | PathLike[str] | BinaryIO) -> None:
    """Write a clean one-column DOCX to a path or writable binary stream.

    The caller owns the destination directory.  All resume text lives in the
    main document body: no columns, tables, text boxes, headers, or footers.
    The function does not create directories or infer any personal metadata.
    """
    data = _prepare(resume)
    # Import lazily: the HTML/text renderers require only the standard library.
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.top_margin = section.bottom_margin = Inches(0.53)
    section.left_margin = section.right_margin = Inches(0.62)
    content_width = section.page_width - section.left_margin - section.right_margin

    core = doc.core_properties
    for attr in ("author", "last_modified_by", "subject", "keywords", "comments",
                 "category", "content_status", "identifier", "version"):
        setattr(core, attr, "")
    core.title, core.language, core.revision = "Resume", "en-US", 1
    core.created = core.modified = datetime(2000, 1, 1, tzinfo=timezone.utc)

    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Arial", Pt(10)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    fmt = normal.paragraph_format
    fmt.space_before, fmt.space_after = Pt(0), Pt(1.5)
    fmt.line_spacing, fmt.widow_control = 1.06, True
    # Declare the fallback script fonts and language instead of theme defaults.
    rpr = normal.element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for script in ("ascii", "hAnsi", "eastAsia", "cs"):
        fonts.set(qn(f"w:{script}"), "Arial")
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "en-US")
    rpr.append(lang)

    def style(name: str, size: float, *, bold: bool = False,
              before: float = 0, after: float = 0, keep: bool = False):
        item = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        item.base_style = normal
        item.font.name, item.font.size = "Arial", Pt(size)
        item.font.bold, item.font.color.rgb = bold, RGBColor(0, 0, 0)
        pf = item.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.line_spacing, pf.keep_with_next = 1.12, keep
        pf.keep_together, pf.widow_control = True, True
        return item

    def accent(item, color, width, space):
        item.font.color.rgb = RGBColor.from_string("153B5B")
        props = item.element.get_or_add_pPr()
        old = props.find(qn("w:pBdr"))
        if old is not None:
            props.remove(old)
        border = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        for key, value in (("val", "single"), ("sz", width), ("space", space), ("color", color)):
            bottom.set(qn("w:" + key), value)
        border.append(bottom)
        props.insert_element_before(border, "w:spacing", "w:ind", "w:jc", "w:outlineLvl")

    title_style = style("Title", 22, bold=True, after=5, keep=True)
    accent(title_style, "467898", "8", "4")
    style("Resume Contact", 10, after=5, keep=True)
    style("Resume Headline", 11, bold=True, before=3, after=4, keep=True)
    style("Resume Summary", 10.5, before=4, after=2)
    heading = style("Heading 1", 11, bold=True, before=11, after=6, keep=True)
    heading.font.all_caps = True
    accent(heading, "AAC1D0", "4", "2")
    style("Resume Entry", 11, bold=True, before=8)
    style("Resume Meta", 10, after=2).font.color.rgb = RGBColor.from_string("33485A")
    style("Resume Skill", 10.5, after=3)
    bullet_style = style("Resume Bullet", 10.5, after=3)
    bullet_style.paragraph_format.left_indent = Inches(0.15)
    bullet_style.paragraph_format.first_line_indent = Inches(-0.15)

    # A real Word numbering definition keeps bullets semantic and editable.
    numbering = doc.part.numbering_part.element
    abstract_id = 1 + max((int(n.get(qn("w:abstractNumId")))
                           for n in numbering.findall(qn("w:abstractNum"))), default=-1)
    num_id = 1 + max((int(n.get(qn("w:numId")))
                      for n in numbering.findall(qn("w:num"))), default=0)
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    multi = OxmlElement("w:multiLevelType")
    multi.set(qn("w:val"), "singleLevel")
    abstract.append(multi)
    level = OxmlElement("w:lvl")
    level.set(qn("w:ilvl"), "0")
    for tag, value in (("start", "1"), ("numFmt", "bullet"), ("lvlText", "•"), ("lvlJc", "left")):
        node = OxmlElement(f"w:{tag}")
        node.set(qn("w:val"), value)
        level.append(node)
    abstract.append(level)
    # abstractNum elements precede num elements in the numbering schema.
    first_num = numbering.find(qn("w:num"))
    if first_num is None:
        numbering.append(abstract)
    else:
        first_num.addprevious(abstract)
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId")
    abstract_ref.set(qn("w:val"), str(abstract_id))
    num.append(abstract_ref)
    numbering.append(num)

    def add_bullet(text: str) -> None:
        paragraph = doc.add_paragraph(text, "Resume Bullet")
        properties = paragraph._p.get_or_add_pPr()
        number_properties = OxmlElement("w:numPr")
        for tag, value in (("ilvl", "0"), ("numId", str(num_id))):
            node = OxmlElement(f"w:{tag}")
            node.set(qn("w:val"), value)
            number_properties.append(node)
        properties.append(number_properties)

    def add_entry(entry: _Entry, *, first: bool) -> None:
        paragraph = doc.add_paragraph(style="Resume Entry")
        if first:
            paragraph.paragraph_format.space_before = Pt(0)
        paragraph.add_run(entry["title"])
        inline_date = bool(entry["date"]) and (
            _estimated_width(entry["title"], 11, bold=True)
            + _estimated_width(entry["date"], 10) < content_width / 12700 - 18
        )
        if inline_date:
            paragraph.paragraph_format.tab_stops.add_tab_stop(content_width, WD_TAB_ALIGNMENT.RIGHT)
            date_run = paragraph.add_run("\t" + entry["date"])
            date_run.bold, date_run.font.size = False, Pt(10)
        metadata = entry["subtitle"]
        if entry["date"] and not inline_date:
            metadata += (" | " if metadata else "") + entry["date"]
        paragraph.paragraph_format.keep_with_next = bool(metadata or entry["bullets"])
        if metadata:
            meta = doc.add_paragraph(metadata, "Resume Meta")
            meta.paragraph_format.keep_with_next = bool(entry["bullets"])
        for bullet in entry["bullets"]:
            add_bullet(bullet)

    doc.add_paragraph(data["name"], "Title")
    if data["contact"]:
        doc.add_paragraph(" | ".join(data["contact"]), "Resume Contact")
    if data["headline"]:
        doc.add_paragraph(data["headline"], "Resume Headline")
    if data["summary"]:
        doc.add_paragraph(data["summary"], "Resume Summary")
    for key, title in _SECTIONS:
        if not data[key]:
            continue
        doc.add_paragraph(title, "Heading 1")
        if key == "skills":
            for skill in data["skills"]:
                paragraph = doc.add_paragraph(style="Resume Skill")
                if skill["label"]:
                    paragraph.add_run(skill["label"] + ": ").bold = True
                paragraph.add_run(", ".join(skill["items"]))
        else:
            for i, entry in enumerate(data[key]):
                add_entry(entry, first=i == 0)
    doc.save(path)

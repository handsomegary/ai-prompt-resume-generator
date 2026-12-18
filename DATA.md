# Four files, one resume per version

Read [the examples](examples/) for exact JSON shapes. Run `python resume.py init` once and fill the files under `private/`. You can run `init` again to create missing files. Existing files stay intact.

Write each version once in plain text. Word, LaTeX, HTML and TXT share the same selections, wording and order. Enter characters such as `&`, `%` and `_` directly. The renderer handles LaTeX escaping. Keep formatting commands out of the JSON.

All keys shown in the examples are required, including keys with empty values. Use UTF-8, plain strings on one line, no duplicate keys and no leading or trailing spaces. Use `[]` for an empty list, `{}` for no variants and `""` for optional text. Each list item containing text needs a nonempty string.

IDs are unique within each collection. Use 1–63 lowercase ASCII letters, digits or hyphens, starting with a letter or digit. Avoid Windows device names such as `con` and `nul`. Project variants have their own IDs within a project. Keep IDs stable when adding roles.

## 1. [profile.json](examples/profile.json)

One object. `name` and at least one `contact` string are necessary. Use contact information you intend to share. The default `summary` can be empty.

- `skills` contains groups with a unique `label` and a nonempty `items` list.
- `education` and `experience` contain objects with `title`, `subtitle`, `date` and `bullets`. Only `title` needs text. Use display dates as written on the resume.
- Any of these three lists can be empty. An empty section disappears. Education and experience are shared by all versions.

## 2. [project_catalog.json](examples/project_catalog.json)

A list of projects. Use the same four fields as an experience entry, with at least one default bullet. Add an `id`, `tags`, `evidence` and `variants`.

- `evidence` needs at least one note. Record a source you can find again, the work you personally did, and any scope limits. A source note is a reminder to check the claim. The builder cannot verify it.
- `variants` maps each angle to a **complete replacement** list of bullets for that project. Each list must contain at least one bullet.
- Tags, evidence and unused versions of bullets stay out of the resume. The private `catalog.md` includes them.

For example, a library project could support both customer service and operations applications. One version can emphasize interviewing users, another the inventory method. Use a shared project ID with distinct bullet variants if both activities are documented.

## 3. [jobs.json](examples/jobs.json)

A list with at least one job. Give each posting an `id`, `company` and `title`. If verified, record a public HTTP(S) posting `url` without credentials and `checked` as `YYYY-MM-DD`. Leave unknown dates and URLs empty. Avoid tracking parameters and signed links.

Read the full posting. Keep `required`, `preferred`, `constraints` and `gaps` as separate lists. Record applicable work restrictions in `authorization`, leaving it empty when unknown. Use `project_matches` for a shortlist of existing project IDs. In `recommendation`, explain which evidence supports each key requirement and what remains to verify.

The private review covers every job, including jobs with no resume version. No job assessment is copied automatically into a resume.

## 4. [versions.json](examples/versions.json)

A list with at least one version. Each `id` becomes a filename stem. The `job` must match a job ID. Multiple versions can reference the same job.

```json
{
  "id": "tools-short",
  "job": "example-eda",
  "headline": "Circuit Simulation Automation Intern",
  "summary": "",
  "projects": [
    {"id": "regression", "variant": ""},
    {"id": "tia", "variant": "automation"}
  ],
  "skill_order": ["Automation", "Simulation"]
}
```

Add that object **inside** the versions array when experimenting with the demo data. An empty `headline` hides the line. An empty `summary` uses the profile default. Set both summaries to empty to hide the summary.

- `projects` controls the exact project selection and order. An empty `variant` picks the default bullets. List each project at most once, using its ID. The job shortlist is advisory.
- `skill_order` selects and orders skill groups by exact label. An empty list uses every group in profile order.
- A version needs at least one education, experience or selected project entry.

## Check and build

```sh
python resume.py check
python resume.py build
```

Validation checks all four files, even for a single version. Array positions in errors start at zero. For example, `versions.json[0].projects[1].variant` points to the second project in the first version. Fix the data and rerun the check. Close any output files open in an editor before rebuilding.

Use `--version ID` to update just one resume. Both private Markdown reports always reflect the full current data. The builder replaces files it generates and leaves all other files alone. For example, a LaTeX-only rebuild leaves existing Word files untouched. Check timestamps before sending.

## Output formats

Both `build` and `demo` default to `--format both`. Install `python-docx` with `python -m pip install -r requirements.txt` for any build that includes Word.

| Command | Editable output per selected version |
| --- | --- |
| `python resume.py build` | DOCX and standalone UTF-8 TEX |
| `python resume.py build --format docx` | DOCX |
| `python resume.py build --format latex` | TEX, using only the Python standard library |

Every format includes HTML, TXT and two private reports. The legacy `--no-docx` option means `--format latex` and cannot be combined with `--format`.

Writing a `.tex` file does not invoke TeX. To compile locally, install XeLaTeX, make sure `xelatex` is on PATH and add `--pdf` to a `both` or `latex` build. For example, `python resume.py demo --version eda --format latex --pdf` creates `outputs/demo/eda.pdf` alongside the LaTeX source. Without a TeX installation, print the HTML to PDF. Check the final file for missing characters and page breaks. Protect the source and PDF like any personal resume.

The template uses TeX Gyre Heros, `fontspec`, `geometry`, `xcolor`, `enumitem` and `needspace`. Chinese text also needs `xeCJK` and a suitable font. The template tries Noto Sans CJK TC, Microsoft JhengHei, PingFang TC and Fandol Hei. If compilation fails, rerun without `--pdf` to generate the editable files and inspect the source locally. Failed compilation leaves the previous outputs in place.

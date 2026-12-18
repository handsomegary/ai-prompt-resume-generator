"""Validate the four JSON files and select only the fields that belong on a resume."""

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


class DataError(ValueError):
    """A problem the user or their assistant can fix in the JSON files."""


STARTERS = {
    "profile": {"name": "", "contact": [], "summary": "", "skills": [],
                "education": [], "experience": []},
    "project_catalog": [],
    "jobs": [],
    "versions": [],
}


def initialize(folder: Path) -> list[str]:
    (folder / "sources").mkdir(parents=True, exist_ok=True)
    created = []
    for key, data in STARTERS.items():
        path = folder / f"{key}.json"
        try:
            with path.open("x", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.write("\n")
        except FileExistsError:
            continue
        created.append(path.name)
    return created


def _unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise DataError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load_data(folder: Path) -> dict:
    data = {}
    for key in STARTERS:
        path = folder / f"{key}.json"
        try:
            data[key] = json.loads(path.read_text(encoding="utf-8-sig"),
                                   object_pairs_hook=_unique_keys)
        except FileNotFoundError:
            raise DataError(f"Missing {path.name}. Run 'python resume.py init' first.") from None
        except ValueError as exc:
            raise DataError(f"{path.name} - {exc}") from None
    validate(data)
    return data


def _object(value, location, keys):
    if not isinstance(value, dict):
        raise DataError(f"{location} must be an object")
    missing = set(keys) - value.keys()
    extra = value.keys() - set(keys)
    if missing:
        raise DataError(f"{location} is missing {', '.join(sorted(missing))}")
    if extra:
        raise DataError(f"{location} has unknown fields {', '.join(sorted(extra))}")


def _text(value, location, *, blank=False):
    if not isinstance(value, str) or (not blank and not value.strip()):
        raise DataError(f"{location} expects text" + ("" if blank else " with a value"))
    if value != value.strip() or re.search(r"[\x00-\x1f\ud800-\udfff\ufffe\uffff]", value):
        raise DataError(f"{location} needs one line without extra whitespace or control characters")


def _rows(value, location, *, required=False):
    if not isinstance(value, list) or (required and not value):
        raise DataError(f"{location} needs " + ("a nonempty" if required else "a") + " list")
    return [(item, f"{location}[{i}]") for i, item in enumerate(value)]


def _strings(value, location, *, required=False):
    for item, pos in _rows(value, location, required=required):
        _text(item, pos)


def _identifier(value, location):
    _text(value, location)
    if (not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value)
            or re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", value)):
        raise DataError(f"{location} needs a safe ID of 1-63 lowercase letters, digits or hyphens")


def _register(value, seen, location):
    if value in seen:
        raise DataError(f"{location} repeats {value!r}")
    seen.add(value)


def _reference(value, allowed, location):
    _text(value, location)
    if value not in allowed:
        raise DataError(f"{location} references unknown value {value!r}")


ENTRY = ("title", "subtitle", "date", "bullets")


def _entry(value, location, *, project=False):
    extra = ("id", "tags", "evidence", "variants") if project else ()
    _object(value, location, ENTRY + extra)
    _text(value["title"], f"{location}.title")
    for key in ("subtitle", "date"):
        _text(value[key], f"{location}.{key}", blank=True)
    _strings(value["bullets"], f"{location}.bullets", required=project)


def validate(data: dict) -> None:
    profile = data["profile"]
    _object(profile, "profile.json", STARTERS["profile"])
    _text(profile["name"], "profile.json.name")
    _strings(profile["contact"], "profile.json.contact", required=True)
    _text(profile["summary"], "profile.json.summary", blank=True)
    labels = set()
    for skill, pos in _rows(profile["skills"], "profile.json.skills"):
        _object(skill, pos, ("label", "items"))
        _text(skill["label"], f"{pos}.label")
        _register(skill["label"], labels, pos)
        _strings(skill["items"], f"{pos}.items", required=True)
    for section in ("education", "experience"):
        for item, pos in _rows(profile[section], f"profile.json.{section}"):
            _entry(item, pos)

    projects = {}
    ids = set()
    for item, pos in _rows(data["project_catalog"], "project_catalog.json"):
        _entry(item, pos, project=True)
        _identifier(item["id"], f"{pos}.id")
        _register(item["id"], ids, pos)
        _strings(item["tags"], f"{pos}.tags")
        _strings(item["evidence"], f"{pos}.evidence", required=True)
        if not isinstance(item["variants"], dict):
            raise DataError(f"{pos}.variants must be an object")
        for variant, bullets in item["variants"].items():
            _identifier(variant, f"{pos}.variants")
            _strings(bullets, f"{pos}.variants.{variant}", required=True)
        projects[item["id"]] = item

    jobs = set()
    for job, pos in _rows(data["jobs"], "jobs.json", required=True):
        _object(job, pos, ("id", "company", "title", "url", "checked", "required",
                           "preferred", "constraints", "authorization", "project_matches",
                           "gaps", "recommendation"))
        _identifier(job["id"], f"{pos}.id")
        _register(job["id"], jobs, pos)
        for key in ("company", "title", "url", "checked", "authorization", "recommendation"):
            _text(job[key], f"{pos}.{key}", blank=key in ("url", "checked", "authorization"))
        for key in ("required", "preferred", "constraints", "gaps"):
            _strings(job[key], f"{pos}.{key}")
        if job["checked"]:
            try:
                if date.fromisoformat(job["checked"]).isoformat() != job["checked"]:
                    raise ValueError
            except ValueError:
                raise DataError(f"{pos}.checked expects YYYY-MM-DD or an empty string") from None
        if job["url"]:
            try:
                url = urlsplit(job["url"])
                if url.scheme not in ("https", "http") or not url.hostname or url.username is not None:
                    raise ValueError
            except ValueError:
                raise DataError(f"{pos}.url expects an HTTP(S) posting URL without credentials") from None
        matched = set()
        for project_id, loc in _rows(job["project_matches"], f"{pos}.project_matches"):
            _reference(project_id, projects, loc)
            _register(project_id, matched, loc)

    versions = set()
    for version, pos in _rows(data["versions"], "versions.json", required=True):
        _object(version, pos, ("id", "job", "headline", "summary", "projects", "skill_order"))
        _identifier(version["id"], f"{pos}.id")
        _register(version["id"], versions, pos)
        _reference(version["job"], jobs, f"{pos}.job")
        for key in ("headline", "summary"):
            _text(version[key], f"{pos}.{key}", blank=True)
        chosen = set()
        for pick, loc in _rows(version["projects"], f"{pos}.projects"):
            _object(pick, loc, ("id", "variant"))
            _reference(pick["id"], projects, f"{loc}.id")
            _register(pick["id"], chosen, loc)
            _text(pick["variant"], f"{loc}.variant", blank=True)
            if pick["variant"]:
                _reference(pick["variant"], projects[pick["id"]]["variants"], f"{loc}.variant")
        ordered = set()
        for label, loc in _rows(version["skill_order"], f"{pos}.skill_order"):
            _reference(label, labels, loc)
            _register(label, ordered, loc)
        if not (chosen or profile["education"] or profile["experience"]):
            raise DataError(f"{pos} needs at least one project, education or experience entry")


def select_resume(data: dict, version: dict) -> dict:
    """Keep job assessments, unused variants and evidence out of every output resume."""
    profile = data["profile"]
    skills = {group["label"]: group for group in profile["skills"]}
    projects = {project["id"]: project for project in data["project_catalog"]}
    selected = []
    for pick in version["projects"]:
        project = projects[pick["id"]]
        entry = {key: project[key] for key in ENTRY}
        if pick["variant"]:
            entry["bullets"] = project["variants"][pick["variant"]]
        selected.append(entry)
    return {
        "name": profile["name"],
        "contact": profile["contact"],
        "headline": version["headline"],
        "summary": version["summary"] or profile["summary"],
        "education": profile["education"],
        "experience": profile["experience"],
        "skills": [skills[label] for label in version["skill_order"] or skills],
        "projects": selected,
    }

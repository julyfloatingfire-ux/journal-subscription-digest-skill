#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SOURCE_TYPES = {"crossref", "crossref_title", "rss", "webpage", "manual"}


def load_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON-compatible YAML in {path}: line {exc.lineno}, column {exc.colno}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"top level must be an object: {path}")
    return value


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_profile(profile: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if profile.get("schema_version") != 1:
        errors.append("profile.schema_version must be 1")
    for field in ("project_title", "report_language", "timezone"):
        if not nonempty_string(profile.get(field)):
            errors.append(f"profile.{field} must be a non-empty string")
    target = profile.get("summary_target_characters")
    if not isinstance(target, int) or isinstance(target, bool) or target <= 0:
        errors.append("profile.summary_target_characters must be a positive integer")
    directions = profile.get("directions")
    if not isinstance(directions, list) or not directions:
        return errors + ["profile.directions must be a non-empty list"]
    seen: set[str] = set()
    for index, direction in enumerate(directions):
        prefix = f"profile.directions[{index}]"
        if not isinstance(direction, dict):
            errors.append(f"{prefix} must be an object")
            continue
        direction_id = direction.get("id")
        if not nonempty_string(direction_id) or not ID_PATTERN.fullmatch(direction_id):
            errors.append(f"{prefix}.id must use lowercase letters, digits, and hyphens")
        elif direction_id in seen:
            errors.append(f"{prefix}.id is duplicated: {direction_id}")
        else:
            seen.add(direction_id)
        if not nonempty_string(direction.get("title")):
            errors.append(f"{prefix}.title must be a non-empty string")
        if not isinstance(direction.get("summary_priority"), bool):
            errors.append(f"{prefix}.summary_priority must be true or false")
        minimum = direction.get("minimum_keyword_hits")
        if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum <= 0:
            errors.append(f"{prefix}.minimum_keyword_hits must be a positive integer")
        keywords = direction.get("keywords")
        if not isinstance(keywords, list) or not keywords or not all(nonempty_string(v) for v in keywords):
            errors.append(f"{prefix}.keywords must be a non-empty string list")
        excludes = direction.get("exclude_keywords")
        if not isinstance(excludes, list) or not all(nonempty_string(v) for v in excludes):
            errors.append(f"{prefix}.exclude_keywords must be a string list")
    return errors


def validate_journals(catalogue: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if catalogue.get("schema_version") != 1:
        errors.append("journals.schema_version must be 1")
    if not nonempty_string(catalogue.get("catalogue_title")):
        errors.append("journals.catalogue_title must be a non-empty string")
    journals = catalogue.get("journals")
    if not isinstance(journals, list) or not journals:
        return errors + ["journals.journals must be a non-empty list"]
    seen: set[str] = set()
    for index, journal in enumerate(journals):
        prefix = f"journals.journals[{index}]"
        if not isinstance(journal, dict):
            errors.append(f"{prefix} must be an object")
            continue
        journal_id = journal.get("id")
        if not nonempty_string(journal_id) or not ID_PATTERN.fullmatch(journal_id):
            errors.append(f"{prefix}.id must use lowercase letters, digits, and hyphens")
        elif journal_id in seen:
            errors.append(f"{prefix}.id is duplicated: {journal_id}")
        else:
            seen.add(journal_id)
        for field in ("title", "group"):
            if not nonempty_string(journal.get(field)):
                errors.append(f"{prefix}.{field} must be a non-empty string")
        if not isinstance(journal.get("include_unmatched_as_title_only"), bool):
            errors.append(f"{prefix}.include_unmatched_as_title_only must be true or false")
        source = journal.get("source")
        if not isinstance(source, dict) or source.get("type") not in SOURCE_TYPES:
            errors.append(f"{prefix}.source.type must be one of {sorted(SOURCE_TYPES)}")
            continue
        source_type = source["type"]
        if source_type == "crossref" and not nonempty_string(journal.get("issn")):
            errors.append(f"{prefix}.issn is required for source.type=crossref")
        if source_type in {"rss", "webpage"} and not nonempty_string(source.get("url")):
            errors.append(f"{prefix}.source.url is required for source.type={source_type}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate weekly digest configuration.")
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--journals", type=Path, required=True)
    args = parser.parse_args()
    try:
        profile = load_object(args.profile)
        journals = load_object(args.journals)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1
    errors = validate_profile(profile) + validate_journals(journals)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    priority = sum(1 for d in profile["directions"] if d["summary_priority"])
    adapters: dict[str, int] = {}
    for journal in journals["journals"]:
        source_type = journal["source"]["type"]
        adapters[source_type] = adapters.get(source_type, 0) + 1
    print("VALID")
    print(f"directions={len(profile['directions'])} priority_directions={priority}")
    print(f"journals={len(journals['journals'])} adapters={json.dumps(adapters, ensure_ascii=False, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

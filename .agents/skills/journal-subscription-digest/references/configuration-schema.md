# Configuration schema

Use UTF-8 JSON syntax in both `.yaml` files. This avoids a PyYAML dependency while remaining valid YAML.

## `research-directions.yaml`

Required top-level fields:

- `schema_version`: integer `1`.
- `project_title`: non-empty report title.
- `report_language`: output language, normally `zh-CN`.
- `timezone`: IANA timezone such as `Asia/Shanghai`.
- `summary_target_characters`: positive integer; a target, not permission to invent content.
- `directions`: non-empty list.

Each direction requires:

- `id`: unique lowercase identifier using letters, digits, and hyphens.
- `title`: label shown in the report.
- `summary_priority`: whether matched records need a GPT overview.
- `minimum_keyword_hits`: positive integer.
- `keywords`: non-empty list of specific Chinese and/or English expressions.
- `exclude_keywords`: list checked before inclusion.

The order of `directions` is also the section order in the weekly report. Put the most important research direction first and the broadest one last. When one article matches several directions, the renderer assigns it to the first matching direction.

Prefer multiword technical terms over broad single words. A direction can be broad, but broad keywords raise false positives. Keep spelling variants and common translations together.

## `journals.yaml`

Required top-level fields:

- `schema_version`: integer `1`.
- `catalogue_title`: human-readable catalogue name.
- `journals`: non-empty list.

Each journal requires:

- `id`: unique lowercase identifier using letters, digits, and hyphens.
- `title`: canonical journal title.
- `group`: report section/group.
- `discipline`: optional discipline label.
- `issn`: optional ISSN; strongly preferred for Crossref.
- `include_unmatched_as_title_only`: include unmatched records as titles when true.
- `source`: object with supported `type`; add adapter-specific fields as described in `source-adapters.md`.

Do not infer that a journal is indexed by a core list merely from its title. Record core-list membership only from a dated authoritative list, and keep that provenance outside credentials.

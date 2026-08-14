---
name: journal-subscription-digest
description: "Build, configure, validate, and run a reusable journal-subscription digest from two user-edited files: research directions and a journal catalogue. Use when Codex needs to create or operate recurring literature monitoring, filter articles by research interests, produce continuously numbered Markdown reports, full-abstract mobile image galleries, and anomaly lists, append Chinese translations to English titles, summarize priority papers only from supplied abstracts, adapt a digest to another discipline, or optionally stage user-selected records for Zotero. Do not use for one-off paper summaries or ordinary citation formatting."
---

# 期刊订阅推送

## Core contract

Treat these as the only routinely user-edited files:

1. `digest-config/research-directions.yaml`: research directions, keywords, exclusions, and summary priority.
2. `digest-config/journals.yaml`: journals, groups, identifiers, and source adapters.

Store both files as JSON syntax with a `.yaml` extension so the bundled scripts run with the Python standard library. Never place credentials in either file.

## Initialize or locate configuration

- If both files exist, validate them before retrieval.
- If either file is absent, run:
  `python3 <skill>/scripts/init_digest_project.py --target <project-root>`
- Ask the user to edit only the two generated files. Preserve all other defaults unless the user requests a behavior change.
- Run:
  `python3 <skill>/scripts/validate_config.py --profile <profile> --journals <journals>`
- Stop on validation errors. Do not silently repair ambiguous journal identifiers or research rules.

Read [configuration-schema.md](references/configuration-schema.md) when creating or changing either configuration file.

## Generate a weekly issue

1. Interpret the date interval in the configured timezone. Use the preceding complete seven-day interval unless the user gives exact dates.
2. Retrieve candidate metadata only from adapters declared in `journals.yaml`. Read [source-adapters.md](references/source-adapters.md) before retrieval.
3. Preserve source title, authors, journal, dates, DOI/URL, and original abstract. After feed retrieval, try to enrich truncated abstract snippets from the official article or publisher page when accessible. Record abstract provenance and completeness. Never describe an RSS snippet ending in an ellipsis as a complete abstract.
4. Remove non-article matter when it is clearly labeled as an editorial, correction, retraction, table of contents, or book review. Keep uncertain records in the anomaly list.
5. Deduplicate in this order: normalized DOI, then exact normalized title plus first author and year, then conservative near-title review. Never merge distinct records solely because titles are similar.
6. Match directions against title, abstract, and source keywords. Apply `exclude_keywords` first. Require each direction's `minimum_keyword_hits`.
7. Treat a record as priority when it matches a direction whose `summary_priority` is true.
8. Write a concise Chinese overview only when an original abstract is present. Clearly distinguish the author's question, method/material, claim, and conclusion. Do not add claims that the abstract does not support. If the abstract is absent, omit the overview and record `missing_source_text_for_summary`.
9. Use the order of `directions` in `research-directions.yaml` as the report's section and reading order. When a record matches several directions, place it under the first matching direction; put included unmatched records in a final `其他论文` section. Assign every displayed record a continuous Arabic number and never restart numbering between sections.
10. For every English article title, preserve the original title and append an accurate Chinese translation in parentheses. Store it separately as `title_zh`; never overwrite the source title used for DOI matching or Zotero. Translating a title does not authorize a content overview when no abstract exists.
11. Display the linked article title once as the entry heading. On the metadata line, show only author, journal, and publication date; do not repeat the title or DOI there.
12. Display the preserved abstract for every article, regardless of language or priority. For foreign records, place the Chinese GPT overview after the original-language abstract. If a source supplies only a truncated abstract, label it accurately as a source excerpt and retain it while attempting later enrichment. If no abstract is present, state that the source supplied none and do not generate a content overview.
13. Put unmatched records from journals configured with `include_unmatched_as_title_only: true` in the final `其他论文` section. Omit other unmatched records.
14. Save both a Markdown weekly report and a Markdown anomaly list on every run. Keep retrieval failures and no-result sources out of the reader-facing weekly report; retain them only in the separate anomaly list for maintenance.
15. When an image gallery is requested, render a portrait cover plus one or two articles per image. Put long abstracts on their own image; pair only short articles that remain legible. Preserve the same numbering and section order as the Markdown report. Include title, author, journal, date, complete available abstract, and any GPT overview in that order. Prefer deterministic HTML/CSS-to-PNG rendering so academic text is not altered by image generation. Produce an index/manifest and visually inspect the cover, a paired page, the longest page, and the final page.

When a normalized records JSON file is available, render consistently with:

```bash
python3 <skill>/scripts/render_weekly_report.py \
  --profile digest-config/research-directions.yaml \
  --journals digest-config/journals.yaml \
  --articles work/articles.json \
  --start YYYY-MM-DD --end YYYY-MM-DD \
  --output reports/weekly-YYYY-MM-DD-to-YYYY-MM-DD.md \
  --anomalies reports/anomalies-YYYY-MM-DD-to-YYYY-MM-DD.md
```

Read [record-contract.md](references/record-contract.md) before constructing `articles.json`.

## Schedule and deliver

- For an automatic Codex push, create or update a weekly automation only after the user chooses the weekday, time, and timezone.
- Make the automation invoke this Skill and point to the two config files; do not embed the full journal list or keyword set in the automation prompt.
- Treat an empty issue as a valid report when sources were checked. Distinguish it from a failed run.
- If the user selects titles after reading the report, stage only those records for Zotero. Read [zotero-safety.md](references/zotero-safety.md) and use the Zotero Skill for local Zotero operations.

## Safety rules

- Never read, print, copy, package, or commit `.env`, API keys, cookies, or Zotero credentials.
- Never write to Zotero merely because a report was generated. Require explicit authorization for the selected records and show a dry-run first.
- Never delete or overwrite Zotero items, notes, attachments, collections, or human tags.
- Keep the publisher/author abstract in the item metadata; place a GPT overview in a child note.
- Do not describe inaccessible full text as read.
- Cite or link each article to its DOI, publisher page, or journal page whenever available.

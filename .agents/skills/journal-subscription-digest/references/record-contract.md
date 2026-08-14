# Normalized record contract

Pass a JSON array to `render_weekly_report.py`. Each object supports:

```json
{
  "title": "Required article title",
  "title_zh": "Chinese translation when the source title is English",
  "authors": ["Author One", "Author Two"],
  "journal_id": "must match journals.yaml",
  "published": "YYYY-MM-DD",
  "doi": "10.xxxx/example",
  "url": "https://publisher.example/article",
  "abstract": "Original author or publisher abstract",
  "abstract_complete": true,
  "abstract_source_url": "https://publisher.example/article",
  "source_keywords": ["optional", "keywords"],
  "gpt_summary": "Optional source-grounded overview",
  "source_name": "Crossref",
  "retrieved_at": "ISO-8601 timestamp"
}
```

Required fields are `title` and `journal_id`. Keep unknown values empty; do not replace them with guesses.

The renderer applies keyword matching and enforces the no-abstract/no-summary rule. It does not verify whether a supplied abstract is authentic, so verify provenance during retrieval. The `gpt_summary` is never a substitute for `abstract`.

Set `abstract_complete` to `true` only when the source explicitly supplies the full author/publisher abstract. Set it to `false` for truncated RSS descriptions or snippets and preserve the complete text actually returned in `abstract`; never remove a source ellipsis or relabel a snippet as complete. Use `abstract_source_url` for the page from which the abstract was verified.

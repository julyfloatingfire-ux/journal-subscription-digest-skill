# Source adapters

Use the declared adapter for each journal. Prefer primary journal/publisher metadata over aggregators.

## `crossref`

Use the ISSN filter and publication date window. Verify returned container title against the configured title. Crossref coverage and publication dates can be incomplete, especially for some Chinese-language journals.

Required journal field: `issn`.

## `crossref_title`

Query by journal title when no reliable ISSN is available. Require a conservative normalized title match and record ambiguous matches. Do not accept a result only because a search engine ranked it highly.

## `rss`

Read the feed URL, preserve item links and supplied dates, and follow publisher links only when needed for abstracts.

Required source field: `url`.

## `webpage`

Use the journal's official current-issue or online-first page. Capture the page URL and retrieval date. Respect access controls; do not bypass paywalls or automated-access restrictions.

Required source field: `url`.

## `manual`

Do not fabricate results. Put the journal in the anomaly list as requiring manual review, with its configured homepage when present.

## Date handling

Prefer an explicit online publication date, then issue publication date. If only a month, issue, or year is known, include the record only after manual confirmation that it belongs to the interval; otherwise flag `date_precision_insufficient`.


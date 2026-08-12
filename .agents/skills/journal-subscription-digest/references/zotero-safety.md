# Zotero selective-write protocol

1. Generate the weekly report without writing to Zotero.
2. Ask the user to return exact titles, DOI values, or stable report IDs.
3. Resolve each selection to one report record. Stop on ambiguous titles.
4. Search Zotero for duplicates by normalized DOI, then title plus first author and year.
5. Produce a dry-run showing create, reuse, child-note, collection, and tag actions.
6. Write only after explicit authorization for that dry-run.
7. Preserve all existing fields and human tags. Add generated tags with a recognizable prefix.
8. Keep the original abstract in `abstractNote`. Put the GPT overview in a child note labeled as GPT-generated.
9. Never delete items, notes, attachments, collections, or tags. Never upload PDFs unless separately authorized.
10. Produce a post-write receipt with Zotero item keys and any skipped or failed records.


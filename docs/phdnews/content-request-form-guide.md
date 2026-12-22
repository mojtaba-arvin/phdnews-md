# Submitting a PhDNews content request

1. Open the **Content request** Issue form.
2. Select create, update, repair, or logical archive. Archive changes only the canonical record status to `archived` and preserves the record and its references. Physical deletion remains a separate high-risk operation under Issue #326.
3. Describe the record by its human-readable title/name and known public URL. Do not look up or invent internal IDs.
4. Provide the complete desired Markdown body when the record has one. Add author, taxonomy, related content, media, sources, SEO, and publication intent where applicable.
5. Submit the Issue. Its body is the readable editorial request and history surface.
6. The authorized content-writing agent prepares one canonical structured request object from that submission, validates it against the v1 request schema, and posts the strict `content-write:v1` comment. The machine payload is not a second independently authored article.
7. The repository workflow validates the payload and canonical database, creates an issue-scoped PR, enables GitHub auto-merge, and waits for the required checks and merge result. After the merged result is durably recorded, it closes the tracking Issue. If GitHub leaves auto-merge pending, the Issue stays open and the same request can be safely resumed. A form submission by itself does not mutate canonical records.

Unknown references and URLs are left unresolved and reported for correction; they are never guessed. Physical deletion is not offered by this form and remains subject to the separate high-risk authorization policy.

# Editorial read/write workflow

This repository is the canonical content database. The legacy source repository is read-only migration evidence. The editorial CLI operates on a checkout and never writes to the default branch.

The supported commands are: list, show, validate, create-article, create-tag, update-article, and reply. Run the CLI with Python 3 and the repository's pinned jsonschema, referencing, and PyYAML dependencies from requirements-test.txt.

The reader accepts safe YAML 1.2 frontmatter, including the JSON-compatible subset used by migrated records. It rejects duplicate keys, non-string keys, aliases, anchors, explicit tags, merge keys, and non-finite numbers; timestamps remain strings for schema validation. Newly authored frontmatter is serialized deterministically as JSON, which is a strict subset of YAML 1.2 and matches the current migrated record serialization. The Markdown body remains outside frontmatter. Article input is a JSON object containing title and body, plus optional stable tag_ids, category_ids, author_ids, topic_ids, SEO metadata, route, locale, and status. Only existing stable taxonomy/author/media IDs are accepted; the CLI does not silently create or guess tag references. Create a tag explicitly with create-tag when requested.

Update input is a JSON object with a record object containing only editable article fields and an optional body replacement. Updates require the current file SHA-256, so stale edits fail rather than overwriting newer content. Reply input contains body and an optional display_name. Replies retain the parent and thread-root IDs, inherit the commented-on target, and are created with moderation_status pending. Display names are not identity keys.

The CLI validates the selected JSON Schema, duplicate stable IDs, and internal references. The validate command checks all parseable canonical content and editorial relationships. Writes fail closed if the repository cannot be indexed, if an ID collides, if a reference is missing, or if an update SHA is stale.

The CLI writes only to a local working tree. For content supplied in chat, the agent performs equivalent reads and validation against a pinned GitHub branch, writes the Markdown records on an issue-linked branch, opens a normal PR, and never writes directly to main. Merging a record PR updates the database; it does not claim that a public site has been deployed.

## Optional Fastfeed build handoff

A build is a separate, explicit operation after the content PR is merged. The handoff pins the exact phdnews-md commit SHA and passes that immutable SHA as build input to a supported Fastfeed workflow. It must not read a floating main branch, write generated output back into this database, or make Fastfeed a runtime dependency of the content store.

The handoff is opt-in per request. Before invoking it, inspect the current Fastfeed workflow contract and confirm that it accepts a content-repository/ref input. If not, add that capability in a separate reviewed Fastfeed PR. Record the Fastfeed workflow run URL and exact content SHA used. Content registration alone never triggers a build.

# Discussion author projection reconciliation

## Pinned evidence
- Source repository: `p1458/phdnews`
- Source commit: `1f40bbc99331b82e53b96a21c5b09a392fe1a2d4`
- Build commit: `31e75b2f20d89b7b19db34a005246ea83cd8fae3`
- Input: `migration/intermediate/build-discussion-records.json`
- Query projection: `GET_STATUS` / `CommentFields`

## Results
- Discussion entries inspected: 45
- Entries with at least one non-null author/profile value: 2
- Entries with no author/profile values in the inspected projections: 43
- Distinct observed display names: `میثم`, `مجتبی`
- Stable author IDs/database IDs selected: 0
- Name-based joins performed: 0
- Conflicting author projection variants within an entity: 0

## Canonicalization boundary
The pinned selected GraphQL projection exposes `WpUser.node.name` and the profile value object, but does not select a stable user `id` or `databaseId`. The two non-null display-name projections are retained as per-discussion-entry evidence only. They are not promoted to Author entities and are not used to join records. The remaining entries preserve explicit nulls. The machine-readable index stores every observed projection and its source payload path.

The Build relationship ledger remains separate: 45 `commented_on` edges target post key `964e`; 14 `parent` edges resolve within the 31 root topics; 45 `thread_root` edges are retained. These are Build-visible locators, not verified WordPress database foreign keys.

## Validation
- Exactly one status projection exists for each of the 45 discussion entities.
- Every observed author/profile projection is retained with its source payload path.
- No display-name or profile-based identity join is performed.
- Database IDs, user table identity, and FK constraints remain unresolved until an authorized database/schema export is available.

Machine-readable evidence: `migration/intermediate/discussion-author-projection-index.json`.

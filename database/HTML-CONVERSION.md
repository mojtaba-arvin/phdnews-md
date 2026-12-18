# Legacy HTML description conversion contract

**Status:** Converter script and unit fixtures are implemented. The staging run against the pinned source snapshot, full test execution, and link-resolution acceptance are still pending.

## Scope

The taxonomy source contains 46 non-empty HTML descriptions: 37 tags and nine categories. Four additional categories and 218 tags have no HTML description and were imported separately. The clean database currently has 219 tags and four categories; this conversion work is required to complete the remaining 45 taxonomy records and restore their source descriptions.

See the [HTML description audit](../migration/reconciliation/taxonomy-html-description-audit.json).

## Required converter behavior

Use a deterministic, safe HTML-to-Markdown converter based on an explicit allowlist. It must preserve semantic content, not legacy presentation:

| HTML | Canonical Markdown |
|---|---|
| `h2`, `h3` | `##`, `###` headings |
| `p` | Paragraph |
| `strong`, `b` | Bold |
| `em`, `i` | Italic |
| `ul`, `ol`, `li` | Ordered/unordered lists |
| `blockquote` | Markdown blockquote |
| `br` | Line break |
| `a` | Markdown link with resolved target |
| `img` | Markdown image with resolved media reference or explicit exception |
| `figure`, `figcaption` | Image plus caption |
| `table`, `thead`, `tbody`, `tr`, `th`, `td` | Markdown table when structurally representable |

Drop inline styles, alignment attributes, CSS classes, target/rel attributes, renderer wrappers, and other presentation-only attributes. Drop scripts, stylesheets, event handlers, and executable markup. Do not retain raw HTML as the canonical fallback.

## Typed internal links

Canonical Markdown remains ordinary Markdown syntax, but internal targets use a renderer-neutral URI scheme:

- `phdnews://tag/<id-suffix>`
- `phdnews://category/<id-suffix>`
- `phdnews://article/<id-suffix>`
- `phdnews://media/<id-suffix>`

The database validator must resolve each typed target to exactly one record of the declared type. External HTTP/HTTPS links remain external Markdown links. Local fragment anchors such as `#news` remain local fragments.

## Link resolution evidence

The audit found 221 taxonomy/article internal-link occurrences. 213 resolve against the complete taxonomy route index and the 33-record article route index. Eight occurrences point to two distinct `/shared/` routes absent from the article index:

- `/shared/2ef6/جوایز-رتبه-های-تک-رقمی-کنکور-دکتری-۱۴۰۱-چیست-1646904983116/` (five occurrences)
- `/shared/56a4/نتایج-دکتری-۱۴۰۱-چه-زمانی-اعلام-می-شود-1646576717744/` (three occurrences)

Do not fabricate article records for these targets. Keep the original route in a migration exception with every source owner and occurrence. The converter may preserve an absolute source URL in the rendered Markdown only if the exception is explicit and the unresolved state remains machine-readable.

The audit also found 67 external links, 17 root-relative links, five fragment-only links, nine internal links with fragments, one image, and one table. Root-relative links must be classified as site-home references or explicit exceptions; they must not be silently treated as external links.

## Determinism and safety gates

1. Parse malformed HTML without executing or fetching anything.
2. Normalize line endings and whitespace deterministically while preserving Persian text and meaningful punctuation.
3. Preserve ordered list order, table cell order, captions, and link text.
4. Resolve taxonomy/article routes using pinned source indexes and canonical ID algorithms.
5. Record every unresolved link, unsupported element, image, and conversion loss in a disposition ledger.
6. Parse the generated Markdown again and validate every typed link.
7. Re-running the converter with identical source snapshots and mapping versions must produce byte-identical Markdown.
8. Keep original HTML unchanged under migration evidence; never overwrite it during conversion.

## Staging command

The converter writes body-only Markdown files under `migration/intermediate/markdown-converted/taxonomies/`; it never writes to `database/records/`.

```sh
python scripts/convert_taxonomy_html_descriptions.py
python scripts/convert_taxonomy_html_descriptions.py --write
python scripts/convert_taxonomy_html_descriptions.py --check
```

The generated report records link counts, output digests, and every unresolved route or media reference. It is not safe to promote the staged bodies yet: the 33 article targets are still in extraction output rather than the clean database, and two shared routes are absent from the article index.

## Acceptance

Do not import the 37 description-bearing tags and nine description-bearing categories into the clean database until the converter, link resolver, exception ledger, and round-trip fixtures pass. The 45 records may be created as metadata-only records only through an explicit reviewed decision; their descriptions must not be discarded silently.

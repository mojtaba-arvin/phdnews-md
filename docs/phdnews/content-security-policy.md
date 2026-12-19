# Canonical content security policy

**Policy:** `phdnews-content-security/1`  
**Machine-readable definition:** `schemas/phdnews/content-security-policy-v1.json`

## Canonical Markdown boundary

Canonical record bodies are Markdown, not HTML. Raw HTML elements, HTML comments, processing instructions, event handlers, and embedded HTML media are rejected by the database validator and the editorial write path. Code fences and inline code are treated as code, not rendered HTML.

Inline links may use HTTP(S), mailto, tel, typed `phdnews://` references, and local fragments. HTTP(S) links must have a valid host and may not contain credentials. Protocol-relative URLs and other schemes are rejected. Typed links are resolved separately by the database validator.

Canonical images must use typed `phdnews://media/<stable-id>` references. External images are not loaded from canonical Markdown; unresolved external article images are demoted to ordinary links and remain recorded as migration exceptions until exact media mapping is available. This prevents remote tracking pixels and implicit external image requests.

## User-generated discussion policy

Discussion entries use a stricter URL policy:
- HTTP(S) and typed internal links are permitted.
- mailto, tel, relative-path, protocol-relative, and unsafe-scheme links are not emitted.
- Images and raw HTML are forbidden.
- Imported scripts and styles are suppressed; unsupported interactive/embed elements are not preserved as executable markup.
- A renderer must add `rel="ugc nofollow noopener noreferrer"` to external discussion links.

## Legacy HTML ingestion

The article and taxonomy converters use an explicit semantic-element allowlist. Only `href`, `src`, and `alt` are consumed; style, class, id, target, rel, and all event-handler attributes are ignored. Scripts/styles are suppressed. Unsafe schemes, credentials, protocol-relative URLs, and unsafe image/video sources are dropped and recorded as conversion exceptions. Ingestion never fetches external resources.

External video references may be preserved as ordinary links when their scheme is safe; they are not emitted as raw embed markup. Unsupported elements are reported rather than silently promoted as executable HTML.

## Enforcement points

- `scripts/content_security.py` validates URL destinations and Markdown bodies.
- `scripts/phdnews_content.py` enforces the policy in full-database validation and candidate writes.
- `scripts/convert_taxonomy_html_descriptions.py` applies URL checks during taxonomy/article HTML conversion.
- `scripts/promote_clean_discussions.py` applies the stricter user-generated link policy before discussion promotion.
- `tests/test_content_security.py` covers malicious schemes, entity/percent obfuscation, event handlers, scripts, embeds, remote images, code fences, safe links, and discussion-specific restrictions.

This policy is an ingestion and canonical-data boundary. A future renderer must still render external links with the stated rel attributes, escape all text, never inject raw HTML, and avoid automatic fetching of untrusted media.

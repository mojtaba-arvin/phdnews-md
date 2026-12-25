# Pinned database consumer contract v1

## Purpose

A consumer reads one immutable PhDNews Markdown database export and produces a deterministic projection. The consumer does not write to canonical records, relationships, or source migration trees. Gatsby is not a runtime dependency. Fastfeed/Astra integrations remain separately selectable adapters.

## Input contract

- Input format: `phdnews-markdown-database-export`, format version `1`.
- `source_commit_sha` is a full lowercase 40-character Git commit SHA and identifies the exact canonical database revision.
- Every record carries a stable typed ID, the canonical record envelope, and its Markdown body.
- The exporter sorts records by stable ID and declares exact record counts, per-type counts, schema versions, and body-grammar versions.
- The consumer validates the declarations against the actual records; it fails closed on count, identity, ordering, schema, grammar, or SHA inconsistencies.

## Supported versions

Contract v1 supports schema version 1 for the declared record families and media-asset schema versions 1 and 2, as listed in `schemas/phdnews/consumer-contract-v1.json`; body grammar version 1 remains supported. Media v2 deliberately excludes migration-local filesystem paths and keeps build inputs in a separate migration manifest that this read-only consumer does not need or read. This is a versioned compatibility declaration, not a claim that every family has a bespoke rendering implementation. The reference adapter preserves each validated record and body as typed data so framework-specific renderers can be added independently.

Unsupported schema or body-grammar versions are rejected with a clear error. A future version must update the contract, fixtures, and compatibility tests rather than silently reinterpret records.

## Projection

The reference adapter emits `phdnews-consumer-projection` v1 with:
- the exact source commit SHA and consumer-contract version;
- deterministic ID-ordered records with type/schema/body-grammar metadata;
- record counts and version declarations;
- a SHA-256 digest over the canonical JSON projection before the digest field is added.

The same input snapshot and contract produce byte-identical output. Output is written separately; the adapter rejects output paths inside the canonical record and relationship trees or paths that overwrite its input/contract.

## Read-only boundary

The adapter only reads the snapshot and contract. It does not import write APIs, open canonical record paths for writing, or call GitHub. Tests compare the input snapshot before and after projection and exercise the projection function using in-memory fixtures. The canonical exporter remains responsible for creating a pinned snapshot from a clean checkout.

## Verification

Run:

```bash
make consumer-test
python3 scripts/phdnews_consumer.py --input generated/exports/phdnews-database.json --output generated/consumer/projection.json
```

Record the exact source SHA, supported schema/body-grammar versions, projection digest, and test results for each accepted dataset.

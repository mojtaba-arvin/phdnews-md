.PHONY: media-contract-migrate media-fallback-generate seo-route-disposition seo-route-disposition-check seo-route-metadata seo-route-metadata-check seo-discovery-artifacts seo-discovery-artifacts-check taxonomy-seo-promote taxonomy-seo-check advertising-promote advertising-check advertising-dry-run design-system-promote design-system-check design-system-dry-run navigation-promote navigation-promotion-check navigation-promotion-dry-run discussion-promote discussion-promotion-check discussion-promotion-dry-run clean-database-promote clean-database-check discussion-render-check test taxonomy-validate media-fallback-validate taxonomy-membership-reconcile taxonomy-payload-check database-check database-promote database-validate migration-database-promote migration-database-check database-acceptance manifest-validate manifest-migrate template-update template-adopt template-migrate content-list content-validate extraction-content-validate taxonomy-html-stage taxonomy-html-check article-html-stage article-html-check article-html-validate consumer-test consumer-project release-test release-build release-verify

test:
	python3 -m pip install --disable-pip-version-check -r requirements-test.txt
	python3 -m unittest discover -s tests -v

TAXONOMY_VALIDATION_REPORT ?= migration/reports/taxonomy-markdown-draft-validation.json

taxonomy-validate:
	python3 scripts/validate_taxonomy_markdown_drafts.py --expected-count 268 --report "$(TAXONOMY_VALIDATION_REPORT)"

TAXONOMY_HTML_OUTPUT_DIR ?= migration/intermediate/markdown-converted/taxonomies
TAXONOMY_HTML_REPORT ?= migration/reconciliation/taxonomy-html-conversion-report.json

taxonomy-html-stage:
	python3 scripts/convert_taxonomy_html_descriptions.py --write --output-dir "$(TAXONOMY_HTML_OUTPUT_DIR)" --report "$(TAXONOMY_HTML_REPORT)"

taxonomy-html-check:
	python3 scripts/convert_taxonomy_html_descriptions.py --check --output-dir "$(TAXONOMY_HTML_OUTPUT_DIR)" --report "$(TAXONOMY_HTML_REPORT)"

ARTICLE_HTML_OUTPUT_DIR ?= migration/intermediate/markdown-converted/articles
ARTICLE_AUTHOR_OUTPUT_DIR ?= migration/intermediate/markdown-converted/authors
ARTICLE_HTML_REPORT ?= migration/reconciliation/article-html-conversion-report.json

article-html-stage:
	python3 scripts/convert_article_html_to_markdown.py --write --output-dir "$(ARTICLE_HTML_OUTPUT_DIR)" --author-output-dir "$(ARTICLE_AUTHOR_OUTPUT_DIR)" --report "$(ARTICLE_HTML_REPORT)"

article-html-check:
	python3 scripts/convert_article_html_to_markdown.py --check --output-dir "$(ARTICLE_HTML_OUTPUT_DIR)" --author-output-dir "$(ARTICLE_AUTHOR_OUTPUT_DIR)" --report "$(ARTICLE_HTML_REPORT)"

ARTICLE_STAGING_VALIDATION_REPORT ?= migration/reconciliation/article-staging-validation.json

article-html-validate:
	python3 scripts/validate_article_staging.py --article-dir "$(ARTICLE_HTML_OUTPUT_DIR)" --author-dir "$(ARTICLE_AUTHOR_OUTPUT_DIR)" --report "$(ARTICLE_STAGING_VALIDATION_REPORT)"

manifest-validate:
	python3 scripts/github-repository-bootstrap/manifest_state.py validate

manifest-migrate:
	python3 scripts/github-repository-bootstrap/manifest_state.py migrate --write

# Requires gh auth with Contents:write, Workflows:write, Issues:write, and Pull requests:write on the destination.
# SOURCE_SHA must equal HEAD of this Bootstrap checkout; the updater verifies origin and ancestry.
template-update:
	@test -n "$(TARGET_REPOSITORY)" || (echo "Set TARGET_REPOSITORY=OWNER/REPOSITORY" >&2; exit 2)
	@test -n "$(SOURCE_SHA)" || (echo "Set SOURCE_SHA to a full immutable Bootstrap commit SHA" >&2; exit 2)
	python3 scripts/github-repository-bootstrap/template_update.py --target-repository "$(TARGET_REPOSITORY)" --source-sha "$(SOURCE_SHA)" --client cli

# Preview is read-only. APPLY=true creates an issue-linked destination PR.
# Apply requires destination Contents:write, Workflows:write, Issues:write, and Pull requests:write.
PROFILE ?= standard-agent
APPLY ?= false
template-adopt:
	@test -n "$(TARGET_REPOSITORY)" || (echo "Set TARGET_REPOSITORY=OWNER/REPOSITORY" >&2; exit 2)
	@test -n "$(SOURCE_SHA)" || (echo "Set SOURCE_SHA to a full immutable Bootstrap commit SHA" >&2; exit 2)
	python3 scripts/github-repository-bootstrap/adoption.py --target-repository "$(TARGET_REPOSITORY)" --source-sha "$(SOURCE_SHA)" --profile "$(PROFILE)" --client cli $(if $(filter true,$(APPLY)),--apply,)

# Explicit remote PR migration for an existing consumer manifest v1.
template-migrate:
	@test -n "$(TARGET_REPOSITORY)" || (echo "Set TARGET_REPOSITORY=OWNER/REPOSITORY" >&2; exit 2)
	@test -n "$(SOURCE_SHA)" || (echo "Set SOURCE_SHA to a full immutable Bootstrap commit SHA" >&2; exit 2)
	python3 scripts/github-repository-bootstrap/adoption.py --migrate --target-repository "$(TARGET_REPOSITORY)" --source-sha "$(SOURCE_SHA)" --client cli $(if $(filter true,$(APPLY)),--apply,)

media-contract-migrate:
	python3 scripts/migrate_media_asset_contract.py --write
	python3 scripts/migrate_media_asset_contract.py --check

media-fallback-generate:
	python3 scripts/generate_content_media_derivatives.py --write

media-fallback-validate:
	python3 scripts/validate_content_media_fallbacks.py

media-render-validate:
	python3 tools/migration/render_content_media.py --write

media-render-check:
	python3 tools/migration/render_content_media.py --check

TAXONOMY_MEMBERSHIP_REPORT ?= migration/reports/taxonomy-membership-reconciliation.json

taxonomy-membership-reconcile:
	python3 scripts/reconcile_taxonomy_memberships.py --report "$(TAXONOMY_MEMBERSHIP_REPORT)"

TAXONOMY_PAYLOAD_SOURCE_ROOT ?=

taxonomy-payload-materialize:
	@test -n "$(TAXONOMY_PAYLOAD_SOURCE_ROOT)" || (echo "Set TAXONOMY_PAYLOAD_SOURCE_ROOT to the pinned source checkout root" >&2; exit 2)
	python3 scripts/materialize_taxonomy_route_payloads.py --source-root "$(TAXONOMY_PAYLOAD_SOURCE_ROOT)" --apply

taxonomy-payload-check:
	@test -n "$(TAXONOMY_PAYLOAD_SOURCE_ROOT)" || (echo "Set TAXONOMY_PAYLOAD_SOURCE_ROOT to the pinned source checkout root" >&2; exit 2)
	python3 scripts/materialize_taxonomy_route_payloads.py --source-root "$(TAXONOMY_PAYLOAD_SOURCE_ROOT)" --check

relationship-generate:
	python3 scripts/generate_build_relationship_records.py

discussion-render-check:
	python3 tools/migration/render_build_discussion_markdown.py --check

# Legacy extraction promotion. These commands write/check migration outputs under content/ and relationships/; they do not populate database/.
database-promote: migration-database-promote

migration-database-promote:
	python3 scripts/promote_build_markdown_records.py
	python3 scripts/promote_additional_canonical_records.py

migration-database-check:
	python3 scripts/promote_build_markdown_records.py --check
	python3 scripts/promote_additional_canonical_records.py --check

# Validate the clean database and independently verify reproducible extraction outputs.
database-check: database-validate migration-database-check

# TEST_LOG must point to the successful full-suite log; run after database-check and git diff --check.
TEST_LOG ?=
database-acceptance:
	@test -n "$(TEST_LOG)" || (echo "Set TEST_LOG to the successful make test log" >&2; exit 2)
	python3 scripts/build_database_acceptance_report.py --test-log "$(TEST_LOG)" --deterministic-check-passed --whitespace-check-passed

content-list:
	python3 scripts/phdnews_content.py list

consumer-test:
	python3 -m unittest discover -s tests -p test_phdnews_consumer.py -v

release-test:
	python3 -m unittest discover -s tests -p test_phdnews_release.py -v

RELEASE_SOURCE_SHA ?= $(shell git rev-parse HEAD)
RELEASE_DIR ?= dist/phdnews-database-release

release-build:
	python3 scripts/phdnews_release.py build --source-sha "$(RELEASE_SOURCE_SHA)" --artifact "$(RELEASE_DIR)/phdnews-database.json" --manifest "$(RELEASE_DIR)/manifest.json"

release-verify:
	python3 scripts/phdnews_release.py verify --artifact "$(RELEASE_DIR)/phdnews-database.json" --manifest "$(RELEASE_DIR)/manifest.json"

consumer-project:
	@test -n "$(SNAPSHOT)" || (echo "Set SNAPSHOT to a pinned database export JSON" >&2; exit 2)
	@test -n "$(OUTPUT)" || (echo "Set OUTPUT to the consumer projection JSON path" >&2; exit 2)
	python3 scripts/phdnews_consumer.py --input "$(SNAPSHOT)" --output "$(OUTPUT)"

content-validate database-validate:
	python3 scripts/phdnews_content.py validate

# Read-only validation of the preserved extraction tree; never used for clean database writes.
extraction-content-validate:
	python3 scripts/phdnews_content.py --records-root content --relationships-root relationships/content validate --allow-unknown-types

clean-database-promote:
	python3 scripts/promote_clean_database_records.py --write

clean-database-check:
	python3 scripts/promote_clean_database_records.py --check

DISCUSSION_PROMOTION_REPORT ?= migration/reconciliation/discussion-promotion-report.json

discussion-promote:
	python3 scripts/promote_clean_discussions.py --write --report "$(DISCUSSION_PROMOTION_REPORT)"

discussion-promotion-check:
	python3 scripts/promote_clean_discussions.py --check --report "$(DISCUSSION_PROMOTION_REPORT)"

discussion-promotion-dry-run:
	python3 scripts/promote_clean_discussions.py --dry-run --report "$(DISCUSSION_PROMOTION_REPORT)"

NAVIGATION_PROMOTION_REPORT ?= migration/reconciliation/navigation-promotion-report.json

navigation-promote:
	python3 scripts/promote_clean_navigation.py --write

navigation-promotion-check:
	python3 scripts/promote_clean_navigation.py --check

navigation-promotion-dry-run:
	python3 scripts/promote_clean_navigation.py --dry-run

design-system-promote:
	python3 scripts/promote_clean_design_system.py --write

design-system-check:
	python3 scripts/promote_clean_design_system.py --check

design-system-dry-run:
	python3 scripts/promote_clean_design_system.py --dry-run

ADVERTISING_PROMOTION_REPORT ?= migration/reconciliation/advertising-promotion-report.json

advertising-promote:
	python3 scripts/promote_clean_advertising.py --write

advertising-check:
	python3 scripts/promote_clean_advertising.py --check

advertising-dry-run:
	python3 scripts/promote_clean_advertising.py --dry-run

advertising-runtime-check:
	python3 -m unittest discover -s tests -p test_advertising_runtime.py

content-security-check:
	python3 -m unittest discover -s tests -p test_content_security.py

SEO_ROUTE_DISPOSITION_REPORT ?= migration/reports/seo-route-disposition-report.json

seo-route-disposition:
	python3 scripts/build_seo_route_disposition_report.py --output "$(SEO_ROUTE_DISPOSITION_REPORT)"

seo-route-disposition-check:
	python3 scripts/build_seo_route_disposition_report.py --check --output "$(SEO_ROUTE_DISPOSITION_REPORT)"

seo-route-metadata:
	python3 scripts/build_seo_route_metadata.py

seo-route-metadata-check:
	python3 scripts/build_seo_route_metadata.py --check

seo-discovery-artifacts:
	python3 scripts/build_seo_discovery_artifacts.py

seo-discovery-artifacts-check:
	python3 scripts/build_seo_discovery_artifacts.py --check


TAXONOMY_SEO_PROMOTION_REPORT ?= migration/reconciliation/taxonomy-seo-promotion-report.json

taxonomy-seo-promote:
	python3 scripts/promote_taxonomy_seo_from_build.py --write

taxonomy-seo-check:
	python3 scripts/promote_taxonomy_seo_from_build.py --check


seo-legacy-build-comparison:
	python3 scripts/refresh_seo_legacy_build_route_comparison.py --write

seo-legacy-build-comparison-check:
	python3 scripts/refresh_seo_legacy_build_route_comparison.py --check

# Dependency-neutral renderer command for workflows that preinstall preview requirements.
.PHONY: preview-build
PREVIEW_OUTPUT_DIR ?= dist/database-preview
PREVIEW_SOURCE_SHA ?= $(shell git rev-parse HEAD)
preview-build:
	@python3 scripts/phdnews_preview.py build --source-sha "$(PREVIEW_SOURCE_SHA)" --output-dir "$(PREVIEW_OUTPUT_DIR)"

# Stable Task-v1 entry point: bootstrap the small, pinned renderer dependency set.
.PHONY: build
build:
	python3 -m pip install --disable-pip-version-check -r requirements-preview.txt
	$(MAKE) preview-build

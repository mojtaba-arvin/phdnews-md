import json
import unittest
from pathlib import Path

from tools.migration.parse_graphql_templates import Parser, expand, parse_snapshot


ROOT = Path(__file__).resolve().parents[1]


def snapshot_file(path, query, blob=None):
    content = 'import { graphql } from "gatsby";\nexport const data = graphql' + chr(96) + query + chr(96) + ';\n'
    return {"path": path, "blob": blob or ("a" * 40), "content": content}


class GraphQLParserTests(unittest.TestCase):
    def test_alias_arguments_directives_inline_fragments_and_spreads(self):
        query = """
        query Example($id: ID!, $filter: [String!]!) {
          userAlias: user(id: $id) @include(if: true) {
            id
            ...UserFields
            ... on Admin { permissions }
          }
        }
        fragment UserFields on User { name }
        """
        definitions = Parser(query).document()
        operation = next(item for item in definitions if item["kind"] == "operation")
        fragment = next(item for item in definitions if item["kind"] == "fragment")
        fragments = {"UserFields": {**fragment, "source_file": "fragment.js", "source_blob_sha": "b" * 40}}
        fields, unresolved = expand(operation, fragments, set(), "query.js", "a" * 40)
        by_path = {field["response_path"]: field for field in fields}
        self.assertEqual(unresolved, [])
        self.assertEqual(set(by_path), {"userAlias", "userAlias.id", "userAlias.name", "userAlias.permissions"})
        self.assertEqual(by_path["userAlias"]["source_field_path"], "user")
        self.assertEqual(by_path["userAlias.name"]["source_field_path"], "user.name")
        self.assertEqual(by_path["userAlias"]["directives"][0]["name"], "include")
        self.assertEqual(by_path["userAlias.name"]["fragment_trace"][0]["name"], "UserFields")
        self.assertEqual(by_path["userAlias.name"]["source_file"], "fragment.js")
        self.assertEqual(by_path["userAlias.name"]["source_blob_sha"], "b" * 40)
        self.assertEqual(operation["variables"][0]["type"], "ID!")

    def test_comments_and_quoted_or_block_strings_are_not_tokenized_as_comments(self):
        query = '''
        # a comment before the operation
        query Example {
          item(label: "text # not a comment", description: """block
          # still part of the string
          text""")
        }
        '''
        operation = Parser(query).document()[0]
        field = operation["selections"][0]
        self.assertEqual(field["arguments"][0]["value"]["value"], '"text # not a comment"')
        self.assertEqual(field["arguments"][1]["value"]["kind"], "block_string")

    def test_identical_duplicate_fragments_are_reported_without_conflict(self):
        snapshot = {
            "source": {"repository": "p1458/phdnews", "commit": "1" * 40},
            "files": [
                snapshot_file("one.js", "query One { user { ...UserFields } } fragment UserFields on User { name }"),
                snapshot_file("two.js", "fragment UserFields on User { name }", "b" * 40),
            ],
        }
        result = parse_snapshot(snapshot)
        self.assertEqual(result["summary"]["duplicate_fragment_names"], 1)
        self.assertEqual(result["summary"]["conflicting_duplicate_fragment_names"], 0)
        self.assertTrue(result["duplicate_fragment_definitions"][0]["structurally_identical"])
        self.assertEqual(result["summary"]["unresolved_fragment_references"], 0)
        self.assertEqual(len(result["fragment_definitions"][0]["definitions"]), 2)

    def test_conflicting_duplicate_fragment_is_not_silently_selected(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [
                snapshot_file("one.js", "query One { user { ...UserFields } } fragment UserFields on User { name }"),
                snapshot_file("two.js", "fragment UserFields on User { email }", "b" * 40),
            ],
        }
        result = parse_snapshot(snapshot)
        self.assertEqual(result["summary"]["conflicting_duplicate_fragment_names"], 1)
        unresolved = result["documents"][0]["operations"][0]["unresolved_fragment_references"]
        self.assertEqual(unresolved[0]["kind"], "conflicting_fragment_definition")

    def test_fragment_cycles_are_reported(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [
                snapshot_file("cycle.js", "query Cycle { user { ...A } } fragment A on User { ...B } fragment B on User { ...A }"),
            ],
        }
        result = parse_snapshot(snapshot)
        unresolved = result["documents"][0]["operations"][0]["unresolved_fragment_references"]
        self.assertEqual(unresolved[0]["kind"], "fragment_cycle")

    def test_missing_fragment_is_reported(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [snapshot_file("missing.js", "query Missing { user { ...UnknownFields } }")],
        }
        result = parse_snapshot(snapshot)
        unresolved = result["documents"][0]["operations"][0]["unresolved_fragment_references"]
        self.assertEqual(unresolved[0]["kind"], "unresolved_fragment")

    def test_all_pinned_template_documents_parse_and_expand(self):
        source = json.loads((ROOT / "migration/snapshots/source/templates.json").read_text(encoding="utf-8"))
        result = parse_snapshot(source)
        summary = result["summary"]
        self.assertEqual(summary["documents_parsed"], 13)
        self.assertEqual(summary["operations_parsed"], 13)
        self.assertEqual(summary["unique_fragment_names"], 4)
        self.assertEqual(summary["fragment_definition_sites"], 6)
        self.assertEqual(summary["duplicate_fragment_names"], 2)
        self.assertEqual(summary["conflicting_duplicate_fragment_names"], 0)
        self.assertEqual(summary["unresolved_fragment_references"], 0)
        self.assertGreaterEqual(summary["unique_expanded_response_paths"], 600)
        self.assertEqual(result["source"]["commit"], "1f40bbc99331b82e53b96a21c5b09a392fe1a2d4")


    def test_object_value_field_order_is_preserved_for_duplicate_comparison(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [
                snapshot_file("one.js", "query One { user { ...FilterFields } } fragment FilterFields on User { posts(where: {a: 1, b: 2}) { id } }"),
                snapshot_file("two.js", "fragment FilterFields on User { posts(where: {b: 2, a: 1}) { id } }", "b" * 40),
            ],
        }
        result = parse_snapshot(snapshot)
        self.assertEqual(result["summary"]["conflicting_duplicate_fragment_names"], 1)

    def test_multiple_root_operations_in_one_file_are_reported(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [snapshot_file("two-queries.js", "query First { one } query Second { two }")],
        }
        result = parse_snapshot(snapshot)
        self.assertEqual(result["documents"][0]["document_errors"][0]["kind"], "multiple_root_operations")
        self.assertEqual(result["summary"]["documents_with_multiple_root_operations"], 1)

    def test_fragment_scope_is_global_across_source_files(self):
        snapshot = {
            "source": {"commit": "1" * 40},
            "files": [
                snapshot_file("shared.js", "fragment SharedFields on User { name }"),
                snapshot_file("page.js", "query Page { user { ...SharedFields } }", "b" * 40),
            ],
        }
        result = parse_snapshot(snapshot)
        fields = result["documents"][1]["operations"][0]["fields"]
        self.assertIn("user.name", [field["response_path"] for field in fields])
        name_field = next(field for field in fields if field["response_path"] == "user.name")
        self.assertEqual(name_field["source_file"], "shared.js")
        self.assertEqual(name_field["fragment_trace"][0]["definition_source_file"], "shared.js")

if __name__ == "__main__":
    unittest.main()

import unittest

from tools.migration.validate_graphql_path_inventory import compare


class GraphQLPathInventoryValidationTests(unittest.TestCase):
    def test_exact_path_set_matches_even_when_report_repeats_paths(self):
        ir = {
            "documents": [
                {"operations": [{"fields": [{"response_path": "post.title"}, {"response_path": "post.author"}]}]},
                {"operations": [{"fields": [{"response_path": "post.title"}]}]},
            ]
        }
        report = (
            "- response `post.title` <- source `title`\n"
            "- response `post.author` <- source `author`\n"
            "- response `post.title` <- source `title`\n"
        )
        matched, missing, unexpected, documents, operations, count = compare(ir, report)
        self.assertTrue(matched)
        self.assertEqual((missing, unexpected), ([], []))
        self.assertEqual((documents, operations, count), (2, 2, 2))

    def test_reports_missing_and_unexpected_paths(self):
        ir = {"documents": [{"operations": [{"fields": [{"response_path": "post.title"}, {"response_path": "post.slug"}]}]}]}
        report = "- response `post.title` <- source `title`\n- response `post.author` <- source `author`\n"
        matched, missing, unexpected, *_ = compare(ir, report)
        self.assertFalse(matched)
        self.assertEqual(missing, ["post.author"])
        self.assertEqual(unexpected, ["post.slug"])

    def test_rejects_inventory_without_response_paths(self):
        ir = {"documents": [{"operations": []}]}
        with self.assertRaises(ValueError):
            compare(ir, "# empty inventory")


if __name__ == "__main__":
    unittest.main()

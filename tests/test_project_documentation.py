from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ProjectDocumentationTests(unittest.TestCase):
    def test_readme_preserves_template_consumer_contract_and_phdnews_identity(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("PhDNews Markdown Database", readme)
        self.assertIn("renderer-independent", readme)
        self.assertIn("Use this template to create a repository with the managed baseline.", readme)
        self.assertIn("The standard Gateway path supports both Personal and Organization-owned destinations.", readme)
        self.assertIn("Applying requires destination Contents:write, Workflows:write, Issues:write, and Pull requests:write.", readme)
        self.assertIn("### Propose a shared baseline update", readme)

    def test_project_positioning_describes_phdnews_not_bootstrap(self):
        positioning = (ROOT / "docs" / "project-positioning.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("PhDNews Markdown Database", positioning)
        self.assertIn("renderer-independent", positioning)
        self.assertNotIn("GitHub Repository Bootstrap", positioning)

    def test_execution_specification_contains_canonical_sections(self):
        specification = (ROOT / "docs" / "EXECUTION-SPECIFICATION.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Status: DRAFT", specification)
        for heading in (
            "## 1. Executive Summary",
            "## 6. Functional Requirements",
            "## 11. Security, Privacy, and Regulatory Applicability",
            "## 16. Delivery Plan and Milestones",
            "## 23. Change History",
        ):
            with self.subTest(heading=heading):
                self.assertIn(heading, specification)

    def test_work_plan_records_exact_2026_12_27_snapshot(self):
        work_plan = (ROOT / "docs" / "phdnews" / "database-work-plan.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Current snapshot — 2026-12-27", work_plan)
        self.assertIn("09b9879232cd786f2d8bc7d374c44dfc0872a515", work_plan)
        self.assertIn("Issue #392", work_plan)
        self.assertIn("Issue #427", work_plan)


if __name__ == "__main__":
    unittest.main()

import unittest

from scripts import check_pages_host_robots as robots


class HostRootRobotsTests(unittest.TestCase):
    def test_missing_robots_policy_allows_crawlers_to_read_noindex(self):
        robots.validate_robots_text("", "/phdnews-md/")

    def test_rejects_wildcard_group_blocking_project_site(self):
        with self.assertRaisesRegex(robots.RobotsPolicyError, "blocks"):
            robots.validate_robots_text(
                "User-agent: *\nDisallow: /phdnews-md/\n",
                "/phdnews-md/",
            )

    def test_rejects_googlebot_specific_block_even_when_wildcard_allows(self):
        policy = (
            "User-agent: *\nAllow: /\n"
            "User-agent: Googlebot\nDisallow: /phdnews-md/\n"
        )
        with self.assertRaisesRegex(robots.RobotsPolicyError, "googlebot"):
            robots.validate_robots_text(policy, "/phdnews-md/")

    def test_more_specific_allow_rule_overrides_disallow(self):
        policy = "User-agent: *\nDisallow: /phdnews-md/\nAllow: /phdnews-md/previews/\n"
        robots.validate_robots_text(policy, "/phdnews-md/previews/pr-123/")

    def test_wildcard_and_end_anchor_are_interpreted(self):
        policy = "User-agent: *\nDisallow: /private$\n"
        robots.validate_robots_text(policy, "/phdnews-md/")


if __name__ == "__main__":
    unittest.main()

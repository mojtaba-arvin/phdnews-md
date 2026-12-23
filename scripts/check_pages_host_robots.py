#!/usr/bin/env python3
"""Verify host-root robots.txt does not prevent crawlers from seeing Pages noindex."""
from __future__ import annotations

import argparse
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit


class RobotsPolicyError(ValueError):
    pass


def matches(rule: str, path: str) -> bool:
    anchored = rule.endswith("$")
    pattern = rule[:-1] if anchored else rule
    pattern = "^" + re.escape(pattern).replace(r"\*", ".*")
    if anchored:
        pattern += "$"
    return re.match(pattern, path) is not None


def validate_robots_text(robots_text: str, project_path: str) -> None:
    groups = []
    group = {"agents": [], "rules": []}
    for raw in robots_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if group["rules"]:
                groups.append(group)
                group = {"agents": [], "rules": []}
            group["agents"].append(value.lower())
        elif key in {"allow", "disallow"} and group["agents"]:
            group["rules"].append((key, value))

    if group["agents"]:
        groups.append(group)

    agents = {"googlebot"}
    agents.update(agent for item in groups for agent in item["agents"] if agent != "*")
    agents.add("*")
    for agent in sorted(agents):
        exact = [item for item in groups if agent in item["agents"]]
        applicable = exact or [item for item in groups if "*" in item["agents"]]
        rules = [
            (len(rule.replace("*", "").replace("$", "")), directive == "allow")
            for item in applicable
            for directive, rule in item["rules"]
            if rule and matches(rule, project_path)
        ]
        if rules and not max(rules, key=lambda item: (item[0], item[1]))[1]:
            raise RobotsPolicyError(f"host-root robots.txt blocks {agent} from {project_path}")


def check_pages_host_robots(base_url: str, base_path: str) -> str:
    base = urlsplit(base_url)
    if base.scheme != "https" or not base.netloc:
        raise RobotsPolicyError("Pages base URL must be an HTTPS URL")
    normalized_path = "/" + base_path.strip("/") if base_path.strip("/") else ""
    project_path = normalized_path + "/" if normalized_path else "/"
    robots_url = f"{base.scheme}://{base.netloc}/robots.txt"
    try:
        with urllib.request.urlopen(robots_url, timeout=10) as response:
            robots_text = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        robots_text = ""
    validate_robots_text(robots_text, project_path)
    return project_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.environ.get("PAGES_BASE_URL", ""))
    parser.add_argument("--base-path", default=os.environ.get("PAGES_BASE_PATH", ""))
    args = parser.parse_args()
    try:
        project_path = check_pages_host_robots(args.base_url, args.base_path)
        print(f"Host-root robots.txt allows compliant crawlers to fetch {project_path} and observe noindex.")
        return 0
    except (RobotsPolicyError, OSError, urllib.error.URLError, UnicodeDecodeError) as exc:
        print(f"GitHub Pages host-root robots policy error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Renderer-neutral projection of canonical menu records into a safe navigation tree.

Visibility conditions use a mapping of context keys to required values. Internal
links remain typed references; this module never invents a route from a target ID.
"""
from __future__ import annotations

from collections import defaultdict


class NavigationRenderError(ValueError):
    pass


def render_menu(menu: dict, records: dict[str, dict], context: dict | None = None) -> dict:
    if menu.get("type") != "menu":
        raise NavigationRenderError("expected a canonical menu record")
    context = context or {}
    items = menu.get("items", [])
    by_id = {}
    children = defaultdict(list)
    for item in items:
        identity = item.get("id")
        if not isinstance(identity, str) or identity in by_id:
            raise NavigationRenderError(f"missing or duplicate menu item ID: {identity!r}")
        by_id[identity] = item
        children[item.get("parent_id")].append(item)
    for item in items:
        parent_id = item.get("parent_id")
        if parent_id and parent_id not in by_id:
            raise NavigationRenderError(f"missing parent menu item: {parent_id}")
        seen = {item["id"]}
        cursor = item
        while cursor.get("parent_id"):
            parent_id = cursor["parent_id"]
            if parent_id in seen:
                raise NavigationRenderError(f"cyclic menu hierarchy at {item['id']}")
            seen.add(parent_id)
            cursor = by_id[parent_id]

    def is_visible(item: dict) -> bool:
        visibility = item.get("visibility") or {}
        if visibility.get("state") == "commented_out" or visibility.get("active") is False:
            return False
        conditions = visibility.get("conditions") or {}
        if not isinstance(conditions, dict):
            raise NavigationRenderError(f"visibility.conditions must be an object: {item['id']}")
        return all(context.get(key) == expected for key, expected in conditions.items())

    def project(item: dict) -> dict | None:
        if not is_visible(item):
            return None
        legacy = item.get("legacy") or {}
        current_path = context.get("current_path")
        item_path = legacy.get("source_item_path")
        active_rule = legacy.get("active_match_rule")
        active = bool(
            isinstance(current_path, str) and isinstance(item_path, str) and item_path
            and active_rule == "exact_or_contains"
            and (current_path == item_path or item_path in current_path)
        )
        icon_id = item.get("icon_id")
        icon = records.get(icon_id) if icon_id else None
        icon_status = "none" if not icon_id else (
            "resolved" if icon and icon.get("type") == "icon" else "unresolved"
        )
        destination = item.get("destination")
        projected_destination = None
        destination_status = "none"
        if destination:
            kind = destination.get("kind")
            if kind == "internal":
                target_id = destination.get("target_id")
                target = records.get(target_id)
                resolved = bool(target and target.get("type") == destination.get("target_type"))
                projected_destination = {
                    "kind": "internal", "target_id": target_id,
                    "target_type": destination.get("target_type"),
                    "anchor": destination.get("anchor"), "resolved": resolved,
                }
                destination_status = "resolved" if resolved else "unresolved"
            elif kind == "external":
                url = destination.get("url", "")
                safe = url.startswith(("https://", "http://", "mailto:"))
                projected_destination = {"kind": "external", "url": url if safe else None, "resolved": safe}
                destination_status = "resolved" if safe else "unresolved"
            else:
                destination_status = "unresolved"
                projected_destination = {"kind": kind, "resolved": False}
        children_out = [
            child for child in (
                project(candidate)
                for candidate in sorted(children.get(item["id"], []), key=lambda x: (x.get("position", 0), x["id"]))
            ) if child is not None
        ]
        return {
            "id": item["id"], "label": item.get("label"),
            "position": item.get("position"), "active": active, "icon_id": icon_id,
            "icon_status": icon_status, "destination": projected_destination,
            "destination_status": destination_status,
            "action": item.get("action"), "children": children_out,
        }

    roots = sorted(children.get(None, []), key=lambda x: (x.get("position", 0), x["id"]))
    return {
        "menu_id": menu["id"], "location": menu.get("location"),
        "locale": menu.get("locale"),
        "items": [item for item in (project(root) for root in roots) if item is not None],
    }

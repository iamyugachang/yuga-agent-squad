"""Tests for how sync.py decides a property or a view needs changing. Run with `python3 -m unittest discover tests`."""
import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sync  # noqa: E402

PROPERTY = {"name": "Review mode", "type": "select", "description": "How much the requester takes part.",
            "options": ["Auto", "Standard", "Intensive"]}
VIEW = {"name": "Waiting on me", "scope": "my", "scope_variant": "assigned",
        "statuses": ["Spec Approval", "in_review", "blocked"], "view_mode": "list"}
KEYS = {"Spec Approval": "spec_approval", "In Review": "in_review", "Blocked": "blocked"}


def saved_property(**changes):
    """A property as `multica property list --output json` prints it."""
    current = {"id": "p1", "name": "Review mode", "type": "select", "description": "How much the requester takes part.",
               "icon": "", "config": {"options": [{"id": "o1", "name": "Auto", "color": "#6b7280"},
                                                  {"id": "o2", "name": "Standard", "color": ""},
                                                  {"id": "o3", "name": "Intensive", "color": ""}]},
               "archived": False}
    current.update(changes)
    return current


def saved_view(**changes):
    """A view as `multica view list --output json` prints it."""
    current = {"id": "v1", "name": "Waiting on me", "scope_type": "my", "scope_id": None, "scope_variant": "assigned",
               "visibility": "private", "definition_version": 1,
               "query": {"statusFilters": ["spec_approval", "in_review", "blocked"]}, "display": {"viewMode": "list"}}
    current.update(changes)
    return current


class PropertyDifferences(unittest.TestCase):
    def test_same_property_needs_nothing(self):
        self.assertEqual(sync.property_differences(PROPERTY, saved_property()), [])

    def test_description_and_options_are_compared(self):
        changed = saved_property(description="old", config={"options": [{"name": "Auto"}, {"name": "Standard"}]})
        self.assertEqual(sync.property_differences(PROPERTY, changed), ["description", "options"])

    def test_option_order_counts(self):
        reordered = saved_property(config={"options": [{"name": "Standard"}, {"name": "Auto"}, {"name": "Intensive"}]})
        self.assertEqual(sync.property_differences(PROPERTY, reordered), ["options"])


class ViewDifferences(unittest.TestCase):
    def test_same_view_needs_nothing_whatever_the_status_order(self):
        current = saved_view(query={"statusFilters": ["blocked", "spec_approval", "in_review"]},
                             display={"viewMode": "list", "cardProperties": []})
        self.assertEqual(sync.view_differences(VIEW, current, KEYS), [])

    def test_scope_variant_filters_and_layout_are_compared(self):
        current = saved_view(scope_variant="any", query={"statusFilters": ["in_review"], "priorityFilters": ["high"]},
                             display={"viewMode": "board"})
        self.assertEqual(sync.view_differences(VIEW, current, KEYS), ["scope variant", "filters", "layout"])


class AgentInstructions(unittest.TestCase):
    def test_every_agent_is_told_never_to_change_the_review_mode(self):
        cfg = sync.json.loads((sync.ROOT / "squad.json").read_text(encoding="utf-8"))
        created = {}

        def fake(*args):
            if args[:2] == ("agent", "create"):
                created[args[args.index("--name") + 1]] = args[args.index("--instructions") + 1]
                return {"id": args[args.index("--name") + 1]}
            return [{"id": "r1", "provider": "omp"}] if args[:2] == ("runtime", "list") else []

        original, sync.multica = sync.multica, fake
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                sync.Sync(True, "omp", None).agents(cfg["agents"], sync.read(cfg["protocol_file"]), {})
        finally:
            sync.multica = original
        self.assertEqual(sorted(created), sorted(a["name"] for a in cfg["agents"]))
        for name, instructions in created.items():
            with self.subTest(agent=name):
                self.assertIn("Never set or change the Review mode", instructions)


if __name__ == "__main__":
    unittest.main()

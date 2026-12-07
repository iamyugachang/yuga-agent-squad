"""The routes are written down in three places: the protocol's route table (what agents read), the eval
runner's route map (what it counts as on-route), and the Delivery workflow in squad.json with each step's
instructions (what sync.py pushes). These tests check that the three agree.
Run with `python3 -m unittest discover tests`."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))
import run  # noqa: E402

SQUAD = json.loads((ROOT / "squad.json").read_text(encoding="utf-8"))
STEPS = SQUAD["workflow"]["steps"]


def key(name):
    """Status key for a status name: `Spec Approval` -> `spec_approval`, `In Progress` -> `in_progress`."""
    return name.strip().lower().replace(" ", "_")


def name(step):
    return step["new_status"]["name"] if "new_status" in step else step["status"].replace("_", " ").title()


def protocol_routes():
    """Route -> statuses in order (as keys), from the table under `## Routes` in the protocol."""
    text = (ROOT / SQUAD["protocol_file"]).read_text(encoding="utf-8")
    section = text.split("## Routes", 1)[1].split("\n## ", 1)[0]
    routes = {}
    for line in section.splitlines():
        found = re.match(r"\|\s*`(\w+)`\s*\|[^|]*\|([^|]*)\|", line)
        if found:
            routes[found.group(1)] = [key(s) for s in found.group(2).split("→")]
    return routes


def forward_moves(statuses):
    return set(zip(statuses, statuses[1:]))


def named_moves(step):
    """Route -> statuses that a step's instructions send it to, read from lines like
    `- \\`bug\\` or \\`chore\\` → In Progress`: the routes named left of the arrow, the last status named right of it."""
    names = sorted((name(s) for s in STEPS), key=len, reverse=True)
    status = re.compile("|".join(re.escape(n) for n in names))
    moves = {}
    for line in (ROOT / step["instructions_file"]).read_text(encoding="utf-8").splitlines():
        if "→" not in line:
            continue
        left, right = line.split("→", 1)
        targets = status.findall(right)
        for route in re.findall(r"`(\w+)`", left):
            if targets and route in ROUTES:
                moves.setdefault(route, set()).add(key(targets[-1]))
    return moves


ROUTES = protocol_routes()


class RouteTable(unittest.TestCase):
    def test_protocol_lists_the_six_routes_each_through_the_spec_gate(self):
        self.assertEqual(sorted(ROUTES), ["bug", "chore", "feature", "investigation", "operation", "refactor"])
        for route, statuses in ROUTES.items():
            with self.subTest(route=route):
                self.assertEqual(statuses[:3], ["todo", "spec", "spec_approval"])

    def test_runner_allows_each_routes_moves_and_otherwise_only_moves_back(self):
        self.assertEqual(sorted(run.ROUTES), sorted(ROUTES))
        for route, statuses in ROUTES.items():
            with self.subTest(route=route):
                self.assertLessEqual(forward_moves(statuses), run.ROUTES[route])
                for frm, to in run.ROUTES[route] - forward_moves(statuses):
                    self.assertLess(statuses.index(to), statuses.index(frm), f"{frm} → {to}")


class Workflow(unittest.TestCase):
    def step(self, status):
        return next(s for s in STEPS if key(name(s)) == status)

    def test_every_status_of_every_route_is_a_workflow_step(self):
        keys = {key(name(s)) for s in STEPS}
        for route, statuses in ROUTES.items():
            with self.subTest(route=route):
                self.assertLessEqual(set(statuses), keys)

    def test_a_step_that_every_route_leaves_the_same_way_names_that_status_as_next(self):
        for step in STEPS:
            status = key(name(step))
            nexts = {to for statuses in ROUTES.values() for frm, to in forward_moves(statuses) if frm == status}
            if len(nexts) == 1:
                with self.subTest(step=status):
                    self.assertEqual(key(step.get("next", "")), nexts.pop())

    def test_steps_that_route_by_route_name_each_routes_next_status(self):
        """A step whose instructions send tickets on by route must cover every route that passes through it,
        each to the route's next status. The Spec step is checked separately below."""
        checked = []
        for step in STEPS:
            status = key(name(step))
            moves = named_moves(step) if "instructions_file" in step else {}
            if not moves or status == "spec":
                continue
            checked.append(status)
            for route, statuses in ROUTES.items():
                with self.subTest(step=status, route=route):
                    want = {to for frm, to in forward_moves(statuses) if frm == status}
                    self.assertEqual(moves.get(route, set()), want)
        self.assertIn("todo", checked)
        self.assertIn("spec_approval", checked)
        self.assertIn("review", checked)
        self.assertIn("in_progress", checked)

    def test_spec_step_names_where_each_route_goes_after_an_auto_pass_and_operation_never_auto_passes(self):
        """On an auto-pass the Product Owner moves the ticket through Spec Approval to the route's next status.
        An operation's Spec Approval is the runbook gate: only the requester moves it on."""
        moves = named_moves(self.step("spec"))
        for route, statuses in ROUTES.items():
            with self.subTest(route=route):
                want = None if route == "operation" else {statuses[statuses.index("spec_approval") + 1]}
                self.assertEqual(moves.get(route), want)


if __name__ == "__main__":
    unittest.main()

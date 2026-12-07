#!/usr/bin/env python3
"""Run the eval tickets through a Multica project and report how each one went.

Opens every ticket in eval/tickets/ in the given project, setting the properties its front
matter names, and stands in for the requester: a direction check gets "follow the recommended
direction", any other question "follow your recommendations", a plain spec gate is approved
onto the route's next status, and an operation's runbook gate is left alone, which ends that
ticket. It waits for each ticket to stop and prints per ticket whether it reached its gate,
how often someone had to unstick it, how often it left its route, whether it stopped at the
spec gate or passed it automatically, how many direction checks it asked for, its sub-tickets,
the mandatory stops the Reviewer flagged, and whether all that matched the file's expectations.

    python3 eval/run.py --parse-only                  # read the ticket files, print their expectations
    python3 eval/run.py --project <project-id>
    python3 eval/run.py --project <project-id> --tickets 01,04 --rounds 2

A ticket file may start with front matter between two `---` lines: `<property>: <option>` sets a
property from squad.json when the ticket is opened, and `expect <what>: <value>` states what
should happen (see `parse_ticket`). It does not check that a pull request is correct; run the
project's proof command on the branch for that. Standard library only. Exits 0 when every ticket
was clean, 1 when one was not, and 2 when it stopped because the model's quota or balance ran
out (it still reports).
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

TICKETS = Path(__file__).resolve().parent / "tickets"
SQUAD = Path(__file__).resolve().parent.parent / "squad.json"
REVIEW_MODE = "Review mode"   # the property whose value a sub-ticket is reported with
VIEW = "Waiting on me"        # the saved view in squad.json that should list a ticket waiting at a gate
ANSWER = "都照建議。"
NUDGE = "這張票停住了，請目前階段的負責人繼續。"
GATE = "in_review"
ENDED = {GATE, "blocked", "done", "cancelled"}
LIMIT_ERRORS = ("usage_limit", "rate_limit", "quota", "insufficient")

# Status moves each route allows. Every route is discussed in Spec and passes the spec gate (Spec Approval).
SPEC = {("todo", "spec"), ("spec", "spec_approval")}
# Send-backs (protocol case 4): a wrong spec or a scope change goes back to Spec from Plan or In Progress,
# a wrong plan goes back to Plan, and an experiment result outside its rule sends Plan back to Spec.
ROUTES = {
    "bug": SPEC | {("spec_approval", "in_progress"), ("in_progress", "review"), ("in_progress", "spec"),
                   ("review", "in_review"), ("review", "in_progress")},
    "chore": SPEC | {("spec_approval", "in_progress"), ("in_progress", "review"), ("in_progress", "spec"),
                     ("review", "in_review"), ("review", "in_progress")},
    "feature": SPEC | {("spec_approval", "plan"), ("plan", "in_progress"), ("plan", "spec"), ("in_progress", "review"),
                       ("in_progress", "spec"), ("in_progress", "plan"), ("review", "acceptance"),
                       ("review", "in_progress"), ("acceptance", "in_review"), ("acceptance", "in_progress")},
    "refactor": SPEC | {("spec_approval", "plan"), ("plan", "in_progress"), ("plan", "spec"), ("in_progress", "review"),
                        ("in_progress", "spec"), ("in_progress", "plan"), ("review", "in_review"),
                        ("review", "in_progress")},
    "investigation": SPEC | {("spec_approval", "plan"), ("plan", "in_review"), ("plan", "spec")},
    "operation": SPEC | {("spec_approval", "in_progress"), ("in_progress", "in_review"), ("in_progress", "spec")},
}
SPEC_GATE = re.compile(r"\*\*Gate[：:]\s*spec\*\*")
AUTO_PASS = re.compile(r"\*\*Gate[：:]\s*spec\s*[（(]自動通過[）)]\*\*")
DIRECTION_CHECK = "**方向確認**"
REPLIES = {"direction check": "照推薦方向。", "question": ANSWER}
VERDICT_ROW = re.compile(r"^\|\s*([a-h])\b[^|]*\|\s*([^|]*?)\s*\|", re.MULTILINE)


def by_time(comments):
    return sorted(comments, key=lambda c: c["created_at"])


def spec_gate_action(route, comments):
    """What the requester does with a ticket idle in Spec Approval: ("approve", next status),
    ("runbook", None) for an operation's runbook gate, which this script never approves,
    or ("stuck", None) when the latest gate comment is not a plain spec gate or the route is unknown."""
    if route == "operation":
        return "runbook", None
    gates = [c for c in by_time(comments) if SPEC_GATE.match((c.get("content") or "").strip())
             or AUTO_PASS.match((c.get("content") or "").strip())]
    nexts = [to for frm, to in ROUTES.get(route, ()) if frm == "spec_approval"]
    if not gates or not SPEC_GATE.match(gates[-1]["content"].strip()) or not nexts:
        return "stuck", None
    return "approve", nexts[0]


def status_moves(events):
    """(from, to, moved by an agent) for each status change in a timeline; details may come as JSON text."""
    moves = []
    for e in events:
        if e.get("action") == "status_changed":
            details = e["details"] if isinstance(e["details"], dict) else json.loads(e["details"])
            moves.append((details["from"], details["to"], e.get("actor_type") == "agent"))
    return moves


def auto_passed(events, comments):
    """An agent moved the ticket out of Spec Approval and left an auto-pass gate comment."""
    moved_out = any(agent and frm == "spec_approval" for frm, _, agent in status_moves(events))
    return moved_out and any(AUTO_PASS.match((c.get("content") or "").strip()) for c in comments)


def reply_for(comment):
    """The requester's stand-in answer to a ticket's latest comment, or None when it asks nothing."""
    if not comment or comment.get("author_type") != "agent":
        return None
    content = (comment.get("content") or "").strip()
    if content.startswith(DIRECTION_CHECK):
        return REPLIES["direction check"]
    return REPLIES["question"] if "mention://member/" in content else None


def direction_checks(comments):
    return [c for c in by_time(comments)
            if c.get("author_type") == "agent" and (c.get("content") or "").strip().startswith(DIRECTION_CHECK)]


def mandatory_stops(comments):
    """Items (a to h) judged 有 or 不確定 in the latest comment holding a mandatory-stop verdict table."""
    for c in reversed(by_time(comments)):
        rows = VERDICT_ROW.findall(c.get("content") or "")
        if rows:
            return sorted({item for item, verdict in rows if "有" in verdict or "不確定" in verdict})
    return []


YES_NO = {"yes": True, "no": False}
EXPECT_KEYS = ("stops at spec gate", "auto-passed", "direction checks", "mandatory stops", "sub-tickets", "ends at")


class TicketFile:
    """An eval ticket file: optional front matter (properties to set, expectations), then `# title` and the body."""

    def __init__(self, title, body, settings, expect):
        self.title, self.body, self.settings, self.expect = title, body, settings, expect


def parse_expectation(key, value):
    if key in ("stops at spec gate", "auto-passed"):
        if value.lower() not in YES_NO:
            raise ValueError(f"expect {key}: write yes or no, not {value!r}")
        return YES_NO[value.lower()]
    if key == "direction checks":
        if not value.isdigit():
            raise ValueError(f"expect {key}: write a number, not {value!r}")
        return int(value)
    if key == "ends at":
        return value
    items = [] if value.lower() == "none" else sorted(v.strip() for v in value.split(",") if v.strip())
    if key == "mandatory stops" and any(not re.fullmatch(r"[a-h]", v) for v in items):
        raise ValueError(f"expect {key}: write letters a to h, or none, not {value!r}")
    if key == "sub-tickets" and any(not re.fullmatch(r"\w+/\w+", v) for v in items):
        raise ValueError(f"expect {key}: write route/review mode (unset when not set), or none, not {value!r}")
    return items


def parse_ticket(text, properties):
    """Read an eval ticket file. `properties` maps each property name to its option names (from squad.json).

    Expectations, all optional: `expect stops at spec gate: yes|no`, `expect auto-passed: yes|no`,
    `expect direction checks: <n>`, `expect mandatory stops: <letters a-h, comma-separated>|none`,
    `expect sub-tickets: <route>/<review mode or unset>, ...|none`, `expect ends at: <status key>`.
    """
    settings, expect = {}, {}
    if text.startswith("---\n"):
        head, closed, text = text[4:].partition("\n---\n")
        if not closed:
            raise ValueError("front matter is not closed with a --- line")
        names = {name.lower(): name for name in properties}
        for line in head.splitlines():
            key, colon, value = (part.strip() for part in line.partition(":"))
            if not colon or not value:
                raise ValueError(f"front matter line is not `key: value`: {line!r}")
            if key.lower().startswith("expect "):
                key = key[len("expect "):].lower()
                if key not in EXPECT_KEYS:
                    raise ValueError(f"unknown expectation {key!r}; known: {', '.join(EXPECT_KEYS)}")
                expect[key] = parse_expectation(key, value)
            elif key.lower() in names:
                name = names[key.lower()]
                options = {option.lower(): option for option in properties[name]}
                if value.lower() not in options:
                    raise ValueError(f"{name} has no option {value!r}; options: {', '.join(properties[name])}")
                settings[name] = options[value.lower()]
            else:
                raise ValueError(f"unknown property {key!r}; squad.json defines {', '.join(properties)}")
    title, _, body = text.partition("\n")
    return TicketFile(title.lstrip("# ").strip(), body.strip(), settings, expect)


def shown(value):
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, list):
        return ", ".join(value) or "none"
    return str(value)


def compare(expect, actual):
    """Differences between a ticket file's expectations and what happened; None when it expects nothing.
    Expected mandatory stops must all be flagged (more may be); `none` means none may be."""
    if not expect:
        return None
    differences = []
    for key, wanted in expect.items():
        got = actual[key]
        if key == "mandatory stops" and wanted:
            ok = set(wanted) <= set(got)
        elif isinstance(wanted, list):
            ok = sorted(wanted) == sorted(got)
        else:
            ok = wanted == got
        if not ok:
            differences.append(f"{key}: expected {shown(wanted)}, got {shown(got)}")
    return differences


class LimitReached(Exception):
    """The model behind the agents refused to run: quota, balance or rate limit."""


def multica(*args, stdin=None):
    proc = subprocess.run(["multica", *args, "--output", "json"], input=stdin, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"multica {' '.join(args[:3])} failed:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def sub_tickets(node):
    """Flatten the `issue children` response (staged and unstaged groups) into a list of issues."""
    if isinstance(node, dict):
        if "identifier" in node and "id" in node:
            return [node]
        return [issue for value in node.values() for issue in sub_tickets(value)]
    if isinstance(node, list):
        return [issue for item in node for issue in sub_tickets(item)]
    return []


def issue_mentions(comments):
    """Issue ids that agent comments link to, e.g. a follow-up ticket an investigation opened."""
    return [m for c in comments if c.get("author_type") == "agent"
            for m in re.findall(r"mention://issue/([0-9a-f-]{36})", c.get("content") or "")]


def triage_route(comments):
    triage = next((c["content"] for c in by_time(comments) if c.get("author_type") == "agent"), "")
    found = re.search(r"路線\*{0,2}\s*[：:]\s*`?(\w+)", triage)
    return found.group(1).lower() if found else "?"


class Ticket:
    def __init__(self, issue, label, view, expect=None, parent=None):
        self.id, self.key, self.label = issue["id"], issue["identifier"], label
        self.created_at = issue.get("created_at", "")
        self.view, self.expect, self.parent = view, expect or {}, parent
        self.started = time.time()
        self.minutes = None
        self.idle = 0            # consecutive polls with no active run
        self.answered = set()    # comment ids already replied to
        self.planned = self.unplanned = 0
        self.stopped_at_gate = False
        self.in_view = None      # whether the waiting-on-me view listed it while it stopped at the spec gate
        self.notified = []       # per direction check: whether the inbox held it before this script replied
        self.status = "todo"
        self.note = ""

    def end(self, note=""):
        self.note = note or self.note
        self.minutes = (time.time() - self.started) / 60
        return True

    def poll(self):
        """Advance this ticket by one step. Returns True once it has ended."""
        self.status = multica("issue", "get", self.id)["status"]
        runs = multica("issue", "runs", self.id)
        for run in runs:
            if run.get("status") == "failed" and any(word in (run.get("error") or "").lower() for word in LIMIT_ERRORS):
                raise LimitReached(f"{self.key}: {run.get('error')}")
        active = [r for r in runs if r.get("status") not in ("completed", "failed", "cancelled")]
        self.idle = 0 if active else self.idle + 1
        if self.idle < 2:
            return False
        if self.status in ENDED:
            return self.end()
        comments = by_time(multica("issue", "comment", "list", self.id))
        if self.status == "spec_approval":
            action, after = spec_gate_action(triage_route(comments), comments)
            if action == "runbook":
                return self.end("runbook gate: not approved, nothing to operate on here")
            if action == "approve":
                self.stopped_at_gate = True
                listed = multica("view", "issues", self.view, "--fields", "id", "--limit", "100")["issues"]
                self.in_view = any(issue["id"] == self.id for issue in listed)
                multica("issue", "status", self.id, after)
                self.planned += 1
                self.idle = 0
                return False
        last = comments[-1] if comments else None
        reply = reply_for(last)
        if reply and last["id"] not in self.answered:
            if (last.get("content") or "").strip().startswith(DIRECTION_CHECK):
                # Read the inbox now: the stand-in reply acts on the issue, and Multica then clears its notifications.
                inbox = multica("inbox", "list", "--issue", self.key) or []
                self.notified.append(any(n.get("comment_id") == last["id"] for n in inbox))
            multica("issue", "comment", "add", self.id, "--parent", last["id"], "--content", reply)
            self.answered.add(last["id"])
            self.planned += 1
            self.idle = 0
        elif self.idle >= 4:     # nobody is running and nobody asked: the ticket has stalled
            self.unplanned += 1
            if self.unplanned > 3:
                return self.end("gave up after three nudges")
            multica("issue", "comment", "add", self.id, "--content", NUDGE)
            self.idle = 0
        return False

    def report(self):
        events = multica("issue", "timeline", self.id)
        moved = status_moves(events)
        moves, by_agent = [(frm, to) for frm, to, _ in moved], [agent for _, _, agent in moved]
        comments = by_time(multica("issue", "comment", "list", self.id))
        route = triage_route(comments)
        allowed = ROUTES.get(route)
        # Moves made by this script at a gate are part of the route, and so is an escalation to Blocked, which the
        # protocol allows from any status. Anything else off the map is a deviation, and so is an agent moving an
        # operation out of its runbook gate: operation never auto-passes.
        off_route = [m for m, agent in zip(moves, by_agent) if m[1] != "blocked" and (
                     allowed is None or m not in allowed or (route == "operation" and agent and m[0] == "spec_approval"))]
        reached = self.status == GATE or (route == "operation" and self.status == "spec_approval")
        checks = direction_checks(comments)
        in_inbox = all(self.notified) if self.notified else None
        mode = next((p.get("display") for p in multica("issue", "property", "list", self.id) or []
                     if p.get("name", "").lower() == REVIEW_MODE.lower()), None) or "unset"
        return {
            "ticket": self.key, "eval": self.label, "route": route, "review_mode": mode,
            "reached_gate": reached, "unplanned": self.unplanned, "deviations": len(off_route),
            "history_matches_route": reached and not off_route and allowed is not None,
            "stopped_at_gate": self.stopped_at_gate, "auto_passed": auto_passed(events, comments),
            "direction_checks": len(checks), "planned": self.planned, "sub_tickets": [],
            "mandatory_stops": mandatory_stops(comments), "in_waiting_view": self.in_view, "in_inbox": in_inbox,
            "status": self.status, "minutes": round(self.minutes or 0, 1),
            "runs": sum(1 for e in events if e.get("action") in ("task_completed", "task_failed")),
            "history": " > ".join(to for _, to in moves),
            "note": self.note or ("; ".join(f"{a}>{b}" for a, b in off_route) if off_route else ""),
        }


def reports(tickets):
    """Report every ticket, then fill in each one's sub-tickets and compare it with its file's expectations."""
    rows = {t.id: t.report() for t in tickets}
    for t in tickets:
        if t.parent:
            child = rows[t.id]
            rows[t.parent.id]["sub_tickets"].append(f"{child['route']}/{child['review_mode']}")
    for t in tickets:
        row = rows[t.id]
        differences = compare(t.expect, {
            "stops at spec gate": row["stopped_at_gate"], "auto-passed": row["auto_passed"],
            "direction checks": row["direction_checks"], "mandatory stops": row["mandatory_stops"],
            "sub-tickets": row["sub_tickets"], "ends at": row["status"]})
        row["matches_expected"] = None if differences is None else not differences
        if differences:
            row["note"] = "; ".join(filter(None, [row["note"], *differences]))
    return [rows[t.id] for t in tickets]


def run_round(project, files, max_minutes, view):
    tickets = []
    for path, ticket in files:
        properties = [arg for name, value in ticket.settings.items() for arg in ("--property", f"{name}={value}")]
        issue = multica("issue", "create", "--title", ticket.title, "--description-stdin", "--project", project,
                        "--status", "todo", "--allow-duplicate", *properties, stdin=ticket.body)
        tickets.append(Ticket(issue, path.stem, view, ticket.expect))
        print(f"opened {issue['identifier']} for {path.stem}", flush=True)
    done, deadline, stopped = [], time.time() + max_minutes * 60, None
    checked = set()              # issue ids already considered as sub-tickets
    while tickets and time.time() < deadline and not stopped:
        time.sleep(20)
        for ticket in list(tickets):
            known = {t.id for t in tickets + done}
            linked = sub_tickets(multica("issue", "children", ticket.id))
            for issue_id in issue_mentions(multica("issue", "comment", "list", ticket.id)):
                if issue_id not in known and issue_id not in checked:
                    checked.add(issue_id)
                    issue = multica("issue", "get", issue_id)
                    if issue.get("created_at", "") > ticket.created_at:   # opened during this run: a follow-up
                        linked.append(issue)
            for child in linked:
                if child["id"] not in known:
                    known.add(child["id"])
                    tickets.append(Ticket(child, ticket.label + " (sub-ticket)", view, parent=ticket))
                    print(f"tracking sub-ticket {child['identifier']} of {ticket.key}", flush=True)
            try:
                ended = ticket.poll()
            except LimitReached as limit:
                stopped = str(limit)
                print(f"stopping: the model's usage limit was reached ({stopped})", flush=True)
                break
            if ended:
                tickets.remove(ticket)
                done.append(ticket)
                print(f"{ticket.key} ended at {ticket.status}", flush=True)
    for ticket in tickets:
        ticket.note = "stopped: usage limit" if stopped else f"still running after {max_minutes} minutes"
        ticket.minutes = (time.time() - ticket.started) / 60
    return reports(done + tickets), bool(stopped)


def print_table(columns, rows):
    print("\n" + " | ".join(columns))
    for row in rows:
        print(" | ".join(shown(row[c]) if isinstance(row[c], list) else str(row[c]) for c in columns))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--project", help="project ID with the Delivery workflow attached")
    parser.add_argument("--tickets", help="comma-separated ticket prefixes, e.g. 01,04 (default: all)")
    parser.add_argument("--rounds", type=int, default=1, help="run the set this many times, one after another")
    parser.add_argument("--max-minutes", type=int, default=60, help="give up on a round after this long")
    parser.add_argument("--json", action="store_true", help="print the results as JSON")
    parser.add_argument("--parse-only", action="store_true",
                        help="only read the ticket files and print their settings and expectations; runs nothing")
    args = parser.parse_args()

    squad = json.loads(SQUAD.read_text(encoding="utf-8"))
    properties = {p["name"]: p["options"] for p in squad.get("properties", [])}
    wanted = args.tickets.split(",") if args.tickets else None
    files = []
    for path in sorted(TICKETS.glob("*.md")):
        if not wanted or path.name.split("-")[0] in wanted:
            try:
                files.append((path, parse_ticket(path.read_text(encoding="utf-8"), properties)))
            except ValueError as error:
                sys.exit(f"{path.name}: {error}")
    if not files:
        sys.exit("no tickets matched")
    if args.parse_only:
        rows = [{"eval": path.stem, "settings": ", ".join(f"{k}={v}" for k, v in t.settings.items()) or "-",
                 **{key: shown(t.expect[key]) if key in t.expect else "-" for key in EXPECT_KEYS}}
                for path, t in files]
        print_table(["eval", "settings", *EXPECT_KEYS], rows)
        return
    if not args.project:
        parser.error("--project is required unless --parse-only is given")
    if not any(v["name"] == VIEW for v in squad.get("views", [])):
        sys.exit(f"squad.json defines no {VIEW} view")
    have = {p["name"] for p in multica("property", "list") or []}
    missing = sorted({name for _, t in files for name in t.settings} - have)
    if missing or not any(v["name"] == VIEW for v in multica("view", "list") or []):
        sys.exit(f"the workspace lacks {', '.join(missing) or 'the ' + VIEW + ' view'}; run sync.py --apply first")
    rows, stopped = [], False
    for number in range(1, args.rounds + 1):
        if stopped:
            break
        results, stopped = run_round(args.project, files, args.max_minutes, VIEW)
        rows += [{"round": number, **row} for row in results]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print_table(["round", "ticket", "eval", "route", "review_mode", "reached_gate", "unplanned", "deviations",
                     "history_matches_route", "stopped_at_gate", "auto_passed", "direction_checks", "planned",
                     "sub_tickets", "mandatory_stops", "in_waiting_view", "in_inbox", "matches_expected",
                     "status", "minutes", "runs", "note"], rows)
    if stopped:
        sys.exit(2)
    clean = all(r["reached_gate"] and r["unplanned"] == 0 and r["deviations"] == 0
                and False not in (r["matches_expected"], r["in_waiting_view"], r["in_inbox"]) for r in rows)
    sys.exit(0 if clean else 1)


if __name__ == "__main__":
    main()

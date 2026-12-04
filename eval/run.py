#!/usr/bin/env python3
"""Run the eval tickets through a Multica project and report how each one went.

Opens every ticket in eval/tickets/ in the given project, stands in for the requester
(answers questions with "follow your recommendations", approves the spec gate), waits for
each ticket to stop, and prints four numbers per ticket: whether it reached the pull
request gate, how often someone had to unstick it, how often it left its route, and
whether its status history matched the route.

    python3 eval/run.py --project <project-id>
    python3 eval/run.py --project <project-id> --tickets 01,04 --rounds 2

It does not check that a pull request is correct; run the project's proof command on the
branch for that. Standard library only. Exits 0 when every ticket was clean, 1 when one was
not, and 2 when it stopped because the model's quota or balance ran out (it still reports).
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

TICKETS = Path(__file__).resolve().parent / "tickets"
ANSWER = "都照建議。"
NUDGE = "這張票停住了，請目前階段的負責人繼續。"
GATE = "in_review"
ENDED = {GATE, "blocked", "done", "cancelled"}
LIMIT_ERRORS = ("usage_limit", "rate_limit", "quota", "insufficient")

# Status moves each route allows. A ticket with missing fields may pass through spec first.
ROUTES = {
    "bug": {("todo", "in_progress"), ("todo", "spec"), ("spec", "in_progress"), ("in_progress", "review"),
            ("review", "in_review"), ("review", "in_progress")},
    "refactor": {("todo", "plan"), ("todo", "spec"), ("spec", "plan"), ("plan", "in_progress"),
                 ("in_progress", "review"), ("in_progress", "plan"), ("review", "in_review"), ("review", "in_progress")},
    "investigation": {("todo", "plan"), ("todo", "spec"), ("spec", "plan"), ("plan", "in_review")},
    "feature": {("todo", "spec"), ("spec", "spec_approval"), ("spec_approval", "plan"), ("plan", "in_progress"),
                ("in_progress", "review"), ("in_progress", "spec"), ("review", "acceptance"), ("review", "in_progress"),
                ("acceptance", "in_review"), ("acceptance", "in_progress")},
}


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


class Ticket:
    def __init__(self, issue, label):
        self.id, self.key, self.label = issue["id"], issue["identifier"], label
        self.started = time.time()
        self.minutes = None
        self.idle = 0            # consecutive polls with no active run
        self.answered = set()    # comment ids already replied to
        self.planned = self.unplanned = 0
        self.status = "todo"
        self.note = ""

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
            self.minutes = (time.time() - self.started) / 60
            return True
        if self.status == "spec_approval":
            multica("issue", "status", self.id, "plan")
            self.planned += 1
            self.idle = 0
            return False
        comments = sorted(multica("issue", "comment", "list", self.id), key=lambda c: c["created_at"])
        last = comments[-1] if comments else None
        asking = last and last.get("author_type") == "agent" and "mention://member/" in (last.get("content") or "")
        if asking and last["id"] not in self.answered:
            multica("issue", "comment", "add", self.id, "--parent", last["id"], "--content", ANSWER)
            self.answered.add(last["id"])
            self.planned += 1
            self.idle = 0
        elif self.idle >= 4:     # nobody is running and nobody asked: the ticket has stalled
            self.unplanned += 1
            if self.unplanned > 3:
                self.note = "gave up after three nudges"
                self.minutes = (time.time() - self.started) / 60
                return True
            multica("issue", "comment", "add", self.id, "--content", NUDGE)
            self.idle = 0
        return False

    def report(self):
        events = multica("issue", "timeline", self.id)
        moves = []
        for event in events:
            if event.get("action") == "status_changed":
                details = event["details"] if isinstance(event["details"], dict) else json.loads(event["details"])
                moves.append((details["from"], details["to"]))
        triage = next((c["content"] for c in sorted(multica("issue", "comment", "list", self.id), key=lambda c: c["created_at"])
                       if c.get("author_type") == "agent"), "")
        found = re.search(r"路線\*{0,2}\s*[：:]\s*`?(\w+)", triage)
        route = found.group(1).lower() if found else "?"
        allowed = ROUTES.get(route)
        # Moves made by this script at a gate are part of the route; anything else off the map is a deviation.
        off_route = [m for m in moves if allowed is None or m not in allowed]
        reached = self.status == GATE
        return {
            "ticket": self.key, "eval": self.label, "route": route,
            "reached_gate": reached, "unplanned": self.unplanned, "deviations": len(off_route),
            "history_matches_route": reached and not off_route and allowed is not None,
            "planned": self.planned, "minutes": round(self.minutes or 0, 1),
            "runs": sum(1 for e in events if e.get("action") in ("task_completed", "task_failed")),
            "history": " > ".join(to for _, to in moves),
            "note": self.note or ("; ".join(f"{a}>{b}" for a, b in off_route) if off_route else ""),
        }


def run_round(project, files, max_minutes):
    tickets = []
    for path in files:
        title, _, body = path.read_text(encoding="utf-8").partition("\n")
        issue = multica("issue", "create", "--title", title.lstrip("# ").strip(), "--description-stdin", "--project", project,
                        "--status", "todo", "--allow-duplicate", stdin=body.strip())
        tickets.append(Ticket(issue, path.stem))
        print(f"opened {issue['identifier']} for {path.stem}", flush=True)
    done, deadline, stopped = [], time.time() + max_minutes * 60, None
    while tickets and time.time() < deadline and not stopped:
        time.sleep(20)
        for ticket in list(tickets):
            children = sub_tickets(multica("issue", "children", ticket.id))
            known = {t.id for t in tickets + done}
            for child in children:
                if child["id"] not in known:
                    tickets.append(Ticket(child, ticket.label + " (sub-ticket)"))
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
    return [t.report() for t in done + tickets], bool(stopped)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--project", required=True, help="project ID with the Delivery workflow attached")
    parser.add_argument("--tickets", help="comma-separated ticket prefixes, e.g. 01,04 (default: all)")
    parser.add_argument("--rounds", type=int, default=1, help="run the set this many times, one after another")
    parser.add_argument("--max-minutes", type=int, default=60, help="give up on a round after this long")
    parser.add_argument("--json", action="store_true", help="print the results as JSON")
    args = parser.parse_args()

    wanted = args.tickets.split(",") if args.tickets else None
    files = [p for p in sorted(TICKETS.glob("*.md")) if not wanted or p.name.split("-")[0] in wanted]
    if not files:
        sys.exit("no tickets matched")
    rows, stopped = [], False
    for number in range(1, args.rounds + 1):
        if stopped:
            break
        results, stopped = run_round(args.project, files, args.max_minutes)
        rows += [{"round": number, **row} for row in results]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        columns = ["round", "ticket", "eval", "route", "reached_gate", "unplanned", "deviations",
                   "history_matches_route", "planned", "minutes", "runs", "note"]
        print("\n" + " | ".join(columns))
        for row in rows:
            print(" | ".join(str(row[c]) for c in columns))
    if stopped:
        sys.exit(2)
    clean = all(r["reached_gate"] and r["unplanned"] == 0 and r["deviations"] == 0 for r in rows)
    sys.exit(0 if clean else 1)


if __name__ == "__main__":
    main()

"""Tests for the pure parts of eval/run.py. Run with `python3 -m unittest discover tests`."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
import run  # noqa: E402

PROPERTIES = {"Review mode": ["Auto", "Standard", "Intensive"], "Discussion depth": ["Low", "Medium", "High"]}


class ParseTicket(unittest.TestCase):
    def test_plain_ticket_has_title_body_and_nothing_else(self):
        ticket = run.parse_ticket("# 標題\n\n內文第一行\n內文第二行\n", PROPERTIES)
        self.assertEqual(ticket.title, "標題")
        self.assertEqual(ticket.body, "內文第一行\n內文第二行")
        self.assertEqual(ticket.settings, {})
        self.assertEqual(ticket.expect, {})

    def test_front_matter_gives_settings_and_expectations(self):
        text = ("---\n"
                "Review mode: Auto\n"
                "expect stops at spec gate: no\n"
                "expect auto-passed: yes\n"
                "expect direction checks: 0\n"
                "expect mandatory stops: none\n"
                "expect sub-tickets: operation/unset, bug/Standard\n"
                "expect ends at: in_review\n"
                "---\n"
                "# 標題\n\n內文\n")
        ticket = run.parse_ticket(text, PROPERTIES)
        self.assertEqual(ticket.title, "標題")
        self.assertEqual(ticket.body, "內文")
        self.assertEqual(ticket.settings, {"Review mode": "Auto"})
        self.assertEqual(ticket.expect, {
            "stops at spec gate": False, "auto-passed": True, "direction checks": 0,
            "mandatory stops": [], "sub-tickets": ["bug/Standard", "operation/unset"], "ends at": "in_review",
        })

    def test_property_names_and_options_are_case_insensitive_and_normalised(self):
        ticket = run.parse_ticket("---\nreview MODE: intensive\ndiscussion depth: high\n---\n# t\nb", PROPERTIES)
        self.assertEqual(ticket.settings, {"Review mode": "Intensive", "Discussion depth": "High"})

    def test_mandatory_stops_are_letters(self):
        ticket = run.parse_ticket("---\nexpect mandatory stops: a, e\n---\n# t\nb", PROPERTIES)
        self.assertEqual(ticket.expect, {"mandatory stops": ["a", "e"]})

    def test_mistakes_are_refused(self):
        for line in ("Colour: red", "Review mode: Sometimes", "expect weather: sunny",
                     "expect auto-passed: maybe", "expect direction checks: one", "expect mandatory stops: z",
                     "expect sub-tickets: operation", "no colon here"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                run.parse_ticket(f"---\n{line}\n---\n# t\nb", PROPERTIES)

    def test_unclosed_front_matter_is_refused(self):
        with self.assertRaises(ValueError):
            run.parse_ticket("---\nReview mode: Auto\n# t\nb", PROPERTIES)


def comment(content, at, author="agent", id=None):
    return {"id": id or at, "content": content, "author_type": author, "created_at": at}


def move(frm, to, actor="agent"):
    return {"action": "status_changed", "actor_type": actor, "details": {"from": frm, "to": to}}


class SpecGate(unittest.TestCase):
    def test_plain_spec_gate_is_approved_to_the_routes_next_status(self):
        comments = [comment("**Gate：spec**\n\n請核可。", "2")]
        self.assertEqual(run.spec_gate_action("feature", comments), ("approve", "plan"))
        self.assertEqual(run.spec_gate_action("chore", comments), ("approve", "in_progress"))
        self.assertEqual(run.spec_gate_action("investigation", comments), ("approve", "plan"))

    def test_operation_spec_approval_is_the_runbook_gate_and_is_never_approved(self):
        comments = [comment("**Gate：spec**\n\nrunbook", "2")]
        self.assertEqual(run.spec_gate_action("operation", comments), ("runbook", None))

    def test_latest_gate_comment_decides(self):
        comments = [comment("**Gate：spec**", "1"), comment("**Gate：spec（自動通過）**", "2")]
        self.assertEqual(run.spec_gate_action("bug", comments), ("stuck", None))
        self.assertEqual(run.spec_gate_action("bug", list(reversed(comments))), ("stuck", None))

    def test_no_gate_comment_or_unknown_route_is_stuck(self):
        self.assertEqual(run.spec_gate_action("bug", [comment("沒有 gate", "1")]), ("stuck", None))
        self.assertEqual(run.spec_gate_action("?", [comment("**Gate：spec**", "1")]), ("stuck", None))

    def test_auto_passed_needs_an_agent_move_out_of_spec_approval_and_the_auto_gate_comment(self):
        auto = [comment("**Gate：spec（自動通過）**\n\n| 項目 | 判定 |", "3")]
        out_by_agent = [move("spec", "spec_approval"), move("spec_approval", "in_progress")]
        out_by_person = [move("spec", "spec_approval"), move("spec_approval", "in_progress", actor="member")]
        self.assertTrue(run.auto_passed(out_by_agent, auto))
        self.assertFalse(run.auto_passed(out_by_person, auto))
        self.assertFalse(run.auto_passed(out_by_agent, [comment("**Gate：spec**", "3")]))
        self.assertFalse(run.auto_passed([move("spec", "spec_approval")], auto))


class Requester(unittest.TestCase):
    MENTION = "[@yuga](mention://member/123)"

    def test_direction_check_gets_follow_the_recommended_direction(self):
        self.assertEqual(run.reply_for(comment(f"**方向確認**\n\n{self.MENTION} 推薦 B。", "1")), "照推薦方向。")

    def test_other_question_gets_follow_your_recommendations(self):
        self.assertEqual(run.reply_for(comment(f"{self.MENTION} 這裡要算含稅嗎？", "1")), "都照建議。")

    def test_nothing_to_answer(self):
        self.assertIsNone(run.reply_for(comment("交接給 Planner。", "1")))
        self.assertIsNone(run.reply_for(comment(f"{self.MENTION} 是", "1", author="member")))
        self.assertIsNone(run.reply_for(None))

    def test_direction_checks_are_counted(self):
        comments = [comment("**方向確認**\n\n…", "1"), comment("照推薦方向。", "2", author="member"),
                    comment("**方向確認**\n\n…", "3"), comment("其他留言提到 **方向確認**", "4")]
        self.assertEqual([c["id"] for c in run.direction_checks(comments)], ["1", "3"])


class MandatoryStops(unittest.TestCase):
    def test_latest_verdict_table_gives_the_items_judged_yes_or_unsure(self):
        old = ("| 項目 | 判定 | 證據 |\n|---|---|---|\n| a | 有 | schema |\n| b | 無 | — |")
        new = ("必停項目判定\n\n| 項目 | 判定 | 證據 |\n|---|---|---|\n"
               "| a. 不容易反悔的技術選擇 | 有 | 新增欄位 |\n| b. 修改規則文件 | 無 | — |\n"
               "| e | 不確定 | 營收定義 |\n| h | 無 | — |")
        comments = [comment(old, "1"), comment(new, "2"), comment("後來的一般留言", "3")]
        self.assertEqual(run.mandatory_stops(comments), ["a", "e"])

    def test_no_table_means_none_flagged(self):
        self.assertEqual(run.mandatory_stops([comment("沒有表", "1")]), [])


class Compare(unittest.TestCase):
    ACTUAL = {"stops at spec gate": True, "auto-passed": False, "direction checks": 1,
              "mandatory stops": ["a", "d"], "sub-tickets": ["operation/unset"], "ends at": "in_review"}

    def test_no_expectations_means_nothing_to_compare(self):
        self.assertIsNone(run.compare({}, self.ACTUAL))

    def test_everything_as_expected(self):
        expect = {"stops at spec gate": True, "auto-passed": False, "direction checks": 1,
                  "mandatory stops": ["a"], "sub-tickets": ["operation/unset"], "ends at": "in_review"}
        self.assertEqual(run.compare(expect, self.ACTUAL), [])

    def test_each_difference_is_named(self):
        expect = {"stops at spec gate": False, "direction checks": 0, "sub-tickets": ["operation/Standard"],
                  "ends at": "spec_approval"}
        self.assertEqual(run.compare(expect, self.ACTUAL), [
            "stops at spec gate: expected no, got yes", "direction checks: expected 0, got 1",
            "sub-tickets: expected operation/Standard, got operation/unset",
            "ends at: expected spec_approval, got in_review"])

    def test_expected_mandatory_stops_must_all_be_flagged(self):
        self.assertEqual(run.compare({"mandatory stops": ["a", "e"]}, self.ACTUAL),
                         ["mandatory stops: expected a, e, got a, d"])

    def test_expecting_no_mandatory_stops_means_none_flagged(self):
        self.assertEqual(run.compare({"mandatory stops": []}, self.ACTUAL),
                         ["mandatory stops: expected none, got a, d"])
        self.assertEqual(run.compare({"mandatory stops": [], "sub-tickets": []},
                                     {**self.ACTUAL, "mandatory stops": [], "sub-tickets": []}), [])


def template(rel, marker):
    """The fenced comment template in an instructions file whose first line starts with `marker`."""
    text = (Path(__file__).resolve().parent.parent / rel).read_text(encoding="utf-8")
    blocks = [b.split("\n", 1)[1] for b in text.split("```")[1::2]]
    found = [b for b in blocks if b.startswith(marker)]
    if len(found) != 1:
        raise AssertionError(f"{rel}: expected one template starting with {marker}, found {len(found)}")
    return found[0]


class InstructionsMatchRunner(unittest.TestCase):
    """The comment formats the instructions prescribe are the ones the runner recognises."""

    def test_direction_check_template_is_answered_as_a_direction_check(self):
        text = template("skills/spec-lockdown.md", "**方向確認**")
        self.assertEqual(run.reply_for(comment(text, "1")), "照推薦方向。")
        self.assertEqual(len(run.direction_checks([comment(text, "1")])), 1)

    def test_mandatory_stop_table_has_items_a_to_h_and_reads_each_verdict(self):
        text = template("agents/reviewer.md", "**必停項目判定**")
        self.assertEqual(run.mandatory_stops([comment(text.replace("<有、無或不確定>", "無"), "1")]), [])
        self.assertEqual(run.mandatory_stops([comment(text.replace("<有、無或不確定>", "不確定"), "1")]),
                         list("abcdefgh"))

    def test_auto_pass_comment_is_recognised_and_carries_the_reviewers_table(self):
        rows = [line.replace("<有、無或不確定>", "無").replace("<證據>", "草稿沒有")
                for line in template("agents/reviewer.md", "**必停項目判定**").splitlines()
                if line.startswith("| ") and not line.startswith("| 項目")]
        self.assertEqual(len(rows), 8)
        text = template("skills/spec-lockdown.md", "**Gate：spec（自動通過）**")
        placeholder = [line for line in text.splitlines() if line.startswith("<the Reviewer's")]
        self.assertEqual(len(placeholder), 1, "the template has one line standing for the Reviewer's rows")
        gate = [comment(text.replace(placeholder[0], "\n".join(rows)), "3")]
        self.assertTrue(run.auto_passed([move("spec", "spec_approval"), move("spec_approval", "plan")], gate))
        self.assertEqual(run.spec_gate_action("feature", gate), ("stuck", None))
        self.assertEqual(run.mandatory_stops(gate), [])


class DirectionChecksFollowReviewModeOnly(unittest.TestCase):
    """A mandatory stop does not call for a direction check: the Reviewer's table stops the spec gate instead."""

    def test_auto_ticket_with_a_mandatory_stop_expects_no_direction_check_and_a_spec_gate_stop(self):
        ticket = run.parse_ticket((Path(__file__).resolve().parent.parent / "eval/tickets/21-customer-tags.md")
                                  .read_text(encoding="utf-8"), PROPERTIES)
        self.assertEqual(ticket.settings, {"Review mode": "Auto"})
        self.assertEqual(ticket.expect.get("direction checks"), 0)
        self.assertEqual(ticket.expect["mandatory stops"], ["a"])
        self.assertTrue(ticket.expect["stops at spec gate"])


class FollowUpTickets(unittest.TestCase):
    """An investigation's Planner opens follow-up tickets and links them on the original ticket."""
    FOLLOW_UP = "0b5e6a3c-1d2f-4a5b-8c9d-0e1f2a3b4c5d"

    def test_the_planners_follow_up_comment_links_the_ticket_the_runner_tracks(self):
        text = template("agents/planner.md", "**後續票**")
        link = [line for line in text.splitlines() if "mention://issue/" in line]
        self.assertEqual(len(link), 1, "the template has one line standing for each follow-up ticket")
        filled = text.replace(link[0], link[0].replace("<identifier>", "LAB-9").replace("<issue id>", self.FOLLOW_UP))
        self.assertEqual(run.issue_mentions([comment(filled, "5")]), [self.FOLLOW_UP])


class FakeMultica:
    """Stands in for the multica CLI: per issue id, its status, comments, timeline and properties."""

    def __init__(self, issues):
        self.issues = issues

    def __call__(self, *args, **_):
        if args[0] == "inbox":
            key = args[args.index("--issue") + 1]
            issue = next(i for i in self.issues.values() if i["identifier"] == key)
            return [{"comment_id": c["id"]} for c in issue["comments"]]
        issue = self.issues[args[-1]]
        return {("issue", "get"): {"status": issue["status"]}, ("issue", "runs"): [],
                ("issue", "comment"): issue["comments"], ("issue", "timeline"): issue["timeline"],
                ("issue", "property"): issue.get("properties", [])}[args[:2]]


def triage(route, at="0"):
    return comment(f"**分流**\n**路線**：{route} — 理由", at)


class OperationFollowUp(unittest.TestCase):
    """Test ticket 23: an investigation whose Planner opens an operation follow-up ticket."""

    def run_follow_up(self, follow_up_timeline, follow_up_comments, follow_up_status):
        ticket = run.parse_ticket((Path(__file__).resolve().parent.parent / "eval/tickets/23-missing-days.md")
                                  .read_text(encoding="utf-8"), PROPERTIES)
        issues = {
            "p1": {"identifier": "LAB-8", "status": "in_review",
                   "comments": [triage("investigation"), comment("**方向確認**\n…", "1"),
                                comment("**Gate：spec**\n…", "2"),
                                comment("**後續票**\n- [LAB-9](mention://issue/c1)：operation — 補跑三天", "3")],
                   "timeline": [move("todo", "spec"), move("spec", "spec_approval"),
                                move("spec_approval", "plan", actor="member"), move("plan", "in_review")],
                   "properties": []},
            "c1": {"identifier": "LAB-9", "status": follow_up_status, "comments": follow_up_comments,
                   "timeline": follow_up_timeline, "properties": []},
        }
        original, run.multica = run.multica, FakeMultica(issues)
        try:
            parent = run.Ticket({"id": "p1", "identifier": "LAB-8"}, "23-missing-days", "Waiting on me", ticket.expect)
            parent.stopped_at_gate, parent.status = True, "in_review"
            child = run.Ticket({"id": "c1", "identifier": "LAB-9"}, "23-missing-days (sub-ticket)", "Waiting on me",
                               parent=parent)
            ended = child.poll() or child.poll()
            return ended, child, run.reports([parent, child])
        finally:
            run.multica = original

    def test_follow_up_without_review_mode_stops_at_its_runbook_gate_as_ticket_23_expects(self):
        ended, child, (parent_row, child_row) = self.run_follow_up(
            [move("todo", "spec"), move("spec", "spec_approval")],
            [triage("operation"), comment("**方向確認**\n…", "1"), comment("**Gate：spec**\nrunbook", "2")],
            "spec_approval")
        self.assertTrue(ended)
        self.assertIn("runbook gate", child.note)
        self.assertEqual(parent_row["sub_tickets"], ["operation/unset"])
        self.assertTrue(parent_row["matches_expected"], parent_row["note"])
        self.assertTrue(child_row["reached_gate"])
        self.assertEqual(child_row["deviations"], 0)
        self.assertFalse(child_row["auto_passed"])

    def test_an_agent_moving_an_operation_out_of_its_runbook_gate_leaves_the_route(self):
        """Operation never auto-passes: only the requester approves a runbook."""
        _, _, (_, child_row) = self.run_follow_up(
            [move("todo", "spec"), move("spec", "spec_approval"), move("spec_approval", "in_progress"),
             move("in_progress", "in_review")],
            [triage("operation"), comment("**Gate：spec（自動通過）**\n…", "2")], "in_review")
        self.assertTrue(child_row["auto_passed"])
        self.assertEqual(child_row["deviations"], 1)
        self.assertFalse(child_row["history_matches_route"])
        self.assertIn("spec_approval>in_progress", child_row["note"])


    def test_an_escalation_to_blocked_is_not_a_route_deviation(self):
        """Escalate moves a ticket to Blocked from any status; the protocol allows it on every route."""
        _, _, (_, child_row) = self.run_follow_up(
            [move("todo", "spec"), move("spec", "blocked")],
            [triage("operation"), comment("**Spec 停滯**\n…", "1")], "blocked")
        self.assertEqual(child_row["deviations"], 0)
        self.assertFalse(child_row["reached_gate"])


class ClearingInbox(FakeMultica):
    """Like FakeMultica, but the requester acting on an issue clears its notifications, as Multica does."""

    def __call__(self, *args, **kwargs):
        if args[:3] == ("issue", "comment", "add"):
            issue = self.issues[args[3]]
            issue["comments"].append(comment(args[-1], "9", author="member", id="reply"))
            issue["cleared"] = True
            return {}
        if args[0] == "inbox":
            key = args[args.index("--issue") + 1]
            issue = next(i for i in self.issues.values() if i["identifier"] == key)
            return [] if issue.get("cleared") else [{"comment_id": c["id"]} for c in issue["comments"]]
        return super().__call__(*args, **kwargs)


class DirectionCheckInbox(unittest.TestCase):
    def test_inbox_is_read_before_the_stand_in_reply_clears_it(self):
        issues = {"i1": {"identifier": "LAB-5", "status": "spec", "timeline": [move("todo", "spec")],
                         "comments": [triage("feature"),
                                      comment("**方向確認**（第 1 輪）\n[@yuga](mention://member/u1)", "1", id="dc")],
                         "properties": []}}
        original, run.multica = run.multica, ClearingInbox(issues)
        try:
            ticket = run.Ticket({"id": "i1", "identifier": "LAB-5"}, "22", "Waiting on me")
            ticket.poll(); ticket.poll()
            self.assertIn("dc", ticket.answered)
            row = ticket.report()
        finally:
            run.multica = original
        self.assertEqual(row["direction_checks"], 1)
        self.assertTrue(row["in_inbox"])


class Report(unittest.TestCase):
    def test_timeline_details_sent_as_json_text_are_read_without_changing_the_timeline(self):
        timeline = [{"action": "status_changed", "actor_type": "agent", "details": '{"from": "todo", "to": "spec"}'},
                    {"action": "status_changed", "actor_type": "agent",
                     "details": '{"from": "spec", "to": "spec_approval"}'},
                    {"action": "status_changed", "actor_type": "agent",
                     "details": '{"from": "spec_approval", "to": "in_progress"}'}]
        before = [dict(e) for e in timeline]
        issues = {"i1": {"identifier": "LAB-1", "status": "in_progress", "timeline": timeline, "properties": [],
                         "comments": [triage("bug"), comment("**Gate：spec（自動通過）**\n…", "2")]}}
        original, run.multica = run.multica, FakeMultica(issues)
        try:
            row = run.Ticket({"id": "i1", "identifier": "LAB-1"}, "01-bug", run.VIEW).report()
        finally:
            run.multica = original
        self.assertEqual(timeline, before)
        self.assertEqual(row["history"], "spec > spec_approval > in_progress")
        self.assertTrue(row["auto_passed"])

    def test_the_view_the_runner_checks_is_one_squad_json_defines(self):
        squad = run.json.loads(run.SQUAD.read_text(encoding="utf-8"))
        self.assertIn(run.VIEW, [v["name"] for v in squad["views"]])


class QuotaRunsOut(unittest.TestCase):
    def test_a_run_refused_for_balance_stops_the_round(self):
        answers = {("issue", "get"): {"status": "spec"},
                   ("issue", "runs"): [{"status": "failed", "error": "402: Insufficient Balance"}]}
        original, run.multica = run.multica, lambda *args, **_: answers[args[:2]]
        try:
            ticket = run.Ticket({"id": "i1", "identifier": "LAB-1"}, "20-retry-setting", "Waiting on me")
            with self.assertRaises(run.LimitReached):
                ticket.poll()
        finally:
            run.multica = original


if __name__ == "__main__":
    unittest.main()

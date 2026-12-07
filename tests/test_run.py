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

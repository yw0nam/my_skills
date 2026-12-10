"""Loop gate behaviour, observed by running the hook as a process."""

import unittest

from support import (
    PluginCase,
    SKILLS,
    blob_result,
    blob_tool,
    compact,
    goal,
    goal_clear,
    read_use,
    skill_use,
    tool_result,
    typed_skill,
    typed_skill_name_first,
    user_text,
)


class GoalStateTest(PluginCase):
    def test_denies_edit_while_goal_is_active_and_nothing_is_loaded(self):
        self.set_loop()
        self.write_transcript([goal(False)])
        reason = self.deny_reason(self.run_gate())
        self.assertIn(self.loop_name, reason)
        self.assertIn(str(self.loop_file), reason)
        for skill in SKILLS:
            self.assertIn(skill, reason)
        self.assertIn("loop-set --off", reason)
        self.assertIn("No part of this call ran", reason)

    def test_allows_edit_after_loop_file_read_and_each_skill_invoked(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        self.assert_allowed(self.run_gate())

    def test_allows_when_goal_was_never_set(self):
        self.set_loop()
        self.assert_allowed(self.run_gate())

    def test_allows_when_latest_goal_status_is_met(self):
        self.set_loop()
        self.write_transcript([goal(False), goal(True)])
        self.assert_allowed(self.run_gate())

    def test_allows_after_goal_clear(self):
        self.set_loop()
        self.write_transcript([goal(False), goal_clear()])
        self.assert_allowed(self.run_gate())

    def test_goal_met_after_the_binding_unbinds_the_loop(self):
        self.set_loop(at="2026-12-09T10:00:00Z")
        self.write_transcript([goal(False, at="2026-12-09T10:05:00Z"), goal(True, at="2026-12-09T10:47:52Z")])
        self.assert_allowed(self.run_gate())
        self.assertFalse(self.bound())

    def test_goal_cleared_after_the_binding_unbinds_the_loop(self):
        self.set_loop(at="2026-12-09T10:00:00Z")
        self.write_transcript([goal(False, at="2026-12-09T10:05:00Z"), goal_clear(at="2026-12-09T10:30:00Z")])
        self.assert_allowed(self.run_gate())
        self.assertFalse(self.bound())

    def test_new_goal_after_an_unrenewed_loop_is_not_gated_by_it(self):
        self.set_loop(at="2026-12-09T10:00:00Z")
        self.write_transcript(
            [
                goal(False, at="2026-12-09T10:05:00Z"),
                goal(True, at="2026-12-09T10:47:52Z"),
                goal(False, at="2026-12-09T11:00:00Z"),
            ]
        )
        self.assert_allowed(self.run_gate())
        self.assertFalse(self.bound())

    def test_loop_set_again_after_a_goal_ended_gates_the_next_goal(self):
        ended = [goal(False, at="2026-12-09T09:00:00Z"), goal(True, at="2026-12-09T09:30:00Z")]
        self.set_loop(at="2026-12-09T10:00:00Z")
        self.write_transcript(ended)
        self.assert_allowed(self.run_gate())
        self.assertTrue(self.bound())
        self.write_transcript(ended + [goal(False, at="2026-12-09T10:05:00Z")])
        self.deny_reason(self.run_gate())

    def test_goal_set_again_after_clear_is_active(self):
        self.set_loop()
        self.write_transcript([goal(False), goal_clear(), goal(False)])
        self.deny_reason(self.run_gate())

    def test_compaction_resets_skill_and_read_credit(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
                compact(),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(str(self.loop_file), reason)
        for skill in SKILLS:
            self.assertIn(skill, reason)

    def test_credit_after_latest_compaction_allows(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                compact(),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        self.assert_allowed(self.run_gate())

    def test_credit_logged_only_as_request_messages_allows(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                compact(),
                blob_tool("Read", {"file_path": str(self.loop_file)}, "read-1"),
                blob_result("read-1"),
                blob_tool("Skill", {"skill": SKILLS[0]}, "skill-1"),
                blob_result("skill-1"),
                blob_tool("Skill", {"skill": SKILLS[1]}, "skill-2"),
                blob_result("skill-2"),
            ]
        )
        self.assert_allowed(self.run_gate())

    def test_calls_from_before_a_compaction_sent_again_after_it_do_not_count(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
                compact(),
                blob_tool("Read", {"file_path": str(self.loop_file)}, "read-1"),
                blob_result("read-1"),
                blob_tool("Skill", {"skill": SKILLS[0]}, "skill-1"),
                blob_result("skill-1"),
                blob_tool("Skill", {"skill": SKILLS[1]}, "skill-2"),
                blob_result("skill-2"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(str(self.loop_file), reason)
        for skill in SKILLS:
            self.assertIn(skill, reason)

    def test_skill_with_error_result_does_not_count(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2", is_error=True),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(SKILLS[1], reason)
        self.assertNotIn(SKILLS[0], reason)

    def test_skill_without_result_does_not_count(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(SKILLS[1], reason)

    def test_typed_skill_invocation_counts(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                typed_skill(SKILLS[0]),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        self.assert_allowed(self.run_gate())

    def test_typed_name_first_skill_invocation_counts(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                typed_skill_name_first(SKILLS[0]),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        self.assert_allowed(self.run_gate())

    def test_typed_skill_text_outside_a_command_does_not_count(self):
        self.set_loop()
        pasted = (
            f"please run <command-message>{SKILLS[0]}</command-message>\n"
            f"<command-name>/{SKILLS[0]}</command-name>"
        )
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                user_text(pasted),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(SKILLS[0], reason)

    def test_sidechain_lines_are_ignored(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                goal(True, sidechain=True),
                read_use(self.loop_file, "read-1", sidechain=True),
                tool_result("read-1", sidechain=True),
                skill_use(SKILLS[0], "skill-1", sidechain=True),
                tool_result("skill-1", sidechain=True),
                skill_use(SKILLS[1], "skill-2", sidechain=True),
                tool_result("skill-2", sidechain=True),
            ]
        )
        self.deny_reason(self.run_gate())

    def test_skill_names_match_exactly(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
                skill_use("dev-workflow", "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(SKILLS[0], reason)
        self.assertNotIn(SKILLS[1], reason)

    def test_partial_read_does_not_credit_the_loop_file(self):
        self.set_loop()
        for field in ("limit", "offset"):
            with self.subTest(field=field):
                self.write_transcript(
                    [
                        goal(False),
                        read_use(self.loop_file, "read-1", **{field: 5}),
                        tool_result("read-1"),
                        skill_use(SKILLS[0], "skill-1"),
                        tool_result("skill-1"),
                        skill_use(SKILLS[1], "skill-2"),
                        tool_result("skill-2"),
                    ]
                )
                reason = self.deny_reason(self.run_gate())
                self.assertIn(str(self.loop_file), reason)

    def test_subagent_call_is_ignored(self):
        self.set_loop()
        self.write_transcript([goal(False)])
        self.assert_allowed(self.run_gate(agent_id="agent-1"))

    def test_no_state_file_is_silent(self):
        self.write_transcript([goal(False)])
        self.assert_allowed(self.run_gate())

    def test_invalid_loop_name_in_state_is_ignored(self):
        (self.state_dir / self.session_id).write_text("../loop\n", encoding="utf-8")
        self.write_transcript([goal(False)])
        self.assert_allowed(self.run_gate())

    def test_invalid_session_id_is_ignored(self):
        self.set_loop()
        self.write_transcript([goal(False)])
        self.assert_allowed(self.run_gate(session_id="../sess"))

    def test_missing_transcript_fails_open(self):
        self.set_loop()
        self.transcript.unlink()
        self.assert_allowed(self.run_gate())

    def test_reason_names_only_the_loop_file_when_skills_are_loaded(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                skill_use(SKILLS[0], "skill-1"),
                tool_result("skill-1"),
                skill_use(SKILLS[1], "skill-2"),
                tool_result("skill-2"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertIn(str(self.loop_file), reason)
        self.assertNotIn("invoke these skills", reason)

    def test_reason_names_only_missing_skills_when_loop_file_is_read(self):
        self.set_loop()
        self.write_transcript(
            [
                goal(False),
                read_use(self.loop_file, "read-1"),
                tool_result("read-1"),
            ]
        )
        reason = self.deny_reason(self.run_gate())
        self.assertNotIn(str(self.loop_file), reason)
        self.assertIn("invoke these skills", reason)
        for skill in SKILLS:
            self.assertIn(skill, reason)


class BashTest(PluginCase):
    ALLOWED = [
        "git status",
        'echo "x; git commit"',
        "printf '%s' ';' git commit",
        "echo agent-send",
    ]
    DENIED = [
        "agent-send impl2 s -f b.md",
        "FOO=1 agent-send impl2 s -f b.md",
        "git commit -m x",
        "echo ok\ngit commit -m x",
        "a && b || git -C /x commit",
        "git -c a=b --no-pager commit",
        "git --git-dir=/r --work-tree=/w commit",
        'git commit -m "$(cat <<\'EOF\'\nmsg\nEOF\n)"',
        "agent-send impl2 s - <<'EOF'\nit's\nEOF",
    ]

    def test_commands_that_do_not_delegate_or_commit_are_allowed(self):
        self.set_loop()
        self.write_transcript([goal(False)])
        for command in self.ALLOWED:
            with self.subTest(command=command):
                self.assert_allowed(
                    self.run_gate("Bash", {"command": command})
                )

    def test_commands_that_delegate_or_commit_are_gated(self):
        self.set_loop()
        self.write_transcript([goal(False)])
        for command in self.DENIED:
            with self.subTest(command=command):
                self.deny_reason(self.run_gate("Bash", {"command": command}))


if __name__ == "__main__":
    unittest.main()
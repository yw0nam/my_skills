"""Shared process seams for the loop-set and loop-gate tests."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
GATE = PLUGIN / "hooks" / "loop_gate.py"
CLI = PLUGIN / "skills" / "loop-set" / "loop-set"
SKILLS = ["dev-workflow:dev-workflow", "any-subagent:any-subagent"]


def line(**fields):
    return json.dumps(fields)


def assistant_tool(*, name, tool_input, tool_id, sidechain=False):
    return line(
        type="assistant",
        isSidechain=sidechain,
        message={
            "content": [
                {"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}
            ]
        },
    )


def tool_result(tool_id, *, is_error=False, sidechain=False):
    return line(
        type="user",
        isSidechain=sidechain,
        message={
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_id,
                    "content": "ok",
                    "is_error": is_error,
                }
            ]
        },
    )


def request_blob(role, block):
    """One message of an API request, as the harness logs it apart from the conversation entries."""
    return line(type="api-request-blob", hash="h", message={"role": role, "content": [block]})


def blob_tool(name, tool_input, tool_id):
    return request_blob(
        "assistant", {"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}
    )


def blob_result(tool_id):
    return request_blob("user", {"type": "tool_result", "tool_use_id": tool_id, "content": "ok"})


def skill_use(skill, tool_id, *, sidechain=False):
    return assistant_tool(
        name="Skill",
        tool_input={"skill": skill, "args": ""},
        tool_id=tool_id,
        sidechain=sidechain,
    )


def read_use(path, tool_id, *, sidechain=False, **extra):
    return assistant_tool(
        name="Read",
        tool_input={"file_path": str(path), **extra},
        tool_id=tool_id,
        sidechain=sidechain,
    )


def user_text(content):
    return line(type="user", message={"content": content})


def typed_skill(skill):
    content = (
        f"<command-message>{skill}</command-message>\n"
        f"<command-name>/{skill}</command-name>\n"
        "<command-args></command-args>"
    )
    return line(type="user", message={"content": content})


def typed_skill_name_first(skill):
    content = (
        f"<command-name>/{skill}</command-name>\n"
        f"<command-message>{skill}</command-message>\n"
        "<command-args></command-args>"
    )
    return line(type="user", message={"content": content})


def goal(met, *, sidechain=False, at=None):
    fields = {"timestamp": at} if at else {}
    return line(
        type="attachment",
        isSidechain=sidechain,
        attachment={
            "type": "goal_status",
            "condition": "done",
            "met": met,
            "sentinel": True,
        },
        **fields,
    )


def goal_clear(*, at=None):
    content = "<command-name>/goal</command-name>\n<command-args>clear</command-args>"
    fields = {"timestamp": at} if at else {}
    return line(type="user", message={"content": content}, **fields)


def compact():
    return line(type="system", subtype="compact_boundary", content="Conversation compacted")


class PluginCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.xdg = self.home / "config"
        self.state_dir = self.xdg / "dev-workflow" / "state"
        self.loops_dir = self.xdg / "dev-workflow" / "loops"
        self.state_dir.mkdir(parents=True)
        self.loops_dir.mkdir(parents=True)
        self.session_id = "sess-1"
        self.loop_name = "loop"
        self.loop_file = self.loops_dir / f"{self.loop_name}.md"
        self.loop_file.write_text(
            "---\nskills: " + ", ".join(SKILLS) + "\n---\nBODY-MARKER\n",
            encoding="utf-8",
        )
        self.transcript = self.home / "transcript.jsonl"
        self.transcript.write_text("", encoding="utf-8")

    def env(self):
        return {
            "XDG_CONFIG_HOME": str(self.xdg),
            "HOME": str(self.home),
            "PYTHONDONTWRITEBYTECODE": "1",
        }

    def set_loop(self, name=None, *, at=None):
        proc = self.run_cli(name or self.loop_name)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        if at:
            moment = datetime.fromisoformat(at.replace("Z", "+00:00")).timestamp()
            os.utime(self.state_dir / self.session_id, (moment, moment))

    def bound(self):
        return (self.state_dir / self.session_id).exists()

    def write_transcript(self, lines):
        self.transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def run_gate(self, tool_name="Edit", tool_input=None, agent_id=None, session_id=None):
        payload = {
            "session_id": session_id or self.session_id,
            "transcript_path": str(self.transcript),
            "tool_name": tool_name,
            "tool_input": tool_input if tool_input is not None else {},
        }
        if agent_id is not None:
            payload["agent_id"] = agent_id
        proc = subprocess.run(
            [sys.executable, str(GATE)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=self.env(),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def assert_allowed(self, stdout):
        self.assertEqual(stdout.strip(), "")

    def deny_reason(self, stdout):
        output = json.loads(stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")
        return output["permissionDecisionReason"]

    def run_cli(self, *args, session_id=None, set_session=True):
        env = self.env()
        if set_session:
            env["CLAUDE_CODE_SESSION_ID"] = session_id or self.session_id
        return subprocess.run(
            [sys.executable, str(CLI), *args],
            capture_output=True,
            text=True,
            env=env,
        )
"""Reads a Claude Code transcript for goal state and loop credit."""

import json
import os
import re
from datetime import datetime

_COMMAND = re.compile(r"<command-name>/([^<]+)</command-name>")


def scan_transcript(path):
    goal_active = False
    goal_ended_at = None
    skills = set()
    reads = set()
    pending = {}
    # Tool calls already made; a compaction sends its kept messages again, and those do not count.
    made = set()
    stale = set()
    with open(path, encoding="utf-8", errors="replace") as stream:
        for raw in stream:
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("isSidechain") is True:
                continue
            kind = entry.get("type")
            if kind == "system" and entry.get("subtype") == "compact_boundary":
                skills.clear()
                reads.clear()
                pending.clear()
                stale |= made
            elif kind == "attachment":
                attachment = entry.get("attachment")
                if isinstance(attachment, dict) and attachment.get("type") == "goal_status":
                    met = attachment.get("met")
                    if isinstance(met, bool):
                        goal_active = not met
                        if met:
                            goal_ended_at = _epoch(entry.get("timestamp"))
            elif kind == "user":
                message = entry.get("message") or {}
                content = message.get("content")
                if isinstance(content, str):
                    if "<command-name>/goal</command-name>" in content and "<command-args>clear</command-args>" in content:
                        goal_active = False
                        goal_ended_at = _epoch(entry.get("timestamp"))
                    elif content.startswith(("<command-name>", "<command-message>")):
                        match = _COMMAND.search(content)
                        if match:
                            skills.add(match.group(1))
                elif isinstance(content, list):
                    _credit_results(content, pending, skills, reads)
            elif kind == "assistant":
                _note_tool_uses((entry.get("message") or {}).get("content"), pending, made, stale)
            elif kind == "api-request-blob":
                # The harness logs each request message at once; the entries above can lag behind it.
                message = entry.get("message") or {}
                content = message.get("content")
                if message.get("role") == "assistant":
                    _note_tool_uses(content, pending, made, stale)
                elif isinstance(content, list):
                    _credit_results(content, pending, skills, reads)
    return goal_active, goal_ended_at, skills, reads


def _epoch(stamp):
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def _note_tool_uses(content, pending, made, stale):
    """Remembers each Skill call and full Read made since the latest compaction until its result."""
    if not isinstance(content, list):
        return
    for item in content:
        if not isinstance(item, dict) or item.get("type") != "tool_use":
            continue
        tool_use_id = item.get("id")
        tool_input = item.get("input")
        if not isinstance(tool_use_id, str) or not isinstance(tool_input, dict):
            continue
        made.add(tool_use_id)
        if tool_use_id in stale:
            continue
        if item.get("name") == "Skill" and isinstance(tool_input.get("skill"), str):
            pending[tool_use_id] = ("skill", tool_input["skill"])
        elif (
            item.get("name") == "Read"
            and isinstance(tool_input.get("file_path"), str)
            and "offset" not in tool_input
            and "limit" not in tool_input
        ):
            pending[tool_use_id] = ("read", os.path.abspath(tool_input["file_path"]))


def _credit_results(content, pending, skills, reads):
    """Credits each remembered call whose result came back without an error."""
    for item in content:
        if not isinstance(item, dict) or item.get("type") != "tool_result":
            continue
        tool_use_id = item.get("tool_use_id")
        if not isinstance(tool_use_id, str):
            continue
        credit = pending.pop(tool_use_id, None)
        if credit and not item.get("is_error"):
            credit_kind, value = credit
            (skills if credit_kind == "skill" else reads).add(value)

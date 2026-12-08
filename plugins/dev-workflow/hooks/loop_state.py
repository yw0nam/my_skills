"""Shared state, loop file, and transcript reading for loop-set and the gate."""

import json
import os
import re
import tempfile
from pathlib import Path

_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_COMMAND = re.compile(r"<command-name>/([^<]+)</command-name>")


class LoopError(Exception):
    pass


def config_root():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "dev-workflow"


def loops_dir():
    return config_root() / "loops"


def state_dir():
    return config_root() / "state"


def valid_component(value):
    return isinstance(value, str) and _COMPONENT.fullmatch(value) is not None


def state_path(session_id):
    return state_dir() / session_id


def loop_path(name):
    return loops_dir() / f"{name}.md"


def read_state(session_id):
    if not valid_component(session_id):
        return None
    try:
        first = state_path(session_id).read_text(encoding="utf-8").splitlines()[0].strip()
    except (OSError, IndexError):
        return None
    return first if valid_component(first) else None


def write_state(session_id, name):
    path = state_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(name + "\n")
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


def clear_state(session_id):
    try:
        state_path(session_id).unlink()
    except FileNotFoundError:
        pass


def parse_loop(name):
    skills_line = None
    in_frontmatter = False
    for raw in loop_path(name).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line == "---":
            if in_frontmatter:
                break
            in_frontmatter = True
        elif in_frontmatter and line.startswith("skills:"):
            skills_line = line[len("skills:"):]
            break
    if skills_line is None:
        raise LoopError(f"{loop_path(name)} has no skills: line")
    skills = [part.strip() for part in skills_line.split(",") if part.strip()]
    if not skills:
        raise LoopError(f"{loop_path(name)} has an empty skills: line")
    return skills


def scan_transcript(path):
    goal_active = False
    skills = set()
    reads = set()
    pending_skills = {}
    pending_reads = {}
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
                pending_skills.clear()
                pending_reads.clear()
            elif kind == "attachment":
                attachment = entry.get("attachment")
                if isinstance(attachment, dict) and attachment.get("type") == "goal_status":
                    met = attachment.get("met")
                    if isinstance(met, bool):
                        goal_active = not met
            elif kind == "user":
                message = entry.get("message") or {}
                content = message.get("content")
                if isinstance(content, str):
                    if "<command-name>/goal</command-name>" in content and "<command-args>clear</command-args>" in content:
                        goal_active = False
                    elif content.startswith(("<command-name>", "<command-message>")):
                        match = _COMMAND.search(content)
                        if match:
                            skills.add(match.group(1))
                elif isinstance(content, list):
                    collect_results(content, pending_skills, pending_reads, skills, reads)
            elif kind == "assistant":
                message = entry.get("message") or {}
                content = message.get("content")
                if isinstance(content, list):
                    collect_tool_uses(content, pending_skills, pending_reads)
    return goal_active, skills, reads


def collect_tool_uses(content, pending_skills, pending_reads):
    for item in content:
        if not isinstance(item, dict) or item.get("type") != "tool_use":
            continue
        tool_use_id = item.get("id")
        tool_input = item.get("input")
        if not isinstance(tool_use_id, str) or not isinstance(tool_input, dict):
            continue
        if item.get("name") == "Skill" and isinstance(tool_input.get("skill"), str):
            pending_skills[tool_use_id] = tool_input["skill"]
        elif item.get("name") == "Read":
            file_path = tool_input.get("file_path")
            if (
                isinstance(file_path, str)
                and "offset" not in tool_input
                and "limit" not in tool_input
            ):
                pending_reads[tool_use_id] = os.path.abspath(file_path)


def collect_results(content, pending_skills, pending_reads, skills, reads):
    for item in content:
        if not isinstance(item, dict) or item.get("type") != "tool_result":
            continue
        tool_use_id = item.get("tool_use_id")
        if not isinstance(tool_use_id, str):
            continue
        skill = pending_skills.pop(tool_use_id, None)
        read = pending_reads.pop(tool_use_id, None)
        if item.get("is_error"):
            continue
        if skill:
            skills.add(skill)
        if read:
            reads.add(read)
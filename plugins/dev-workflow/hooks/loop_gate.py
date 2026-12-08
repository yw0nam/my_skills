#!/usr/bin/env python3
"""PreToolUse gate: hold edits, delegation, and commits until the loop is loaded."""

import json
import os
import re
import shlex
import sys

import loop_state

_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_SEPARATORS = set(";&|")
_GATED_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def main():
    try:
        payload = json.load(sys.stdin)
        print_denial = gate(payload)
        if print_denial:
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": print_denial,
                        }
                    }
                )
            )
    except Exception:
        pass
    return 0


def gate(payload):
    if not isinstance(payload, dict) or payload.get("agent_id"):
        return None
    session_id = payload.get("session_id")
    if not isinstance(session_id, str):
        return None
    name = loop_state.read_state(session_id)
    if not name:
        return None
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if tool_name == "Bash":
        if not runs_gated_bash(tool_input.get("command")):
            return None
    elif tool_name not in _GATED_TOOLS:
        return None

    loop_file = os.path.abspath(loop_state.loop_path(name))
    skills = loop_state.parse_loop(name)
    goal_active, invoked, reads = loop_state.scan_transcript(payload.get("transcript_path"))
    if not goal_active:
        return None
    missing_skills = [skill for skill in skills if skill not in invoked]
    file_read = loop_file in reads
    if file_read and not missing_skills:
        return None
    return denial(name, loop_file, file_read, missing_skills)


def denial(name, loop_file, file_read, missing_skills):
    parts = []
    if not file_read:
        parts.append(f"Read {loop_file}")
    if missing_skills:
        parts.append(
            "invoke these skills with the Skill tool: " + ", ".join(missing_skills)
        )
    return (
        f"Loop {name}: before editing, delegating or committing, "
        + " and ".join(parts)
        + ". Text re-attached after compaction does not count. "
        + "To leave the loop: loop-set --off."
    )


def runs_gated_bash(command):
    if not isinstance(command, str):
        return False
    try:
        for simple in simple_commands(command):
            words = [strip_quotes(word) for word in simple]
            while words and _ASSIGNMENT.match(words[0]):
                words.pop(0)
            if not words:
                continue
            if os.path.basename(words[0]) == "agent-send":
                return True
            if os.path.basename(words[0]) == "git" and git_commits(words[1:]):
                return True
    except ValueError:
        return False
    return False


def simple_commands(command):
    for line in command.splitlines():
        lexer = shlex.shlex(line, posix=False, punctuation_chars=True)
        lexer.whitespace_split = True
        current = []
        for token in lexer:
            if token and set(token) <= _SEPARATORS:
                yield current
                current = []
            else:
                current.append(token)
        yield current


def git_commits(args):
    index = 0
    while index < len(args):
        word = args[index]
        if word in ("-C", "-c"):
            index += 2
        elif word.startswith("-"):
            index += 1
        else:
            return word == "commit"
    return False


def strip_quotes(word):
    if len(word) >= 2 and word[0] == word[-1] and word[0] in "'\"":
        return word[1:-1]
    return word


if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python3
"""PreToolUse gate: hold edits, delegation, and commits until the loop is loaded."""

import json
import os
import re
import shlex
import sys

_LOOP_SET = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "loop-set", "loop-set")
)

_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_SEPARATORS = set(";&|")
_GATED_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


def main():
    try:
        import loop_state
        import transcript

        payload = json.load(sys.stdin)
        reason = gate(payload, loop_state, transcript)
        if reason:
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": reason,
                        }
                    }
                )
            )
    except Exception:
        pass
    return 0


def gate(payload, state, transcript):
    if payload.get("agent_id"):
        return None
    session_id = payload.get("session_id")
    if not isinstance(session_id, str):
        return None
    name = state.read_state(session_id)
    if not name:
        return None
    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if tool_name == "Bash":
        if not runs_gated_bash(tool_input.get("command")):
            return None
    elif tool_name not in _GATED_TOOLS:
        return None

    loop_file = os.path.abspath(state.loop_path(name))
    skills = state.parse_loop(name)
    goal_active, goal_ended_at, invoked, reads = transcript.scan_transcript(payload.get("transcript_path"))
    if goal_ended_at is not None and goal_ended_at > state.bound_at(session_id):
        # A loop serves the goal it was set for; a later goal needs loop-set again.
        state.clear_state(session_id)
        return None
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
        + "No part of this call ran: send the whole call again once that is done. "
        + f"To leave the loop: python3 {_LOOP_SET} --off."
    )


def runs_gated_bash(command):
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
    return False


def simple_commands(command):
    for line in command.splitlines():
        try:
            lexer = shlex.shlex(line, posix=False, punctuation_chars=True)
            lexer.whitespace_split = True
            tokens = list(lexer)
        except ValueError:
            yield line.split()
            continue
        current = []
        for token in tokens:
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
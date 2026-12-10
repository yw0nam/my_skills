"""Paths, state, and loop file parsing for loop-set and the gate."""

import os
import re
from pathlib import Path

_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class LoopError(Exception):
    pass


def _config_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "dev-workflow"


def valid_component(value):
    return isinstance(value, str) and _COMPONENT.fullmatch(value) is not None


def state_path(session_id):
    return _config_dir() / "state" / session_id


def loop_path(name):
    return _config_dir() / "loops" / f"{name}.md"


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
    path.write_text(name + "\n", encoding="utf-8")


def bound_at(session_id):
    return state_path(session_id).stat().st_mtime


def clear_state(session_id):
    state_path(session_id).unlink(missing_ok=True)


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
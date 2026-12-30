---
name: loop-set
description: Set up a /goal loop that keeps the main session on its workflow after compaction. Use when the owner wants a long goal session to stay on its workflow rules, agent allocation, and skills. Claude Code only.
---

# Loop setup

A loop binds a session to a loop file. While the goal is active, the PreToolUse hook denies Edit, Write, MultiEdit, NotebookEdit, Bash `agent-send ...`, and Bash `git commit ...` until the session has read the loop file and invoked every skill it lists since the latest compaction. The hook injects nothing: the session loads the file and the skills itself.

This skill needs Claude Code: the session id comes from `CLAUDE_CODE_SESSION_ID`, and the gate is a Claude Code hook. Under Codex the hooks do not run.

## 1. Pick or write the loop file

A loop file lives at `~/.config/dev-workflow/loops/<name>.md` and is reusable across sessions:

```markdown
---
skills: dev-workflow:dev-workflow, dev-workflow:tdd-testing, any-subagent:any-subagent, andrej-karpathy-skills:karpathy-guidelines
---
<workflow rules and agent allocation>
```

Ask the owner for the workflow rules, the agent allocation, and the skills the main session must load. Use qualified `plugin:skill` names exactly as the Skill tool takes them. List every skill the session must have after a compaction: a skill named in the body text does not count.

When no existing file fits, show the draft and write it only after the owner confirms.

## 2. Bind the session

Run `python3 "<skill dir>/loop-set" <name>` from the session's Bash tool, where `<skill dir>` is the `Base directory for this skill` shown when this skill loaded. The command is not on PATH. It prints the loop file path and the required skill names, or exits 2 with a message. Do not paste the file body here: the Read is the single body load.

## 3. Load the loop

Read the loop file with the Read tool, in full (no offset or limit), and invoke each listed skill with the Skill tool. The gate counts only a full Read and a successful Skill call after the latest compaction. The loop file sits outside the project, so the first Read may ask the owner for permission; a denied Read earns no credit, and the gate stays closed until a Read succeeds.

## 4. Start the goal

Tell the owner to type `/goal <condition>`; a skill cannot run a slash command. From then on the gate holds edits, delegation, and commits until this loop is loaded again after each compaction.

## Leaving the loop

Run `python3 "<skill dir>/loop-set" --off`. The state is removed, and the gate goes silent for the session.

A loop also ends with its goal. When a goal is met or cleared after `loop-set` ran, the next gated call removes the state, so a new goal needs `loop-set` again.
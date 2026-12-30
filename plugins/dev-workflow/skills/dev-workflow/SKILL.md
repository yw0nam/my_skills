---
name: dev-workflow
description: The orchestrated workflow for code work - survey, decision questions, spec, spec review and consultation, worktree, delegated implementation, independent review, PR/MR, runtime evidence. Load before writing, changing, reviewing, or delegating code in any repository, for any change beyond a trivial single-file edit.
---

# Development workflow

The main session owns judgment: the spec, every decision, the final gate, pushes, the PR or MR, and merges. Execution is delegated, a small task excepted. A **small task** changes fewer than 100 lines by your estimate after the survey (added plus deleted, tests included) and creates no new module. A **small change** is a whole change that is one small task: steps 2 to 4 and 6 say what it skips. A task or change that outgrows the size while you write it goes back to step 2 as a larger one. Which agent or model does each delegated job is the user's role assignment for the session. The repository's own instruction files (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`) and its own workflow skill add the repo's commands, gates, and anti-patterns, and win where they differ from this skill.

Skills named below ship in this plugin (`spec-review`, `tdd-testing`, `setup-repo`) or come from the plugins this one installs: `karpathy-guidelines`, `ponytail`, `any-subagent`, and mattpocock-skills (`grilling`, `diagnosing-bugs`, `code-review`, `research`). Load a skill at its step and follow its steps; a skill named in a brief or read about in a summary is not loaded. A subagent's brief tells it which skill to load first, and its report confirms the load. An agent with no Skill tool (an external CLI, a harness that does not load plugins) reads the skill's `SKILL.md` and the files it links, from where the skill is installed, as its first step and follows them; the brief gives the absolute path, and the report confirms the read.

## Steps

### 1. Survey

Read the open issues and PRs or MRs that touch the work. Split code exploration across subagents and keep only their conclusions; give an evaluating subagent its judgment criterion in the prompt ("a refactor needs a concrete pain"), or cosmetic findings mix in. Look up facts yourself or through subagents; the user answers decisions, not facts.

Read the repository's `docs/agents/issue-tracker.md`: it names the forge and the CLI (`gh` or `glab`) that every tracker and review command below uses. A repository with no `AGENTS.md`, `CONTRIBUTING.md`, or `docs/agents/issue-tracker.md` has no rules for this workflow to read: offer the user `setup-repo` first.

Done when you can state what exists, what is missing, and which decisions the user must make.

### 2. Decision questions

Load `karpathy-guidelines`: state your assumptions, lay out the interpretations, define success criteria. Load `grilling` for the design. When the design changes domain terms, use `grill-with-docs` instead; it is user-invoked, so ask the user to type it, and write the glossary changes in a docs worktree as terms resolve.

Load `tdd-testing` and choose the seams under test: the public interfaces where each task's behaviour is observed, one line each on what the seam catches and what it misses. The seams are a design decision you settle (below); where the repository's testing doc or an instruction file names the test file, command, or public interface for this kind of change, cite it. Ask the user's decisions in one compact table (Q | question | options | recommended), one round holding only questions independent of each other; follow-ups wait for the next round. Word each question so "yes" accepts the recommendation. Present where the change goes: the modules it touches, what each gains or loses, before and after. Ask only questions whose prerequisites are settled, and never re-ask a settled decision. Work that needs no decision continues while the questions are open.

You settle a design decision yourself when it leaves the product's core flow and features as they are: search the web for the standard and take the option closest to it that stays extensible and maintainable. Get a spec consultation before the spec only when the search and the code leave the choice open; step 4's reviewer weighs every decision of yours either way. Mark it in the spec as your decision with its source, and record it, with its reason and the alternatives you rejected, where the repository keeps decisions, so the user can trace it after the session is gone. Every other decision is the user's: in this step it goes in the table above; once work is under way, stop there, bring the handoff, the notes, and the recorded decisions up to date, then ask.

A change with no decision of the user's has no table: state your assumptions and go on.

Done when the user says to proceed, or the change holds no decision of theirs. Their decision stands until they change it.

### 3. Spec

You write it, one file per batch, one section per task: branch, worktree path, files and line numbers, the change, the test cases to write at the spec's seams, the commit title, the review tier (step 6). The implementer sees only the spec and the repo, so write what and where. Each test case is one line: the behaviour it pins, and what is broken when it fails. A case that the repository's testing doc says not to test, or that an existing test already fails for, stays off the list. Two tasks that edit one file are ordered: the second starts on the first's commit. Mark each user decision as an owner decision. The mark stays in the spec: an issue, a PR/MR body or a commit states each decision as the decision itself, with no owner-decision label, no note of who decided, and no memory-store decision number. Keep the spec out of the repo.

A small change has no spec file: write its PR/MR body now, with the change, its test cases listed the same way with their seam, the review tier, and the design decisions, each stated as the decision itself. The step 6 reviewer reads it in place of the spec.

Done when every task can be executed without a question back to you.

### 4. Spec review and consultation

Run `spec-review` on the settled spec. It picks the depth from the change, skip included, and its reviewer weighs each decision you settled yourself as an open one: that is the consultation on them. A small change skips this step; where it changes a contract, a wire format, persisted data, or a released config key, get a spec consultation on its design first.

Done when the spec-review result is applied and no row is contested.

### 5. Delegate

Work in a git worktree; the change lands through a PR/MR. You write a small task yourself, by the coding rules below: at that size the brief, the wait, and reading the diff back cost more than the edit. Any larger task goes to an implementer.

The brief is self-contained: absolute worktree path, rule files to read, the spec section, gate commands, commit title, "no push, no PR/MR", and the report form (Summary, Changes, Verification, Notes, in the tracker's language), sent once as the final reply. It carries the coding rules:

- Load `ponytail` while writing code: the smallest complete change, reuse before writing, every caller and test reached.
- Load `tdd-testing` and work by its philosophy: tests verify behaviour through public interfaces at the spec's seams; no implementation-coupled test (mocked internals, private functions, side-channel checks, assertions on the shape of what the code builds) and no tautological one (the expected value recomputed the way the code computes it); vertical slices, confirming each test fails before writing the least code that passes it. The implementer keeps to the spec's seams, and when none fits a task it stops and reports, and you settle one. It writes the listed cases only; a further case it finds needed goes into the report with what its failure would mean, and you add it to the list or drop it. Tests and implementation land together in the `feat:` or `fix:` commit (no separate `test:` commit); a `refactor:` commit is only for a review finding (step 6). A task that changes behaviour but has no unit seam still gets a failing test at one of the spec's seams; it is never skipped.
- Composing files (index, main, factories) only import and wire. One concern per file. Files grouped by feature in sub-folders. The lowest layer that uses a thing owns it. Define once; delete what has no production caller.
- Splitting a large file moves its existing tests with the code they pin, and lists a new case only for public behaviour of the new module that no existing test covers.
- Comments: one line, present tense, only what the code cannot say. Docs: the current state only.
- The repository's commit rules, restated, since a harness default would override them.

A bug goes through `diagnosing-bugs` before any fix; its feedback loops use logs and local or throwaway services, never the deployment. If the spec and the code disagree, the implementer stops and reports; you decide and answer in the same session.

Done when the gates passed and, for a delegated task, the implementer's report is in.

### 6. Independent review

A code PR/MR gets the review of its tier, which the spec names per task, or the PR/MR body for a small change. A tier changed later gets its reason in the PR/MR body.

- **Ship: no independent review.** You read every changed line yourself. All three hold: nothing a user, the backend, or another process can observe changes (a deletion of code with no caller, a rename, a comment, log text, a narrower type, a dependency patch bump); the compiler and the gates prove no reference is left, and the PR/MR body cites the grep or language-server lookup for each caller; nothing touches the contract docs, stored keys, capabilities, IPC, process spawning, or the network.
- **Single: one fresh reviewer** checks the standards and the spec together. The behaviour change stays inside one module with no exchange changed, ships with its red test, and adds no module or interface; or the PR/MR is a pure deletion of a path with nothing replacing it, breaking ones included; or the PR/MR is a small change that does not meet Ship, whatever it touches.
- **Two-axis: everything else.** A new module, interface, or exchange; a contract or transport behaviour change; work across windows; timing or concurrency; native window APIs; security (capabilities, IPC, process spawning, network). It gets the two-axis review from mattpocock-skills' `code-review`: standards (the repo's instruction files) and spec (the originating issue), each by a separate fresh subagent.

Who wrote the code does not set the tier: a delegated PR/MR ships when it meets Ship and you read its diff. The review tier and the runtime evidence (step 7) are decided apart.

Give each reviewer the intent and about five points to check (read timing of dependencies, other callers, whether the test is truly red, rule compliance). The reviewer reads every changed line, translation files included. For each new test it asks what is broken when the test fails and whether an existing test already fails for the same break: a test that is not needed, or repeats another, is a finding to delete. A finding that asks for a test names the break the test would catch.

A documentation PR/MR gets one review, unless all three hold:

- every changed line is prose: docs, glossary, instruction files. No code, config, test, or CI file;
- every sentence it adds is a user decision from the session, or a fact you checked with a lookup and cite in the PR/MR body as file:line;
- the gates pass.

Then it skips review. A docs refresh whose claims were not traced one by one, or a reference doc that describes code behaviour without a citation, still gets its review.

You judge each finding. Fixes go to the implementer's session, or to you when you wrote the change, as new commits; a rejected finding gets its reason in the PR/MR body.

Done when every finding is fixed or rejected with a reason.

### 7. PR/MR and runtime evidence

Push and open a draft PR or MR with the tracker doc's CLI (`gh pr create --draft`, `glab mr create --draft`). Verify what is observable (rendering, DOM state, logs) yourself or through a subagent, by running the real app; ask the user only for checks that need them, as one fixed checklist. A bug fix cites its red test; a behaviour change cites a run log. Evidence not yet gathered is marked pending. Before merging, check each load-bearing claim of the implementer and the reviewers in the code yourself; anything unchecked stays written as unverified.

Ask for merge approval once per PR/MR, and have it cover updates from the base branch and conflicts where both sides only add lines, each merged after the gates pass again. Ask again when a conflict touches the change's own logic.

Done when the evidence is attached, the user approves, and the PR/MR is merged.

### 8. Wrap-up

Delete the worktree and branch, and stop what the work started (see Standing rules). Write a handoff: done, user decisions, remaining work, lessons. After a session or a sprint, ask the user to run `retro` (user-invoked); it proposes, the user decides.

## Standing rules

- What you delegate is execution, never judgment. Use subagents, never a forked copy of the main session, as implementers.
- Respect the user's view, and push back where a standard or a better method says otherwise: name what is wrong or weaker, say why with evidence (a measurement, a `file:line`, a documented standard), and discuss it until the user decides. Agreeing without that check is a failure, and so is retreating from a sound position because the user questioned it.
- Report every side effect on the user's machine: stray clicks, leftover tabs, changed settings, crash reports.
- Clean up what you start. Before a task ends, stop and remove every process, container, port-forward, and cluster object the task or its subagents started (test control planes such as envtest, `docker run` containers, e2e fixtures), and confirm with `ps`, `docker ps -a`, or `kubectl get` that nothing is left. Keep one only when the user asks, and name it in the report and the handoff. A test helper that starts a server stops it on failure and timeout too. Start nothing with a restart policy (`--restart`, `unless-stopped`, `always`) on a shared host without the user's confirmation: one that fails at startup restarts forever.
- Production data and keys change only with the user's explicit confirmation. The user runs key operations; you verify by status codes.
- Issues, PRs or MRs, commits, and code comments follow the repository's language; chat follows the user's.

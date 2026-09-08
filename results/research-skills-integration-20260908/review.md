# Research skills integration

Remote HEAD queried directly on 2026-09-08: default branch `master`, revision
`867d61c2fd50c506b5727067186b5ee4ff120f0d`. The parent pins that commit as the
`research-skills` submodule. 24 unique research skills are linked from each of
`.agents/skills` and `.claude/skills`; all 48 links are relative and resolve to
readable SKILL.md files. Existing local milestone skill is preserved. Duplicate
skill names use the upstream `skills/` entry, with domain-only skills added.
No second implementation is copied; the upstream submodule has no local edits.

The exact user request relayed by the owning coordination task is appended to
`docs/user-instruction.md`. Attribution and current phase are in
`docs/implementation.md`. This Workspace handles eBPFOS only; its parent Git
remote is unchanged. Continue BUILD_AND_EVALUATE with the existing paper and
raw experiments. Integration is a dependency, not an OSDI research result.

Read auto-research-orchestrator and its resume/state-machine reference. The
parent AGENTS.md makes current user authorization and system boundaries explicit
where imported defaults conflict: no scheduler, mandatory-model wait, redundant
review gate, evidence destruction, inflated proof claim or paper migration.
No upstream skill edit or publication was made.

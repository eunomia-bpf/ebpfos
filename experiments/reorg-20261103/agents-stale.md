# AGENTS.md stale-instruction audit

Observed 2026-11-03 on shared `main`. This is a coordinator handoff;
REORG has not edited `AGENTS.md` or any design document. Section names refer to the current file; earlier findings remain below
with their resolved status.

The coordinator has since resolved both findings. Rechecked against the
current file on 2026-11-03; this record does not ask for either change again.

| Section | Earlier finding | Current instruction | Status |
|---|---|---|---|
| Product architecture | Runtime-first ordering conflicted with the AOT rung route | "The AOT image at each configuration rung comes first; the runtime path of the running kernel follows it" | Resolved by coordinator |
| Work rules | Earlier 6 GB memory threshold conflicted with the latest resource instruction | Before a job likely to use more than 8 GB, read `free -g`; below 12 GB available, wait or do other work and retry | Resolved by coordinator |

## Path and tool checks

Every backticked repository document path in AGENTS.md still resolves:
`docs/user-instruction.md`, `docs/implementation.md`, `archive/history/`,
`archive/lessons.md`, `docs/design.md`, `docs/design/README.md`,
`docs/design/changes.md`, `docs/design/verifier-scope.md`,
`docs/design/shared-data.md`, `docs/design/compilation.md`,
`docs/measurement.md`, `docs/paper/`, `docs/reports/` and `formal/design.md`.
The unquoted `docs/testing.md` and `docs/code-map.md` also resolve.
The `tools.eval.whole_image.publication.integrate_remote` implementation still
exists and was used for this lane's publication. No removed executable or
broken moved-path reference was found in this file. The WK STATUS pointer was
in the old README, not AGENTS.md, and has been replaced there.

`archive/lessons.md` is now an index with a "Must read" section, so its instruction
still works. The old implementation detail moved to
`docs/history/implementation-2026-11-03.md`; the current schedule remains at
`docs/implementation.md`, so AGENTS.md needs no replacement path.

The temporary NUMS repair/measurement role exception and the later LIVE
handoff are scoped operator assignments in the live function table. They do
not retire the general MEASURE ownership rule for every other lane.

## Limits and conclusion

This audit checks retired routes, removed tools, moved paths and the directly
superseding resource instruction. It does not propose new policy, interpret
new design changes or certify every older rule. No unresolved retired-route, removed-tool or moved-path instruction was
found in the current AGENTS.md. The two earlier findings above are resolved;
REORG made no AGENTS.md edits. Temporary lane limitations remain scoped
operator instructions, rather than changes to the repository-wide rules.

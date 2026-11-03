# AGENTS.md stale-instruction audit

Observed 2026-11-03 on shared `main`. This is a coordinator handoff;
REORG has not edited `AGENTS.md` or any design document. Line numbers refer
to the audited working file and may shift in later coordinator edits.

| Location | Existing instruction | Current evidence | Coordinator action |
|---|---|---|---|
| AGENTS.md:64, Product architecture | ?Dyn link of the running kernel comes first.? | The current operator describes an ahead-of-time Linux-to-eBPF image. The live function table has complete rung1 Native49/AOT51 and rung2 Native42/AOT45 A/B results; rung3 composition completed at 07:33 UTC with A/B pending. Runtime publication remains a separate unfinished check. README and the shortened implementation schedule now describe that route. | Reconcile the old ordering sentence with the operator's AOT route, using the existing design/change authority. Keep the verified/trusted/native distinction and differential native oracle. |
| AGENTS.md:83, Work rules | Start memory-heavy work when at least 6 GB is available. | This continuation explicitly requires `free -g` before a job likely to exceed 8 GB, and waiting inside the turn if less than 12 GB is available. Node memory is shared. | Reconcile the threshold and its scope with the latest operator instruction. REORG follows the latest instruction now; it has started no large job. |

## Path and tool checks

Every backticked repository document path in AGENTS.md still resolves:
`docs/user-instruction.md`, `docs/implementation.md`, `docs/history/`,
`docs/lessons.md`, `docs/design.md`, `docs/design/README.md`,
`docs/design/changes.md`, `docs/design/verifier-scope.md`,
`docs/design/shared-data.md`, `docs/design/compilation.md`,
`docs/measurement.md`, `docs/paper/`, `docs/reports/` and `formal/design.md`.
The unquoted `docs/testing.md` and `docs/code-map.md` also resolve.
The `tools.eval.whole_image.publication.integrate_remote` implementation still
exists and was used for this lane's publication. No removed executable or
broken moved-path reference was found in this file. The WK STATUS pointer was
in the old README, not AGENTS.md, and has been replaced there.

`docs/lessons.md` is now an index with a ?Must read? section, so its instruction
still works. The old implementation detail moved to
`docs/history/implementation-2026-11-03.md`; the current schedule remains at
`docs/implementation.md`, so AGENTS.md needs no replacement path.

The temporary NUMS repair/measurement role exception and the later LIVE
handoff are scoped operator assignments in the live function table. They do
not retire the general MEASURE ownership rule for every other lane.

## Limits and conclusion

This audit checks retired routes, removed tools, moved paths and the directly
superseding resource instruction. It does not propose new policy, interpret
new design changes or certify every older rule. The two entries above need
coordinator review; no AGENTS.md edits were made.

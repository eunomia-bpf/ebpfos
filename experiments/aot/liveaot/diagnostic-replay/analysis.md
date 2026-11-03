# Avoid repeating rejected AOT proofs for diagnostic traces

Question: why does the repaired full rung-1 source export lose its batch-003
transport, and can the existing loader preserve the real verdict without a
second proof solely to format instruction diagnostics?

Setup: the original complete 2,048-row failed batch, prepared objects and
constant pools are reused. The image is the repaired Native2 capture derived
from the Native49 configuration, not canonical Native49/AOT51. The original
exporter is retained in the raw directory. No Source, compiler, verifier,
JIT rule or kernel image is rebuilt for this check. These are actual source
inputs through the production AOT exporter, not a selected demonstration.

The original BIOS-only serials did not locate the failure before boot: the
shared guest suppresses normal console messages and redirects exporter logs
until completion. The focused 1,200-second diagnostic emits input-ready and
export-start markers, then actual verifier and trusted-retry progress. It
reaches local row 1,088 (`_parse_integer_limit`) in the reverse load order
before the guest transport expires. A same-batch ordinary 3,600-second retry
also remains incomplete; neither supplies a completed set of body verdicts.

A read-only QMP stack during that ordinary retry resolves in its actual
native ELF to `verbose`, `disasm_kfunc_name`, `do_check`, `do_check_main` and
`bpf_check`. The existing exporter forces rejection log level 5, overriding
the shared loader's default 4. After each first normal rejection the shared
loader therefore repeats the complete normal proof solely for the rotating
instruction tail. Level 5 includes `BPF_LOG_LEVEL1`; the upstream verifier
formats every visited instruction and copies its log, even though only the
rotating tail remains. The existing name callback is a direct BTF-ID lookup;
this evidence does not identify a full symbol-table scan.

The repair removes only that exporter override. The shared default 4 still
preserves the first normal error, unconditional failure diagnostics and
statistics, and the actual privileged trusted retry. It changes no proof,
verifier budget, source body, JIT rule or ordinary Linux call path.

| Actual check | Result |
|---|---|
| Full original batch, diagnostic mirror, 1,200 seconds | Incomplete after observed real load/verifier progress |
| Full original batch, ordinary exporter, 3,600 seconds | Incomplete; QMP stack locates verifier diagnostic work |
| Candidate first 64-row transport subset | Export rc 0; every emitted object has export error 0; normal rejection messages/statistics remain at log level 4 |

The candidate uses the existing census exporter to partition **all** original
rows into 64-row transport groups, without a function-name filter. The first
completed group has 22 normal admissions and 42 actual normal rejections
followed by successful trusted exports. Its guest stage takes
17.541375948116183 seconds; this is not an isolated A/B speed comparison.
The candidate also contains the already-committed object-buffer release and
current shared loader/SDK changes. No timing gain is attributed solely to
these three deleted source lines.

At the first publication the entire original batch remained in progress.
That focused subset established no full-batch, AOT boot,
publication, rollback, per-scope or live-replaceable count is established by
this focused export. Canonical AOT51 and the current rung-2 image remain
separate acceptance targets. Raw commands, original binary, both terminal
failures, QMP samples and completed subset receipts are under
`results/live-aot-batch003-diagnostic/`.

## Completed recovery, 2026-11-03

All 32 production transport groups now finish with rc 0. An exact join of
actual load receipts against the original plan retains all 2,048 target rows,
with no missing or extra target receipt and no transport failure. These are
export-plan rows, not a running or live-replaceable definition total.

The expensive SHA/CRC class still reaches the upstream 32,000,000-instruction
budget and returns its actual -7 at 32,000,001 processed instructions.
The integer parser still records its actual 65,537-jump complexity refusal.
Their first errors and statistics remain at log level 4, followed by the
actual successful trusted loads and exports. No budget or proof was relaxed.

The existing outer `tools.aot.census_export --resume` then restores all 2,048
recovered per-object cache receipts without a new guest. Already completed
outer groups use their existing collect path. The standard aggregator ends
with rc 0, an empty transport-failure list and the complete durable manifest:
`/workspaces/nums-inputs/build/repaired-native/aot-inputs/full-export/manifest.json`.
Every referenced object and constant-data file is present. No custom manifest
merger or second pipeline is used. The old incomplete guest directories and
original verbose exporter remain retained.

Raw completion, exact-row join, cache operations and canonical validation are
under `candidate-partitioned/` and `canonical-resume/` in the cited raw root.
The cache-only export phase labels elapsed materialization as `guest_seconds`;
that label does not imply a new KVM execution. Memory waits and a transient
Coder-agent disconnect are retained separately; the original controller
survived and current cgroup OOM counters were zero. No disconnect cause is
assigned from that observation.

Conclusion: the full failed source-export batch is recovered with the shared
logging default, and the complete canonical source-export artifact is handed
off for the existing AOT link and real workload checks. AOT boot, entry
publication, rollback, per-scope selection and the live-replaceable number
remain separate acceptance tasks. No isolated timing ratio is claimed.

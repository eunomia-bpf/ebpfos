# U — effect compiler rules, 2026-10-10

[WK](../wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
`212020Z`: **13,893 compiled / 2,829 own-body admitted / 2,602 closure-complete**
of 20,965; no exclusive U attribution. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Call-scoped LLVM lifetimes for compiler-owned scalar argument packets | **Pending WK.** Frozen `001808Z` replay restores two targeted compilations: `show_stat` (33 packets, **384-byte** stack offset) and core `event_trace_init_fields` (11 packets, **80-byte** stack offset, 221 instructions). `perf_event_ksymbol` and `bpf_is_state_visited` still fail the stack limit; follow-up checks ended. No admission gain claimed. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM. Old packet pass fails this control's stock stack limit; existing ABI suite passes. Original bodies' execution is unmeasured. |
| Typed-object memory model | **0; candidate rejected as unsafe.** Allowed pointer field also admits scalar `7`; no new write/provenance contracts or current-task-only binding. | **64/64** valid `device_is_bound` outputs and **5/5** current-task KOperation + original inlined `task_prio` outputs match separate guests. Writes load-only; global BTF ambiguity remains open. [Combined verdicts](../../docs/idioms/kernel-writes.md). |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../../docs/idioms/per-cpu-pointers.md). |

## Regressions and next WK check

The original **fourteen U loop/store regression bodies are restored** in
completed runs. Active `001808Z` has eight previously admitted GS bodies now
failing compilation; its early checkpoint has six CPU-offset body rejections.
These require a sound per-CPU memory model; restoring arrays would change Linux
addresses. Three other early losses are **not checked**: their load drivers
stop before the source body. The separate `show_stat` compilation loss is
repaired by the packet rule above; WK must measure admission in its next run.
No full run, new loop probe or narrow memory contract was launched.

Of 106 active opcode failures, 104 report RETURNADDR (`opcode: 22`); the
existing frame lowering needs descriptors absent from the canonical pin.
The two other rows also report call-ABI failures. No native replacement or
new memory representation was added.

Raw: `results/u-packet-lifetimes-20261010.tar.gz` (retained `summary.json`),
`results/u-typed-memory-20261010.tar.gz`,
`results/u-current-task-control-20261010.tar.gz`.
Two-function core follow-up: `results/u-packet-core-replay-20261010.tar.gz`
(retained `summary.json`), including the unchanged negative stack result.
State-verifier negative: `results/u-packet-state-replay-20261010.tar.gz`
(retained `summary.json`); fifteen packet sites span nine functions and
do not clear the root's stack failure. No KVM load or execution was possible.
[One-function replay](replay-packet-lifetimes.py) changes only the packet pass
in WK's frozen recipe. Canonical IR/BTF/images are read in place; raw outputs
are compressed and this step's scratch build is removed.
Array-analysis removal: `results/u-percpu-retirement-20261010.tar.gz`
(retained `summary.json`), including the missing-argument and duplicate-global
setup failures. The corrected argument control selects both functions from
one source module; it does not relocate or duplicate per-CPU storage.

[Earlier rounds and the incomplete `init_rt_rq` execution](../../docs/history/2026-10-10-u-imports-rounds.md#status).

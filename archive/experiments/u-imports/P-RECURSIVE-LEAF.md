# One-hop same-build C closure (2026-10-02)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The closed-leaf pass rejects an out-of-cut C slice with any unresolved symbol.
The generic one-hop pass now checks a parent with one unresolved same-build C
dependency, compiles that provider's exact Kbuild IR, and links the slices
only if the complete result has no undefined symbol, indirect call, writable
state, inline assembly, x86 intrinsic, or retained module assembly. It never
rewrites BPF bytecode or binds a native wrapper.

Of 287 prior C candidates, ten parent slices met the one-hop input shape;
they referred to eight distinct providers. One complete closure passed:
`__seq_puts` from `fs/seq_file.c` plus `strlen` from `lib/string.c`. The
other provider slices still expose external references or writable state.
Raw decisions and IR are in `results/u-imports-recursive-leaves-20261002/`.

Replaying the affected `fs/proc/root.c_proc_root_operations` object with the
same P x86-IR input changes its unbound donor edges from 117 to 116:
`__seq_puts` disappears. The retained state table is byte-for-byte equal,
and the outcome remains `unadmitted_state`. Original-import coverage stays
2/2 for this object. Raw baseline/new replay coverage and logs are under
`results/u-imports-recursive-leaves-20261002/{baseline-trial,new-trial}/`.
No new ELF was emitted; no KVM verifier, execution, or takeover claim follows.
Arena compat provides isolation, not verification.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-imports-recursive-leaves-20261002/`, `results/u-imports-multi-root-20261002/`, `results/u-imports-two-deps-20261002/promotions.tsv`, `results/u-imports-two-deps-20261002/coverage-reconciled.tsv`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#p-recursive-leaf).

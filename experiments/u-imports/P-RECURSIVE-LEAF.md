# One-hop same-build C closure (2026-10-02)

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

The compact 37-object replay initially exposed a provider-selection bug: a
closed leaf for `__seq_puts` replaced the full `fs/seq_file.o` IR in the
in-cut `proc_mounts_operations` object and hid six sibling callbacks. The
trial now selects full IR for in-cut translation units. A focused replay
restored `proc_mounts_operations` to its prior 15 resolved imports, 55 donor
edges, and identical state table. Replacing that row in the completed
37-object replay gives 147/346 original imports defined by compiled C, 771
unbound static donor edges (772 before), 29 state stops, five codegen
failures, and three ELFs. `coverage-corrected.tsv` is this explicitly
reconciled table; every other row matches the prior 37-object run except
the one `proc_root` donor-edge removal. Two ELFs are byte-identical to the
prior run; the third has identical `.text` bytes but different debug data.
No new guest run was made; the earlier KVM admission evidence remains about
the two previously loaded typed packages.

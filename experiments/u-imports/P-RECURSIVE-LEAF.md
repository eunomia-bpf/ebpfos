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

The out-of-cut `seq_file.o` provider also supplies `seq_putc` and
`seq_write` to `proc_root`. Discovery now emits one multi-root bundle for
all three selected callbacks and their `strlen` dependency. It verifies the
combined IR has no undefined symbol, writable state, indirect call, or
machine operation. All three closed-leaf rows point at that same bundle;
their selection no longer depends on iteration order. The new bundle replay
again gives `proc_root` 116 donor edges and the same state table. An in-cut
`proc_mounts` replay still compiles its six sibling `seq_file.o` callbacks,
with 15 resolved original imports, 55 donor edges, and the same state table.
Raw bundles and focused replays: `results/u-imports-multi-root-20261002/`.

With discovery widened to at most two direct C dependencies, three more
same-build `seq_file.c` helpers close through `num_to_str` and `strlen`:
`seq_put_decimal_ll`, `seq_put_decimal_ull`, and
`seq_put_decimal_ull_width`. The checked multi-root bundle includes all
three, `__seq_puts`, `seq_putc`, and `seq_write`; it has no unresolved
symbol, writable state, indirect call, or machine operation. Seventeen
parents were examined, using 16 provider names; four parents closed,
including the earlier `__seq_puts` case. Raw:
`results/u-imports-two-deps-20261002/promotions.tsv` and `bundles/`.

A focused `proc_root` replay removes exactly those four donor edges, 117→113,
with the same retained state and `unadmitted_state` outcome. They appear in
no other object's prior donor-edge table. Replacing that one row gives the
explicitly reconciled 37-object table at
`results/u-imports-two-deps-20261002/coverage-reconciled.tsv`:
147/346 original imports compiled in, 768 unbound static donor edges,
29 state stops, five codegen failures, and three ELFs. This is a static
compile-in result; no new KVM verifier admission, execution, takeover, or
runtime `D_L` reduction is claimed.

The follow-on pass initially reported zero candidates because it looked for
the original C slices beside the new result table. The scanner now accepts
`--candidate-slices` for chained passes and fails if that directory is absent.
Reusing the original same-build slices, the three-dependency pass examined
16 parents and 18 provider names; none closed. The remaining candidates end
at external references, writable native state, or a missing same-build C
definition. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`.
The reconciled coverage and KVM results above are unchanged.

The strict zero-undefined closure hides C providers whose next calls are
donor-dependent. With `--allow-donor-frontier`, the same generator includes
only state-free, machine-free, direct-call C slices while preserving their
unresolved symbols as counted donor edges. Two of the 16 three-dependency
parents qualify: `blkdev_issue_flush` closes through `bio_init` and
`submit_bio_wait` but exposes five donor calls; `find_task_by_pid_ns` closes
through `idr_find`, whose `radix_tree_lookup` call compiles in under the
existing `lib` boundary. Both bundles pass LLVM assembly and have no retained
writable state, inline assembly, module assembly, or indirect call. Raw
bundles and frontier: `results/u-imports-donor-c-20261002/`.

Focused x86-IR replays of `fat_file_operations`, `ns_file_operations`, and
`proc_root_operations` compile those original imports: resolved originals
rise 147→149/346. Static donor edges change 768→770: FAT replaces one edge
with five (`bio_associate_blkg`, `blk_status_to_errno`, `complete`,
`submit_bio`, `wait_for_completion_io`); the two PID callers each lose one
edge and add none. The three objects retain the same number of writable
roots and remain `unadmitted_state`; 29 state stops, five codegen failures,
and three ELFs remain in the reconciled 37-object table at
`results/u-imports-donor-c-20261002/coverage-reconciled.tsv`. This is
static compile-in evidence, not a runtime `D_L` improvement or new KVM
verifier admission, execution, or takeover. Arena compat is isolation, not
verification.

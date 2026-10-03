# BusyBox variable wide multiply shift, 2026-10-03

The generic ABI compiler pass now lowers the low 64 bits of an unsigned
`(u64 * u32) >> variable_shift` without an unsupported BPF `__multi3` call.
Two 32-bit limb products form the low and high 64-bit words; guarded shifts
handle 0, 64, and larger shift counts. The rule requires the product and
shift to have no other uses. It changes no kernel or verifier behavior.

Clang/LLVM 18.1.3 built the pass. `opt` verification on extracted
`native_sched_clock` IR removed its 128-bit multiply and shift. A bounded
arithmetic check compared 100,352 edge and randomized inputs with Python's
128-bit result; it is a test, not a proof. In the full selected set the pass
rewrote 12 roots.

The paired full runs used the same 993 functions, matching image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
image-derived KOperation IDs, bindings, frozen committed U machine pass and
form table, and pinned non-U passes. Only the wide-shift rule changed. All
three four-vCPU KVM batches in each run reached `F_GUEST_END`.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Paired baseline | 229/993 | 61/993 |
| Variable wide shift | 229/993 | 61/993 |
| Net change | **0** | **0** |

`update_rq_clock` newly compiled and then hit a stock-verifier rejection for
an unknown synthetic-entry argument reference size. `uprobe_munmap` also
newly emitted an object, while `get_fs_type` and `___task_rq_lock` did not.
The pass reported zero rewrites in those three roots; their object-emission
churn remains unexplained and is not credited to this rule. No previously
admitted root was lost, and no new root was admitted. The current committed U
machine pass raises the paired baseline's compilation count above the older
161/993 pinned-U run; that difference is not this rule's result.

Raw coverage, pass logs, objects, and guest logs:
`results/u-busybox-wide-shift-20261003/{baseline-full,candidate-full}/`.
Regenerated bitcode, assembly, and guest initramfs copies were removed.
These are synthetic-entry load probes, not live BusyBox replacement. Arena
compatibility provides isolation, not verifier admission.

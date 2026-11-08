# Callback record inputs

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain helper calls for open callback record inputs; specialize known stored callbacks before expanding their consumers | Pending WK; two open sorting wrapper graphs avoid imported indirect calls | Not run; existing compiler controls only |

[Key CSV](record-inputs-20261011.csv). Raw:
`results/sc-record-inputs-20261011.tar.gz` (paired C++ queries, captured sources,
commands, compiler controls, first failed mutation assertion and final checks).
Canonical IR/BTF are read in place; no image batch, closure fixture or KVM run.

Of nine WK compilation-loss callers, `sort`/`sort_nonatomic` retain `__sort_r`;
seven other graphs are unchanged. The initial inlining comparison removes
four added indirect calls per wrapper; the full specialization comparison with available sorting helpers
removes twelve per wrapper. Known `groups_sort`/`sort_extable` inputs keep
`gid_cmp` and `cmp_ex_sort`/`swap_ex`, with zero indirect calls in both arms.
This retains real helper obligations and supplies no closed-set permission.
The selected loss callers are outside frozen CORE. Queries materialize only
those callers and their named helpers; the full specialization pair shares
an unavailable-body refusal when planning clones. Final builds use captured
relative headers, excluding concurrent edits. Both host suites and all 32 callback controls pass; they establish no admission.

Completed WK `222602` remains 14,198 compiled / 2,958 admitted / 2,737 closed
of 20,965. APIC read and clock read still retain unknown writes/updates and
block 9,314/9,310 compiled closures (overlapping). Their saved CORE priorities
remain 1,485/1,491 roots. WK recovery, closure movement and execution are pending.

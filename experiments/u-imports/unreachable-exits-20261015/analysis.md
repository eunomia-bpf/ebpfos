# Two missing source exits: one new admission

The complete two-function structural-ending group changes **0 → 1 own-body
admissions and full object loads**, **new 1 / lost 0**, in four paired KVM
loads. Both original structural failures clear. This is the two-root subgroup
formerly normalized as `verifier_limit: processed 0 insns (limit ...)`;
their real earlier error is `last insn is not an exit or jmp`. The diagnostic
and owner rules now retain that error as a U instruction failure. Ordinary
below-budget statistics alone supply no budget diagnosis.

| Original | Before | After | Checked instructions |
| --- | --- | --- | ---: |
| `do_group_exit` (2929) | Body unchecked; missing final exit | `R9 invalid mem access 'untrusted_ptr_or_null_'`, instruction 10 | 10 |
| `__x64_sys_exit_group` (2930) | Body unchecked; missing final exit | Body admitted; complete object loads | 33 |

[Membership](membership.csv), [verdicts](verdicts.csv) and [group counts](groups.csv)
retain all rows. Real support functions remain in the objects. Neither
original exit function is executed, and this supplies no closure, replacement
workload or whole-image gain. `do_group_exit` still needs a proven non-null,
live `signal_struct` input at its source reload; the rule adds no such fact.
V retains that pointer-provenance interface.

The [generic C++ rule](../../../docs/idioms/unreachable-exits.md) runs after
optimization in both the final subprogram plugin and the standalone driver.
Only source-unreachable scalar/void endpoints gain a return. Source operations
and writer tables are preserved. Both complete normalized IR comparisons
allow only these returns and LLVM `noreturn` optimization-attribute removal,
including their debug locations. Each object contains two such endpoints,
the original body and its generated entry. Original before-object hashes
exactly reproduce WK's physical audit; final protected product-plugin objects
are byte-identical to the candidates checked in KVM. The final fixture object
also equals the executed object. The driver hook builds, verifies and emits
a source-no-return scalar control; that control is host-only and unexecuted.

The earlier [valid-terminal counterexample](../../../archive/lessons/noreturn-call-terminal-repair.md)
required narrowing the initial candidate before publication. The final rule
preserves registered `KF_NORETURN` calls, unresolved registrations, traps,
no-return indirect calls and KOperations, including compiled callers of
protected functions. The [three actual sorted ELF registration pairs](native-terminal-flags.csv)
show ordinary flags 64 for `do_exit` and `do_group_exit`, versus 131072 for the
existing terminal. Unknown flag aliases do not establish a returning call.
The initial tool archive retains intermediate binaries of differing versions;
it is setup history, not a coherent final compiler snapshot. The final source
and tool archives are the coherent version used for object-identity readback.
No new KOperation, native binding, kernel change or verifier budget is added.

[Controls](controls.csv) retain **17 function shapes + 8 registration cases**:
existing calls/stores/loops remain, true and unknown terminals stay terminal,
unsupported return types refuse, and a second lowering changes zero exits.
Thirty diagnostic tests also pass. Production annotations **+0, total 1**
(`__percpu_layout.current_task:nonnull`); test annotations **+0**.

Separate real KVM guests compare a private defined-input native C control and
corrected BPF: **2,048 complete records match**, including result, word, flags,
counter and zeroed output ([all records](differential.csv)). The baseline BPF
fails structural load and executes no records. The source-undefined branch
is deliberately excluded from the inputs; the comparison checks preservation
of the defined path, not behavior after undefined execution. The native oracle
runs in a separate Linux guest; no native fallback supplies BPF results.
This bounded execution check supports the IR argument, not a universal proof.

The original group uses frozen WK `20261014T200028Z` codegen inputs, matching
L1 image `51a53f1c3344` / ELF-BTF `8390e5cc1ae1`, four CPUs and 4 GiB. Private
execution uses four CPUs and 1 GiB; separate native image `af0d0727a7a3`.
[Full identities](identities.csv) distinguish the loader, product plugin,
driver, objects, libbpf and images. Canonical IR/BTF/images are read in place;
only two derived objects and their phases are built. No whole-image batch runs.

WK published `221552Z` during this step: 704 compiled / 91 own-body / 78
closure-complete, U 34. Its largest U class is now **ownership, 17 functions**,
still open. `free_uid` and `has_pid_permissions` moved to earlier V trusted
native-argument rejections; neither gained admission. The two new walk-body
losses, `legitimize_links` and `terminate_walk`, remain open with V/U: callback
memory cannot satisfy the generated step's trusted-pointer contract. Their
[saved-object triage](../../../archive/history/wk-runs/wk-walk-admission-regressions-20261015.md)
keeps that stronger obligation and requires source-typed producers and pointer
transport. This rule supplies neither. Current `003254Z` WK acceptance is
pending on another image; the scoped +1 is not transferred to its headline.

The allocator blockers remain unchanged and are not rechecked here:
`pcpu_next_md_free_region` stops on scalar R0 access at 76;
`pcpu_chunk_refresh_hint` stops on the native `pcpu_chunk` scalar-only pointee
check at 35. They require pointer/interface work, not a larger loop budget.

Raw evidence is retained under `results/u-unreachable-exits-20261015/`:
`scope-*` triplets, commands and serial output, both `fixture-*` guest archives,
full before/after IR and disassembly, final compiler/test logs, actual native
ID/flag table bytes, frozen compiler source and tools. The earlier source-only
ownership inspection remains in `results/u-mandatory-native-inputs-20261015/`;
it adds no KVM or admission claim. Both U build trees were removed after evidence commit `4ad86cd96` was
pushed, freeing 57,548,856 file bytes; the final derived tools and source
remain archived ([retirement receipt](retirement.csv)). Raw outputs remain.
Each committed CSV is below 1 MB.

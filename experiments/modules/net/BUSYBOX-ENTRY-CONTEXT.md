# BusyBox caller context and unchanged-link input, 2026-10-03

The M2 set runner now enables the committed generic `u-entry-context` pass.
It composes preemption effects through direct callees and supplies the
diagnostic caller depth needed by unlock operations. The source bodies and
stock verifier are unchanged. When the pass succeeds without reporting a
change, the compiler driver links its original `u.bc` input rather than a
reserialized `context.bc` file. This preserves the no-op path's original
module filename and metadata.

All runs selected the same 993 BusyBox-executed functions and used matching
image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
Clang/LLVM 18.1.3, Linux 7.1.8, frozen plugin/root revision `90eb351a`,
and the same KOperation machine table. Complete four-vCPU KVM guest logs,
objects, coverage, and compiler failures are retained under `results/`.

| Full matching set | BPF objects | Stock-verifier admissions |
| --- | ---: | ---: |
| Target inlining, no caller context or O2 | 249/993 | 76/993 |
| Caller context, no O2 | 247/993 | 79/993 |
| Caller context + O2, normal context link | 250/993 | 88/993 |
| Caller context + O2, original link on no-op | **252/993** | **89/993** |

The first two rows isolate caller context: **-2 compiled / +3 admitted**,
with no admission losses. The new admissions are `_raw_spin_unlock`,
`_raw_spin_trylock`, and `_raw_read_unlock`. The last two rows isolate the
original-link rule under the current O2 default: **+2 compiled / +1
admitted**, with no losses. `___task_rq_lock` and `uprobe_munmap` newly emit
objects, then fail on unresolved external BTF; `name_to_int` newly admits.
All three have empty context-pass logs, so they take the no-op link path.
LLVM O2 was committed separately between these pairs; the difference
between the first and last rows is a combined pipeline change, not a causal
estimate for this commit alone.

Raw paths: `results/m2-inline-ready-20261003/full/` (first row),
`results/m2-context-inline-20261003/full/` (second),
`results/m2-context-final-20261003/full/` (third), and
`results/m2-context-link-20261003/full/` (fourth). Each full run completed
all selected functions and all its four-vCPU KVM guest batches reached
`F_GUEST_END`. The final run loaded all 252 objects across 100/100/52
cases. Generated assembly, guest initramfs copies, and guest filesystem
copies were removed after retaining raw logs and objects to conserve disk.

These are synthetic-entry load admissions, not composed BusyBox execution or
live replacement. `D_L` is unchanged. Arena compat provides isolation, not
verification.

# Native definition parameters across return packing, 2026-10-06

C++ LLVM/libbpf rule `7895b485` retains native parameter types when internal
dispatch lowering changes only the return ABI. Paired stock KVM loads remain
**790 built / 22 accepted**, classes (a)/(b)/(c) **71/45/652** in both arms.
**Zero additional functions move past load or run composed.** The rule fixes
an observed metadata loss; it does not improve this cohort's execution metric.

## Observed origin and rule

The dispatch pass packs a result with an internal status. The arguments and
their original source descriptions remain unchanged, but the whole-function
LLVM signature no longer matches the native BTF prototype. Re-running type
analysis then discarded native parameter facts. LLVM API inspection locates
this loss after dispatch in `__get_file_rcu`, `__page_cache_release` and
`perf_event_mmap`. Candidate inspection confirms that their parameter facts
now survive the later type pass. These are diagnostics, not additional
execution claims.

The shared type pass recovers a definition's parameter contract independently
of its current return. It requires a unique native BTF FUNC with the actual
LLVM function name, an identically named original debug scope, unchanged
parameter count, matching physical argument ABI and matching source parameter
types. Missing source descriptions, declarations, variadic functions,
ambiguous symbols, native signature tags, changed layouts and integer scalar
arguments do not establish this contract. Return facts still require the full
native signature; a status aggregate is not treated as a native pointer return.

The experimental read consumer uses the same parameter analysis. It remains
opt-in and supplies only stock `bpf_rdonly_cast` read authority. Original raw
comparisons, stores and returned values remain. No trusted or writable pointer
authority is inferred. Kernel code, verifier semantics and budgets, and the
upstream classifier are unchanged. There is no source/IR text matching or ELF
rewriting, and no deleted product-path Python generator is restored or called.

## Controlled cohort replay

The frozen completed 6531 cohort has **1,006 roots**, rather than the earlier
110-container/67-scalar snapshot. This step freshly builds both arms for its
remaining **41 container / 24 scalar** roots, largest cluster included first.
The other **941 build outcomes / 725 emitted objects** are explicitly reused.
Both arms load all 790 objects afresh; this is not a fresh whole-cohort build.
All restored objects match the preceding recorded hashes.

Both recipes preserve the protected `db39f5fc` pipeline and the same pre-entry
analysis/read passes. The control uses the recorded `84583b2e` type pass and
read consumer after native global lowering; the candidate substitutes only
the new parameter rule in those two passes.

Of 65 inputs, 28 overlap retained source cuts and 37 are newly extracted by
the protected C++ cut. Six fresh overlapping cuts differ byte-for-byte from
their retained inputs: `__task_pid_nr_ns`, `get_work_pool`, `pid_vnr`,
`select_task_rq_fair`, `wq_worker_running` and `wq_worker_sleeping`. The
differences remain uncharacterized. Both arms use the exact same retained 28
inputs and the same fresh 37, so their comparison isolates this rule.
An initial equality assertion failed before compilation; its raw log remains.
The frozen whole-module inventory avoids a redundant inventory parse. Its
65 source cuts and their hashes are explicitly retained in the cited archive
to preserve this input choice; the large transient whole-module IR is removed.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 71/45/652 | 71/45/652 |
| Container / scalar first failures | 41 / 24 | 41 / 24 |
| Target reads typed / roots with reads | 187 / 27 | 187 / 27 |
| Target functions accepted | 0 / 65 | 0 / 65 |

All 65 pairs have identical executable sections; three have different
non-executable object data. There are no paired verdict or terminal diagnostic
changes. One diagnostic differs from the preceding recorded run in both arms:
`pid_revalidate` reports the same inode −72 access with R7 instead of R9.
The [complete table](btf-definition-parameters-6531-20261006.tsv) retains all
1,006 outcomes and raw terminal messages. Existing residual byte offsets,
unproven scalar storage origins and pointer permissions still require work.

Real composition binds the unchanged 22 admitted objects, exercises **21 clean
providers**, executes **4,534 compiled calls / zero fallbacks**, and finishes
with successful native-equal BusyBox output. `tracefs_d_revalidate` is not
exercised. No changed target runs; the lane's composed gain is zero.

Both instruction audits cover **790 objects / 2,639 functions / 790 published
exits / 50 KOperation sidecars**, with zero indirect-call forms, reserved
register operands or invalid terminals. The legitimate native fatal-bug
no-return terminal retains its native BTF flag. The previous fixes for the
original 30 invalid forms remain at their IR origins; the checker is unchanged.

Nine LLVM API fixtures pass, including changed-return preservation and
idempotence, raw null guards and the exclusions above. Existing pointer and
per-CPU regression suites pass, including 2,000 native join comparisons.
These host checks support the analysis; the execution counts come from KVM.

LLVM **18.1.3**, Linux **7.1.8**, matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`.
Image SHA-256:
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock, use four vCPUs / 2 GiB, reach
`F_GUEST_END`, exit zero and require no console recovery. Four compile workers
are used. Whole-IR preparation/extraction holds the kernel-build lock; no
kernel build or LTO link occurs.

## Evidence and disk

`results/v-defined-args-6531-20261006.tar.gz` contains both effective recipes,
130 newly emitted objects, selected source cuts, pass artifacts/sources,
compiler logs, host diagnostics, all three guest transcripts, complete form
audits and the decision table. Earlier container, enclosing, join and per-CPU
archives provide the 725 reused objects and protected compiler.
Archive: 6,380 files / 107,958,444 bytes; SHA-256:
`6ad83a58919e1f3f82f6068d1627396df7846698147c9f8b0f13ca1f840694ea`. Every file is content-hash checked after packing and
`gzip -t` passes. Completed owned build variants and expanded results are
removed after verification. One active V build root and its 65 source cuts
remain. **End counts: 22 accepted; classes 71/45/652; 21 clean composed;
gain 0.**

# Constant-address pointer reads from complete global records

**Complete saved scheduler offset group: advanced 4, admitted 0, lost 0 (19 functions). Scheduler linked in place: 289/827, new 0.** The wider 34-function check retains all nine fresh admissions. Eight retained originals independently admit again before this change. New annotations 0 (total 1); new hints from inference/Linux annotations/proposals 0/0/0; mutable read promotions 0; inserted failure checks 0.

The generic compiler rule selects the actual pointer cell in a small mutable global record with constant byte addresses. It preserves the original live kernel object, pointer values and NULLs. Its extent comes from the complete definitive allocation, including trailing fields; it does not use the prefix array's declared length as the object bound. Signed indices, full-width scaling and wrapped offsets retain the source's modular address calculation. Each selected path performs one original read, including its volatility and metadata. There is no value snapshot, masking into a smaller array, new lifetime assumption or field permission. Atomic accesses, per-CPU templates, replaceable definitions, arbitrary argument roots, multiple variable terms and large expansions remain excluded. The expansion limit of 32 cells is a compiler choice, not a runtime iteration budget.

All 19 saved variable-offset roots are checked together, plus six priority hubs/allocators and nine core controls, using published argument contracts. The source units are extracted from WK's frozen prepared image; the two recipes differ only in the rebuilt constant-table plugin. Other tools/plugins are borrowed from `wk-open-image-20261018T032107Z`, not represented as a completely rebuilt latest compiler. Both arms use the same runtime358 image/native boundary. Identical ELF/authority pairs share one load: 66 prepared labels need 37 actual loads in one real KVM boot. `_copy_from_user` fails compilation in both arms. All 33 paired authority tables are identical. Only four paired ELFs change, with five transformed read sites (25 cloned IR loads).

| Function | Before | After |
|---|---|---|
| housekeeping_test_cpu | Variable offset into housekeeping | Later variable offset into cpumask |
| housekeeping_cpumask | Variable offset into housekeeping | Untrusted pointer at scalar-return contract |
| housekeeping_any_cpu | Variable offset into housekeeping | Pointer must be referenced or trusted |
| housekeeping_affine | Variable offset into housekeeping | Native affinity_context pointee restriction |

The four old global-record stops disappear; the broader variable-offset first-stop count is 14→11 because one function reaches a different variable offset. Five group members remain unchecked because native externs are absent. A matching cause name alone is not a complete address-shape match. [All original functions and stops](functions.csv), [counts](counts.csv).

The published-interface `task_rq_unlock` control still rejects its untrusted argument in both arms. A diagnostic caller that strengthens an argument to trusted would hide that real refusal. Fresh admissions retained: activate_task, enqueue_task, dequeue_task, deactivate_task, nr_running, do_sched_yield, init_rt_rq, init_sched_rt_class and pcpu_next_md_free_region. The first eight also pass the separate retained-ELF replay on the older admission image; that replay is not a fresh compiler result. [Independent regressions](regressions.csv).

The representative differential runs original native code in a separate Linux KVM boot, then the compiled program in another. All 2,048 records match, including 409 accesses to the tail field and eight wrapping-index variants. The old private BPF program rejects for its variable map offset; the new one admits and executes. Its private record contains pointer representations, including NULL, which are observed as bits and never dereferenced. This tests addresses and values, not kernel-object lifetime or pointer authority. [Every comparison](differential.csv). Host controls cover 24 shapes/185 comparisons; existing pointer-field, pointer-storage and scalar-table controls retain 36/102/61 comparisons. [Checks](checks.csv).

Current priority results on **runtime358**, unchanged by this rule:

- `pcpu_next_md_free_region`: admits already; no new admission or entry claim.
- `pcpu_chunk_refresh_hint`: compiled, unchecked; missing native `pcpu_block_update`.
- `_prb_read_valid`: compiled, unchecked; missing native `desc_read_finalized_seq`.
- `__mod_zone_page_state`: rejects at `bpf_this_cpu_ptr`; its input is an untrusted per-CPU pointer.
- `copy_from_kernel_nofault`: compiled, unchecked; missing native `copy_from_kernel_nofault_allowed`, with a concrete diagnostic.
- `_copy_from_user`: kernel-global binding refuses `__ebpfos_captured_runtime_ptr_USER_PTR_MAX`, whose capture is not immutable after boot.

Newer native registration images must be measured separately; the missing externs above describe this exact image. The top three saved complete scheduler refusal groups remain native argument pointee restrictions (88), unknown reference sizes (57), and lifetime/trust (34), from [WK's compiled/unlinked cut](../../wk-whole-kernel/scheduler-bulk-bindings/gap/analysis.md). Construction, publication, replacement and lifetime still prevent accepting the field-hint PoC. This rule supplies no new read invariant. PoCs #1/#3 remain unaccepted; WK acceptance is pending. Whole-image/BusyBox link gains are also zero; no whole-image batch or original-entry execution is claimed. Selector-branch cost is unmeasured.

Four real four-vCPU KVM boots support this report: retained regression, scoped class admission, separate native differential, compiled differential. LLVM18.1.3/BPFv4; Linux7.1.8#6 images carry the existing typed-store/global-contract extensions and inherited 2,048-subprogram allowance (upstream 256). The 1,000,000 instruction limit and verifier semantics are unchanged. No new kernel operation or kernel change. [Exact source/tool/image identities](identities.csv).

Raw commands, complete verifier logs, failed setup attempts and replay are under `results/u-record-pointer-choices-20261018/`. The first Python orchestration syntax error and fixture-name collision occurred before successful checks and remain recorded. Native execution completed with zero errors, but its tar diagnostic appeared inside the serial payload marker. Recovery accepts that exact diagnostic prefix only, then validates strict base64, gzip CRC, the expected tar member and all 2,048 rows. The compiled guest uses relative tar paths; its complete native-equal output is intact. No arbitrary console filtering or invented retry is counted. One owned build remains until checked archives and this analysis are pushed.

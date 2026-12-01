# Independent global checking lost caller bounds and pointer contracts

A source helper accepted inside a specialized entry can reject when checked independently as a BTF-global function from its own prototype. That prototype may lack the caller's scalar range or the export's retained native pointer contract, even when the source body is unchanged. These require different remedies: caller-context checking for eligible private callees, or accurate independently valid argument metadata for real globals. Neither confers object lifetime or write authority.

## What happened

The October 12 [PM-timer retry prototype](../../experiments/proto/archive/loops/acpi-pm-verified-steps/analysis.md)
passed 1,948 native/sample-replay JIT comparisons with its generated step
checked inside callers. Its extractor then rejected the expected independent
step assertion: LLVM cloning had inherited hidden source visibility. Restoring
default visibility on the new adapter, while retaining its actual record
prototype, gives named independent step successes. The emitted BPF instruction
bytes and loaded sizes stay unchanged; one-/sixteen-call work falls from
202/2,060 to 196/271 processed instructions. Both separate native/JIT pairs
pass. [Earlier caller-checked CSV](../../experiments/proto/archive/loops/acpi-pm-verified-steps/private-step.csv)
and [final CSV](../../experiments/proto/archive/loops/acpi-pm-verified-steps/measurements.csv)
retain the distinction; raw `results/proto-acpi-pm-verified-steps-20261012-02/`
and `-03/` retain actual logs and byte comparisons. Source symbol visibility
is not automatically the new adapter's verification contract. This establishes
no live BPF port operation, device authority or whole-image gain.

The [literal-table comparison/CSVs](../experiments/proto/archive/loops/constant-table-source-peeling/analysis.md)
reencounters the hidden-visibility clone in `lookup_constant` adapters.
The first native/BPF pair completes 2,184/4,368 comparisons correctly, but
its steps have no named independent success. Restoring default visibility
on each new adapter and retaining its actual record prototype gives all
four named step successes, with the same comparisons passing. BPF text and
entry bytes are identical across all five objects, including the rejected
uncut control. Raw `results/proto-constant-table-peeling-20261014-01/` and
`-02/` retain both pairs; the code-comparison CSV keeps the scopes separate.

The on-disk BTF FUNC linkage is global in both pairs. ELF symbol visibility
is hidden/default; libbpf's hidden-global handling changes how that function
is presented for verification. Inspecting BTF linkage alone therefore missed
the relevant input to loading. Actual named verifier logs establish the final
independent checks: generic step work301; three acyclic specializations
424/474/440, unchanged1,000,000 limit. Constant specialization removes saved
cursors at these known literal calls, not the generic original's missing
proof or the query's live pointer/lifetime obligations.

On October 4 [5ad06bb3](https://github.com/eunomia-bpf/ebpfos/commit/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04) corrected the design to keep members global only where they verify independently, otherwise static in caller context. The [11276922 LK report](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md) records the actual pair: `native_send_call_func_single_ipi` and `native_smp_send_reschedule` emitted together, but zero of two admitted as global members versus two of two in their per-function synthetic baseline. Independent checking of the latter received an unconstrained CPU scalar and rejected `value_size=8 off=536870904 size=8` / `R4 max value is outside of the allowed memory range`. The first pinned probe rejected in 140 microseconds; a later two-entry retry still admitted zero and recorded 390 microseconds. Raw `results/lk-component-linker-20261004/{task-global,pinned-final-census,multi-entry-cohort,multi-entry-generic-stubs-pinned}/`. These were an explicit two-member subset under the historical L1 image/flags, not the complete task component, a full cohort census or source execution. [Whole LK global-member and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md), [whole corrected design](https://github.com/eunomia-bpf/ebpfos/blob/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04/docs/design.md).

On October 5 [22e36a0b9](https://github.com/eunomia-bpf/ebpfos/commit/22e36a0b9f2d9724b518547e69d4ffc8531f0faa) moved the retry into C++: two syscall entries call `picked` with fixed array indices, and only that existing member's LLVM/BTF linkage changes from global to static. Roots, imports, already-static members and typed publication boundaries refuse; prototypes, source cache and executable sections remain unchanged. In four-vCPU KVM on GCC 13.3.0/GNU ld 2.42 Linux `7.1.8-00303-g48cdc9785170 #108`, libbpf 1.8 and loader flags zero, the global object rejected with `R2 unbounded memory access`, loading zero of two programs. The static object loaded both programs, reported three admitted source functions and matched 48 fixture test-run comparisons on CPUs 0–3. Its four member copies describe caller-context checking, not four independent source implementations; per-call cost and composed Linux count were unmeasured/zero. [Recovered analysis](../history/data/lk-caller-context-cpp-20261005.tar.gz.md), [guest verdicts](../history/data/lk-caller-context-cpp-20261005.tar.gz.guest-verdicts.csv), [verifier work](../history/data/lk-caller-context-cpp-20261005.tar.gz.verifier-work.csv).

The separate October 5 [compiled-cut run](../history/data/lk-compiled-cut-20261005.tar.gz.md) reproduced the fixture's global rejection and static admission with another 48 comparisons; these are separate runs of the bounded fixture, not additional Linux cases. Compiled selection planned 154 groups/330 members, versus admitted selection's 15 single-member groups, while preserving the frozen per-function baseline. That planning expansion granted no new admission. The actual three-member `cut:_raw_read_lock` stopped in `llc` on `_raw_read_unlock`'s x86 `{@cce}`/`{rsp}` constraints, producing no ELF, load or execution. Neither the fixture retry nor planned copies overcome that source-code-generation barrier. [Planning/stage extract](../history/data/lk-compiled-cut-20261005.tar.gz.measured-scope.csv), [guest outcomes](../history/data/lk-compiled-cut-20261005.tar.gz.guest-verdicts.csv), [failed code generation](../history/data/lk-compiled-cut-20261005.tar.gz.attempts.csv).

On October 5 V observed `avg_vruntime` receiving an untrusted native cfs_rq pointer in its export, then failing the original global body’s generic 256-byte span check against `load_weight`. The C++ metadata rule applied the existing arg:untrusted contract only to uniquely matching original native global definitions with a published admission root. Focused executable sections were unchanged. Full matching KVM moved 7 to 9 admissions among 784 objects: `__x64_sys_rseq` and `sigaction_compat_abi`. In this configuration those bodies already returned ENOSYS or were empty. No field-access recovery or composed execution was demonstrated by these gains. Raw: `results/v-btf-source-globals-20261005.tar.xz`. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Root cause

The synthetic entry and the independent global check supplied different argument facts. The report directly identifies the missing scalar bound. Inference: promoting the retained body to global linkage widened its verification contract without making that wider contract safe. This is separate from the prohibition on global pointer returns. [Whole LK global-member and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md), [whole corrected design](https://github.com/eunomia-bpf/ebpfos/blob/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04/docs/design.md).

Stock global functions are checked from their own argument contracts. A wrapper’s type and provenance facts were not the original global’s emitted declaration. Source/native matching is descriptive, not a lifetime or write grant. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Options and trade-offs

Static linkage retains genuine caller facts, at the cost of repeated caller-context analysis and less independent reuse. Ordinary inlining also exposes the actual controlling source branches while increasing code size and potentially verifier work. A global helper is reusable only if its real interface/body establishes the required bound. Inventing a CPU clamp or changing the table access to gain admission changes Linux behavior unless the source already establishes equivalence; keeping only the synthetic entry hides the independent contract. Generic C++ contract analysis must preserve actual arguments and source effects under unchanged verifier rules. No runtime cost or whole-kernel admission gain was measured for this rejected pair. [Whole LK global-member and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md), [whole corrected design](https://github.com/eunomia-bpf/ebpfos/blob/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04/docs/design.md).

The C++ retry preserves a real private callee's caller bounds; it must refuse an actual typed publication boundary, whose callers need an independently valid contract. This costs repeated verifier analysis without measuring an execution penalty here. Compiler-derived groups expose candidates earlier, with more compilation/diagnostic work, but need the same stock admission and source-complete closure. Their membership cannot replace that obligation or justify hiding unsupported assembly. [Retry scope and refusal controls](../history/data/lk-caller-context-cpp-20261005.tar.gz.md), [compiled-cut stage evidence](../history/data/lk-compiled-cut-20261005.tar.gz.md).

Inlining or making a helper static can preserve caller facts but changes verification structure and needs real linkage justification. Keeping the actual global body and emitting its uniquely matched stock untrusted contract preserves the source ABI without instructions, at metadata-analysis effort. Guessing by inherited names could tag compiler adapters incorrectly. Skipping ambiguous types is conservative with lower coverage. This fits today’s accurate typed globals and stock checking, but proves neither trust nor mutability nor speed. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Decision and rule location

The design used global members when independently admissible and static members when caller context is required. [Design Loading and linking and Measurement](../../docs/design.md) owns that distinction and requires the actual full closure; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes weakened checking and structure-hiding repairs. The two-member rejection was retained honestly; general source-range transport and complete compiled task closure remain **open**. [Whole LK global-member and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md), [whole corrected design](https://github.com/eunomia-bpf/ebpfos/blob/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04/docs/design.md).

The rule required actual LLVM symbol/debug identity, unique native FUNC/record, matching ABI and parameter index, and published entry; conflicting graphs remained unavailable. [Design Types and layouts/Verification](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own accurate source contracts and real admission. The described boundary loss was repaired in scope; general typed source closure remains open. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Notice it early

Compare the same helper as global and static, with its actual unknown arguments and real callers. Find the branch or operation establishing the index bound, and inspect whether that fact reaches the independent check. Report synthetic root admission, independent member checking, final program load and execution separately. [Whole LK global-member and multi-entry record](https://github.com/eunomia-bpf/ebpfos/blob/11276922002b5b2c9c12688296fba8fa012a8aa8/experiments/lk-component-linker/STATUS.md), [whole corrected design](https://github.com/eunomia-bpf/ebpfos/blob/5ad06bb3e2511ffec8b9a4c37fe7550a0b287c04/docs/design.md).

Check that a retry changes only eligible private-member linkage, and compare actual guest load records with host planning counts. Keep expected-return inputs and guest exit codes separate from observed comparisons. A Linux cut failing before ELF emission remains a compilation problem even when the analogous fixture loads. [Caller retry](../history/data/lk-caller-context-cpp-20261005.tar.gz.md), [compiled-cut failure](../history/data/lk-compiled-cut-20261005.tar.gz.md).

Inspect parameter tags on both the export and original global after full lowering. Keep read-only write failures and empty/configured-away bodies separate from evidence of useful memory access. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Native-set contracts, 2026-10-12

`results/sc-native-set-20261012/final.verifiers.tar.gz` preserves the original
`prb_read_valid` global calling the registered native `_prb_read_valid`.
Independent verification supplies `untrusted_ptr_printk_ringbuffer`; the call
rejects with `R1 must be referenced or trusted` after 11 instructions. Importing
the actual native prototype resolves the dependency but supplies no trust to
the caller. Earlier controls naming `contig_page_data` and `printk_rb_static`
stopped in libbpf because those native BTF VAR records were absent; they do not
demonstrate a verifier trust verdict (`first.serial.log.gz`). Preserve these
distinct failures and require an actual initialized, trusted producer before
claiming those callers load. The list's enum sentinel also describes an index
boundary, not an argument bound: the native zone update now receives a checked
maximum of `NR_VM_ZONE_STAT_ITEMS - 1`, resolved from its actual image BTF.

The [October20 group-reader counterexample](../experiments/rt-live/group-query-batches-20261020/analysis.md) retains three source-body admissions but no live reader binding. Balancing the native entry's RCU interval required bringing generated checked-read failure paths into that interval; the resulting complete object exposes `ptr_group_info invalid variable offset` on its flexible array. The attempt is withdrawn. Re-outlining that access to hide the refusal would not establish the missing container/range obligation. Native-fallback permission checks and diagnostic host controls earn no compiled-entry credit; the raw replacement failures remain available to the compiler workstream.


The October27 [low-level native link PoC](../archive/experiments/u-linking/low-level-20261027/analysis.md) encounters the same inherited hidden visibility when making named native program bodies. Native ELF binding and BTF function linkage are separate: after the versions become global ELF symbols, pahole still emits static BTF functions. The existing source-prototype completion pass therefore matches each version’s BTF linkage to its one actual global ELF body, after the source-body and ABI comparison. On the earlier image it changes six global bodies and leaves all six local bodies unchanged. The loader trace, initial failed assertion about those bindings, corrected per-symbol comparison and guest outcomes stay in the experiment’s raw evidence; metadata preparation alone is not execution.

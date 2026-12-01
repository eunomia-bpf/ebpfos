# A const scalar pointer did not describe a native function's buffer extent

Constness prevents writes but does not bound how far a native callee reads. A registration accepting one scalar pointer can give the stock verifier a smaller argument span than strlen, strcmp or a bitmap scan actually uses.

## What happened

The 2026-10-04 U bounds audit removed six unsized imports from its generated set, requiring actual BTF __sz/__szk pairs or __str suffixes for scalar/void buffers. Deferred scalar calls filled the eighteen-ID capacity. Paired exact-source four-vCPU KVM runs remained 872 emitted/223 admitted with no meaningful verdict change; this was a contract correction, not coverage gain. RCU pointer tags retained their separate flags. Raw: results/u-register-audit-20261004/, with non-LTO diagnostic images excluded. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/CUT-BOUNDS.md).

The [recovered registration audit](https://github.com/eunomia-bpf/ebpfos/blob/0877c930da87c4022c922d35638e038f947951f3/docs/history/data/u-register-audit-20261004.tar.gz.md) now retains all four saved image arms. The two canonical-LTO tables each contain 872 objects and the same 223 successful legacy-load IDs; the separate non-LTO diagnostics each contain 872/222. The [coverage CSV](../history/data/u-register-audit-20261004.tar.gz.coverage.csv) keeps those arms distinct. Both LTO [operation-ID tables](../history/data/u-register-audit-20261004.tar.gz.operation-ids.csv) have fourteen identical image-local pairs, but an operation ID supplies no native-buffer extent. The complete [diagnostic delta](../history/data/u-register-audit-20261004.tar.gz.diagnostic-delta.csv) contains only two message changes: watchdog output interrupts `finish_fault`'s tracepoint relocation and `proc_pid_instantiate`'s missing-extern text; their failure classes do not change. These recovered observations strengthen the same-result contract correction, without claiming a new load, native-call execution or composed workload.

## Root cause

The whole bounds report identifies const-pointer registration without a length contract. Inference: readonly access was treated as sufficient spatial authority. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/CUT-BOUNDS.md).

## Options and trade-offs

Using actual size/string contracts preserves the source callee's access extent at registration-analysis effort. Inventing a length or accepting const alone loses Linux memory semantics and can overstate stock safety. Compiling the actual callee exposes its traversal to the stock verifier but requires complete pointer/bounds work. The native registration route is retired today; the same distinction supports typed compiled arguments. No runtime speed or composed gain was measured. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/CUT-BOUNDS.md).

## Decision and rule location

Unsized buffers stayed deferred and the generator did not invent ownership/length facts. [Design memory and Verification](../../docs/design.md), [typed memory model](typed-memory-model.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require real bounds and unchanged stock semantics. Complete compiled string/buffer closure remains **open**. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/CUT-BOUNDS.md).

## Notice it early

Test a const scalar pointer whose callee reads multiple elements, an explicit size pair and a string contract. Inspect the actual callee access pattern and emitted registration, not only pointer mutability. [Whole U bounds comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/archive/experiments/u-imports/CUT-BOUNDS.md).

The October 12 [shared copy-hub readback/CSV](../../experiments/v-verifier/NOFAULT-HUB-20261011.md) distinguishes a kfunc size contract from a compiled global's argument contract. The actual `_copy_from_user` and `copy_from_kernel_nofault` both have two pointer registers and a separate 64-bit byte count. Global `btf_prepare_func_args` resolves a fixed `mem_size`; `check_kfunc_mem_size_reg` handles kfunc `__sz` pairs separately, checking reads and writes. Renaming a global parameter or adding a length annotation does not establish the caller/body relation. A user-address word supplies no kernel dereference authority. That readback preceded the maintainer’s October 12 approval. [Sized-buffer controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) now checks global callers with the shared kfunc size machinery. Independent bodies receive opaque pointers and can forward only the unchanged base/count to a size consumer; direct dereferences stay rejected. The final 29 controls cover extent, readonly, nonempty NULL and untrusted-provenance refusal, with 8,192 separate-native REP matches. Copy-hub and containing full-image admissions remain pending. Raw: the cited compressed buffer-contract follow-up.

The October 12 [buffer suffix control/CSV](../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md) retains the original base/count when lowering `[size-left,size)` to one REP STOSB. Its consumer checks `offset<=size` before `count<=size-offset`, fences before address formation, and returns no pointer alias. Caller size/readonly/NULL checks remain shared; direct callee accesses stay forbidden. Seven executed windows check every caller byte, including overflow and out-of-span no-access results. This is an instruction operand window, not a new pointer/count verifier analysis or a copy-hub fault-path proof.

The same consumer audit finds that `size-left` alone permits a valid signed write before an interior base: `size=1,left=2` can write two bytes at offset -1 inside a larger object. A generic unsigned subextent proof or dominating unsigned condition must establish `left<=size` before choosing the window opcode. The corrected host control excludes the unguarded signed input and admits its source-guarded counterpart. LLVM 18’s ScalarEvolution query also fails to establish `n/3<=n`; exact unsigned nonexpanding operations supplement that query. Unknown call results remain unmatched, including the current copy-hub suffix; instruction safety does not supply source equivalence.

The [unsigned result-bound step/CSV](../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) proves every reachable return of the actual translated REP body is at most its count input. Modular pointer/count conservation alone cannot prove this: guarded decrements need no-underflow and edge-checked PHI positivity; qword reconstruction needs the exact quotient, tail and REP residue. Twenty-nine host cases include five refused mutations of the real body. The consumer follows the real protected target and both aggregate-result arms; changed inputs, overwritten counts and an unknown target refuse. A parameter attribute carries the numeric fact through extraction and ordinary dead-argument removal, without supplying a verifier range, pointer extent or termination proof.

The October 12 [native-window check/CSV](../archive/experiments/sc-static-calls/NATIVE-USER-WINDOW-20261012.md)
finds a second consumer of the same extent: kfunc stack liveness treated
`strncpy_from_user`'s destination as one character while admission used
`arg:sz:2`. A count already narrowed to 0–16 then rejected because the upper
initialized stack slot was poisoned by dead-code elimination. The liveness
reader now uses admission's count-index parser, retaining exact constant
spans or the existing conservative stack span for unknown counts. The
unchanged object admits at 14 processed instructions; negative and unknown
signed counts still reject at eight. No initialization, bounds, provenance
or budget check is removed. Both KVM attempts remain compressed under
`results/sc-native-user-window-20261012/`; this diagnostic is not a source
caller or whole-image admission gain.

## Unchanged forwarding recurrence, 2026-10-13

[Forwarded buffers/CSV](../../experiments/v-verifier/FORWARDED-BUFFERS-20261013.md) finds that `copy_from_bpfptr` forwards its destination and count exactly to both declared native copies, but its logical count ordinal differs from the physical ordinal after source-structure splitting. The generic rule reads whole-value debug bindings and retains `arg:sz:3`; each real caller must prove the extent. Address-only consumers receive scalar values, preserving the logical prototype separately. The non-null address variant refuses projection rather than dropping its precondition. Four positive/twelve refusal host controls, unchanged scoped instructions and 2,048 separate-native pairs pass; containing WK admissions remain pending. Raw: `results/v-buffer-forward-20261013/`.

## Opaque records versus byte spans, 2026-10-13

The bulk selector had also rejected every flexible record, blocking the declared
FPU-state boundary on 845 previously reported BusyBox paths. Source readback
finds that `get_kfunc_ptr_arg_type` and `__btf_type_is_scalar_struct` reject the
plain-memory fallback for zero-length arrays. Its remaining record path checks
non-NULL trusted/referenced pointers and actual kernel BTF identity through
`process_kf_arg_ptr_to_btf_id` / `btf_struct_ids_match`; local BPF allocation types
cannot match that vmlinux identity. This existing opaque-object contract supplies
no byte-span length or direct flexible-tail access. Callers still owe the
object's construction, lifetime and execution protocol. Removing the selector's
blanket record refusal therefore differs from accepting an unsized byte buffer.
[Bulk record handoff and CSVs](../../experiments/p-asm-files/native-objects-20261013.md)
process all 187 declarations: five additional registrations, 57 remaining
preparation failures, three positive/four refusal host controls and one owned
KVM registration boot. Eleven retained caller bodies gain twelve native call
sites; original admission remains WK. No kernel argument check, Linux body,
byte-count contract or verifier budget changes. Raw is compressed under
`results/p-native-objects-20261013/`.

The [2026-10-17 scheduler class/CSVs](../experiments/p-asm-files/native-readonly-bodies-20261017/analysis.md) compiles actual closed read-only C bodies instead of inventing an unsized native pointer's extent. All77 class members are screened together;one byte-comparison call matches,76 definitions remain unchanged. The native-interface stop clears but the original still rejects at a scalar dereference. The actual imported C code matches its native-C oracle over4,096 complete eBPF KVM cases;this is not scheduler activation. Explicit contracts,unknown calls,writes and ambient storage remain excluded.


The October19 [scalar-pointee class/CSVs](../experiments/p-asm-files/scalar-pointees-20261019/analysis.md) distinguishes representation from native caller capacity on all39 affected entry candidates. Exact saved/native scalar and enum descriptions advance37 host entry checks without changing executable instructions,authority or argument tags. All37 actual entry loads still reject bounds:char1 cannot justify writes at+9/+13,and word8 cannot justify a second access at+8. Common source38 admissions used the original larger buffer contract;they do not admit the changed native interface. No entry executes or links. Proving native callers supply the required larger buffer remains a separate obligation.

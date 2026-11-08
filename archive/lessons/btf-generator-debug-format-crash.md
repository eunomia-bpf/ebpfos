# BTF generation crashed with the default debug format

A kernel compiler build can reach BTF generation and crash in the debug-information tool. Disabling BTF would bypass that tool failure while removing type information the BPF tooling needs.

## What happened

The [June 13 infrastructure report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-makefile-kvm-infrastructure-implementation.md) records pahole v1.30 segfaulting during BTF .tmp_vmlinux1 with CONFIG_DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT. Selecting CONFIG_DEBUG_INFO_DWARF4 while retaining CONFIG_DEBUG_INFO_BTF let BTF generation and BTFIDS complete; the modified kernel then booted its smoke workload. Products were `.build/kernel/vmlinux` and `.build/kernel/arch/x86/boot/bzImage`. The report gives no separate raw archive for the first generator crash and establishes no stock compilation result.

The committed fragment corroborates the selected workaround: [b3f3e450's complete 20-line configuration](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/configs/kernel/x86_64_phase1.config) disables the no-debug-info choice and requests DWARF4 together with BTF. Its [kernel Makefile](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/mk/kernel.mk) constructs x86_64_defconfig, merges that fragment, runs olddefconfig, then builds bzImage. `kernel-config` checks effective BTF and BPF syscall/JIT settings; it does not itself assert the effective DWARF choice. Thus the fragment records intended input, while the [implementation report](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-makefile-kvm-infrastructure-implementation.md) supplies the claimed successful generator stage. This audit did not recover or rerun the initial failed build.

The [whole survey](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-makefile-kvm-infrastructure-survey.md) identifies BTF/debug information as a prerequisite for the planned libbpf CO-RE workflow and warns about generator availability. The build prerequisite only checks that pahole is on PATH. Inference from that check and the subsequent recorded crash: finding the tool did not establish that it could consume this build's debug information. The report names pahole v1.30, but gives no diagnosed failing record, stack trace, reduced input or comparison with another pahole release; it also does not establish the numeric DWARF version produced by the toolchain-default choice.

## Root cause

The October 10 [MC handoff/CSV](../../experiments/p-asm-files/BATCH.md)
records a different producer failure: upstream pahole 1.31 completed an LTO
image with optional `global_var`, but six DATASEC records overlapped. Examples
include duplicate `init_uts_ns` and an allocation described past the next
variable. Linux reports `BPF: Invalid offset`; direct loads report malformed
in-kernel BTF with zero instructions processed. Re-linking with standard
Kbuild BTF features (without optional global VAR emission) preserves the
canonical kernel configuration and admits the trivial controls and family.
This scopes the repair to the tested image: global VAR producer correctness
remains open. No verifier check was changed, and the removed native metadata
producer was not restored. Evidence: `btf-overlap.log`, `probe-btf-kvm.log`,
`btf-standard.log`, `probe-standard-kvm.log` and build commands under
`results/p-configured-handoff-20261010.tar.gz`; adjacent handoff CSV retains
the counts and final verdicts.

The observed failure was in pahole consuming the default compiler debug format. The exact pahole defect was not diagnosed; a debug-format compatibility explanation is inferred from the successful DWARF4 rerun.

## Options and trade-offs

Using a supported debug format retains BTF at small configuration effort, but changes debug encoding and should be recorded. Updating/debugging the generator may retain defaults with more toolchain effort. Disabling BTF is cheaper but can break typed BPF loading/tooling and does not fix the generator. These choices change build metadata, not Linux runtime semantics or stock verifier budgets; the failed build supplies no performance result.

Retaining BTF fits today's [typed compilation and memory model](../../docs/design.md): BTF carries layouts, prototypes and pointee information. Reproducing or upgrading the debug-information tool can resolve the underlying defect, with additional build effort; the DWARF4 workaround restored the historical build without identifying that defect. Disabling BTF removes the failing stage but also the intended type-information output. No comparative build time, binary-size or runtime cost was retained in the [June report](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-makefile-kvm-infrastructure-implementation.md), so those trade-offs remain qualitative.

## Decision and rule location

The historical build used DWARF4 with BTF retained. The exact pahole defect remains historically open. The [then-current design](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/phase1_design.md) was a native VFS extension with an eBPF policy, so its reported smoke boot must not be counted as today’s compiled Linux kernel or a stock-verifier admission result. [AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) own unchanged admission semantics and real tool identities; [design P4/Measurement](../../docs/design.md) owns configured source/toolchain evidence.

## Notice it early

The [October 11 typed-area control/CSVs](../archive/experiments/u-imports/percpu-area-20261011.md)
reproduces optional `global_var` DATASEC overlap (`init_uts_ns` duplicate
range) in `results/u-percpu-area-20261011/first/dmesg.gz`. Standard supported
Kbuild features, excluding that optional producer, repair kernel BTF without
changing validation. The separately attempted full-section alias also needed
a non-overlapping DATASEC description; the [DATASEC lesson](btf-datasec-pointer.md)
owns that distinct repair. Final KVM controls admit three valid cases and
reject six; 1,024 effects match native. Read the first kernel BTF error before
attributing zero-instruction failures to a pointer rule.

Keep the first failing build stage and tool version. Distinguish debug-information generation from C++ compilation and BPF admission before changing a type-information requirement. Inspect the merged `.config` and the exact producer stage, since a requested fragment and an available executable do not establish completed BTF generation. This is an early diagnostic suggested by the observed failure, not a new gate or an executed control.

The [October 11 WK descriptor readback/CSV](../history/wk-runs/wk-typed-store-image-743b4ca42.md)
also distinguishes a display consumer from the completed producer. On the same
generated ELF, `pahole -F btf -C __percpu_layout` prints the selected structure
and exits zero with both tools: system v1.25 emits 488 `Unknown kind 17`
diagnostics; the build's v1.31 emits 131 `BTF_KIND_DECL_TAG for unknown BTF id`
warnings. Exact arguments, versions, counts and complete compressed stdout/stderr
are retained in `results/wk-typed-store-image-743b4ca42/pahole-displays.json.gz`
and its named streams. The warning source was not diagnosed. A zero display
exit therefore does not establish complete declaration-tag handling; these
host warnings alone do not establish malformed in-kernel BTF or a verifier
rejection. WK retains the unchanged configuration and actual descriptor BTF
for the pending compiler/loader and KVM measurements, without removing tags
or weakening their contracts.

The [ef7172974 readback/CSV](../history/wk-runs/wk-typed-store-image-ef7172974.md)
reproduces the same two display counts on the later completed caller-repair
image, with both selected-structure displays and zero exits retained. WK keeps
these warnings separate from the pending KVM verdicts on that image; changing
the verifier's literal-NULL check did not resolve the display diagnostics.

## C++ orchestration debug types, 2026-10-15

The [checked-dispatch PoC/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md)
records pahole 1.25 returning 1 on C++ template/reference DWARF, including
`Unsupported DW_TAG_reference_type(0x10)`. Keeping debug information on the
original C functions and generated C entries, while building the C++ host
orchestrator without debug, permits BTF generation. The final eight-signature
host comparison passes; neither attempt runs KVM. The archive retains
`native-btf.json`, `native-btf-2.json` and the final commands/streams.

The [scheduler dispatch check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-20261015.md)
finds a different invalid description in the same toolchain: an enum's unnamed
DWARF integer base makes pahole emit `INT (anon) Error emitting BTF type`.
Give that base its ordinary signed/unsigned C spelling at the original width;
the enumeration retains its own name, values and nominal identity. The actual
scheduler entry object then encodes successfully. The failed object/streams,
repaired DWARF/BTF and enum control remain in the report's raw archive.

## Native diagnostic object descriptions, 2026-10-15

The [call-cost study](../experiments/proto/archive/performance/admitted-call-cost/README.md)
records a module producer failure with mixed native LLVM/GCC debug input:
KVM rejects `Trial.cell type_id=0` and module loading returns EINVAL before
any program admission. Removing unnecessary debug information from the
extracted native timing object, while retaining the module's C interface BTF,
allows module validation and the later complete timing runs. The precise
generator defect is not isolated; this is no evidence that ordinary typed
entries can discard their descriptions. Original module/input objects, BTF
rejection and final commands remain under
`results/proto-admitted-call-cost-20261015-01/`; the failed setup supplies no
function verdict or performance result. No verifier check or budget changes.

The [wide-dispatch ABI check/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-WIDE-ABI-20261015.md)
also retains an LLVM 18 build failure from treating a `DITypeRefArray` iterator
as random access (`begin()+1`). Indexed traversal compiles and preserves the
original logical witness alongside the changed native argument layout. The
failed compiler stream and complete passing source snapshot are archived.


The [single-record dispatch check/CSVs](../archive/experiments/sc-static-calls/IMAGE-RECORD-CALL-ABI-20261015.md)
repeats a producer-input distinction: compiling the C++ host driver with `-g`
puts template/reference DIEs into pahole's input. Encoding stops on
`template_type_parameter`, `GNU_template_parameter_pack` and
`DW_TAG_reference_type`, before any host comparison. Compile only this C++
orchestration driver with `-g0`; preserve the original C fixture and generated
witness debug units, whose actual FUNC BTF is the guard's type proof. The final
six-case host comparison passes, including refusal of a same-register wrong
record. Failed and corrected commands remain in
`results/sc-call-registers-20261016/evidence.tar.gz`; ordinary typed native
interfaces still require their complete descriptions, and no guest ran here.

The [task revocation/CSV](../experiments/v-linking/task-revocation-20261024/analysis.md) finds two empty-base failures in ordinary zero-argument module kfuncs. Libbpf classified a split BTF with start_id1 as a base, losing its void function prototype during distillation; classify it by its actual base pointer. The host empty-base control then passes while its nonempty-base control stays passed. KVM next maps a real module kfunc id to VOID because the kernel initializes its implicit VOID slot only when a first physical type exists; initialize that slot for an empty distilled base too. The module then loads with unchanged BTF annotations, deduplication, sorting and verifier checks. The unsuccessful restrictions on split canonicalization were removed; raw host backtrace and rejected KVM attempts remain under results/v-task-revocation-20261024/.

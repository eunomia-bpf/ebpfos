# Generated call declarations need their emitted BTF description

A compiler-created external call can have a valid LLVM name and function type while lacking the emitted BTF declaration the loader needs. Correcting that declaration resolves a compiler/linking obligation; it supplies no pointer authority for the source caller. [October 2 repair](https://github.com/eunomia-bpf/ebpfos/commit/1c8a2f4e423887f8ec0835b83b80d6fb9fb167f2), [retained attempts](../history/data/p-port-busybox-20261002.tar.gz.md).

## What happened

On October 2 at 21:49 UTC, [1c8a2f4e](https://github.com/eunomia-bpf/ebpfos/commit/1c8a2f4e423887f8ec0835b83b80d6fb9fb167f2) added exact eight-bit port forms and described their generated declarations with `.ksyms`, actual byte/port argument types and a debug subprogram before BTF emission. Missing compilation-unit metadata remained a fatal compiler error. The [whole matching-image report](../archive/experiments/p-planner/io-port/STATUS.md) records Clang/LLVM 18.1.3, image `9ca0983c…`, 1,030 trace-selected functions and real four-vCPU KVM loads. Emission changed 109→111, while admission stayed fifteen. Only `io_serial_in` and `io_serial_out` changed: both emitted, then rejected the synthetic scalar-zero device pointer. No port call executed. Raw: `results/p-port-busybox-20261002/`.

The October 10 [recovery publication](https://github.com/eunomia-bpf/ebpfos/commit/7ac200cdc055b4ca6b2eea850ef06e85ed408c2b) preserves the earlier emitted objects' unresolved-external-BTF comparison separately from the later paired guest. Its [diagnostic CSV](../history/data/p-port-busybox-20261002.tar.gz.diagnostics.csv) records resolution to read/write IDs 29634/29635, followed by scalar-access rejection after four/five processed instructions. Its [per-function CSV](../history/data/p-port-busybox-20261002.tar.gz.outcomes.csv) retains both complete cohorts and identical admitted names. This is historical selected-source evidence on the configured image, not today's whole-image stock admission or a compiled-kernel boot. [Recovered scope and identities](../history/data/p-port-busybox-20261002.tar.gz.md).

## Root cause

The IR declaration's name and LLVM prototype did not supply its loader-visible external-call description. The [compiler repair](https://github.com/eunomia-bpf/ebpfos/blob/1c8a2f4e423887f8ec0835b83b80d6fb9fb167f2/tools/componentizer/plan/x86_ir_pass.cpp) creates that description before emission; the later guest resolves it. Inference: declaration creation and metadata emission had been treated as the same step. The recorded earlier/later attempts do not isolate every other image or pipeline change, and the subsequent pointer failure is a different obligation. [Both attempts](../history/data/p-port-busybox-20261002.tar.gz.md).

## Options and trade-offs

Carrying the true declaration through LLVM costs compiler metadata work and preserves the actual byte/port widths and observable instruction. Guessing a compatible signature can change argument/result meaning; repairing emitted bytecode would conceal a compiler responsibility. Inlining ordinary source callees may remove some call boundaries, but cannot eliminate required port I/O. A loader-resolved call still needs the stock verifier's real caller contract. The paired diagnostic measured no runtime latency, and its two emission gains supplied no admission gain. [Actual lowering and declaration types](https://github.com/eunomia-bpf/ebpfos/blob/1c8a2f4e423887f8ec0835b83b80d6fb9fb167f2/tools/componentizer/plan/x86_ir_pass.cpp), [matching-image outcomes](../archive/experiments/p-planner/io-port/STATUS.md).

The historical native-effect interface is retired. Today's [design KOperations and Compilation](../../docs/design.md) requires faithful per-instruction lifting and typed compiled calls, with operating-system policy in compiled code. Reusing a multi-instruction native helper could reduce initial compiler work while violating that boundary; correct C++ lowering retains the required operation and its real emitted call description. No verifier rule, budget increase or redundant admission gate follows from this metadata problem. [Current safety invariant](../../CONTRIBUTING.md), [historical route limits](../history/data/p-port-busybox-20261002.tar.gz.md).

## Decision and rule location

The historical pass attached `.ksyms` and debug function types before BTF emission. Today's [design Compilation and Loading and linking](../../docs/design.md) owns faithful emitted interfaces; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures and unchanged stock checks. The recorded declaration defect was repaired, while faithful compiled device-pointer/caller closure remains **open**. This lesson does not restore the native effect route. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/1c8a2f4e423887f8ec0835b83b80d6fb9fb167f2), [later pointer failure](../history/data/p-port-busybox-20261002.tar.gz.md).

## Notice it early

Inspect generated declarations in final emitted BTF and distinguish unresolved-call linking failure from later verifier refusal. Preserve both attempts, actual guest identities and admitted function names; successful call resolution is no source-body admission. [Retained diagnostics and cohorts](../history/data/p-port-busybox-20261002.tar.gz.md). The [registration lesson](bootstrap-btf-call-registration.md) and [executable-address lesson](btf-did-not-supply-kfunc-address-resolution.md) describe separate prerequisites after type description; neither supplies pointer authority.

## Declared native imports, 2026-10-12

The scoped native-set compiler initially refused `_prb_read_valid` because
LLVM represented its internal source call as `fastcc`, although all four
parameters and its boolean result match the actual native FUNC_PROTO. Exact
direct C/fast calls can normalize the outgoing convention to C while preserving
the caller, operands and attributes. Address-taken fast calls, required tail
calls and ABI-changing attributes still refuse. Evidence:
`results/sc-native-set-20261012/prb-import-first.log.gz` and
`host-native-final.log.gz`.

Actual native imports also expose valid bodyless declarations with `arg:sz`
contracts. `lowerBufferMovWindows` attempted CFG analyses on those declarations
and crashed while compiling the original `get_timespec64` and `romsignature`.
Skipping declarations before body analysis preserves their BTF contracts and
repairs both scoped compilation paths. The two added host controls retain
byte-identical declaration modules; the nine existing body controls remain
valid. Failed/final evidence is in the same run's `timespec-pipeline*.log.gz`,
`rom-pipeline*.log.gz` and `buffer-declaration-host.log.gz`. No native source
body, call argument, memory bound or verifier budget changes for these repairs.

The original `get_timespec64` then rejected at its synthetic caller because
ordinary map memory was supplied to a user-qualified formal. Its actual body
only forwards that unchanged address to native `_copy_from_user`'s checked
`arg:address` parameter. A conservative forwarding proof now carries the
existing user-address contract onto the global formal without changing its
type or instructions. Three positive and fifteen excluded host cases cover
direct forwarding versus dereference, escape and mixed uses. The existing
driver supplies scalar address bits, and the original global loads in KVM;
failed/final logs are `original-copy.verifiers.tar.gz` and
`timespec-address.verifiers.tar.gz` in the same raw run.

## Existing kernel VAR versus missing caller-object VAR, 2026-10-13

The C4 record-result fixture repeats this with `hex_asc`: libbpf's extern
lookup error referred to the BPF object's missing declaration, even after the
native image had its VAR. Use the production native-global binder with the
source definition's retained debug type. Its refusal also exposed a signed
`char` source against the kernel's unsigned `char`; keep the kernel's compiler
flags. Whole-module optimization can replace a returned pointer at its caller,
so this ABI fixture optimizes within each function and consumes the actual
result registers. Failed imports remain map-backed and are correctly refused
by the permanent-native-storage result contract. [P's CSV](../../experiments/p-compiler/results.csv)
records the distinct failures under `p-c4/record-result-v1` through `v7`.

The [CPU-context caller/CSV](../../experiments/p-asm-files/native-cpu-getters-20261013.md)
emits `x86_fsbase_read_task`, then KVM libbpf reports missing BTF for
`boot_cpu_data`. Binary readback finds image VAR 34760 but caller-object VAR
lookup `-2`; no source-global debug description attaches to that declaration.
Keep object emission and image registration separate: no verifier ran, and
removing a live extern or inventing its source layout cannot close it.
Raw load log, both VAR queries and the real source body remain compressed in
`results/p-native-cpu-getters-20261013/`.

The [extern metadata repair/CSV](../../experiments/p-asm-files/native-extern-debug-20261013.md)
shows that Clang's default elimination also removed the complete source
`cpuinfo_x86` description. `-fno-eliminate-unused-debug-types` retains it,
while the extern VAR record still needs emission. The generic C++ pass runs
before extraction, checks the complete retained source graph and physical
storage against the unique persistent image VAR, and adds metadata only.
Existing scalar-read checks decide imports afterward; conflicting declarations,
writes, escapes and unsupported reads receive no new authority. Paired actual
FS-reader KVM loads move from open `-2` to named-body admission at 105 processed
instructions, with unchanged source instructions and no entry execution.
Raw commands, source objects, 33 host controls and both logs:
`results/p-native-extern-debug-20261013/`.

The [returning-call check/CSV](../../experiments/p-asm-files/native-stack-facts-20261013.md)
again loses an unreferenced native declaration when a diagnostic extracts
before restoring symbolic assembly-call dependencies. `llvm-extract` sees no
LLVM operand use for the named MC CALL; replaying the existing NativeSet pass
after extraction restores the actual checked declaration. The failed setup
and corrected same-source pair are retained in
`results/p-native-stack-facts-20261013/compile-setup-first.json.gz` and
`commands.json.gz`; declaration recovery supplies no stack identity by itself.

The [scalar extern follow-up/CSV](../../experiments/p-asm-files/native-extern-members-20261013.md)
finds that a retained complete outer record still contains unread pointer
graphs with forward declarations and omitted nested pointer tags. Full graph
matching declines the tracepoint despite matching physical storage and its
only live scalar key read. Metadata retention now shares the existing complete
constant-offset scalar interface proof with import; all observed reads and
enclosing member names/offsets/extents must match. This supplies no pointee,
write or lifetime contract. The 21 added controls retain pointer/escape/write
refusals; 33 old controls stay valid. Same-image paired KVM restores object VAR
75 and moves to the real `do_trace_write_msr` dependency, before any verifier
checking. Actual inputs, graph diagnostics and both loads are compressed in
`results/p-native-extern-members-20261013/`.

The [BusyBox binding bulk/CSV](../../experiments/p-asm-files/native-binding-bulk-20261013.md)
retains 14 setup failures where the second NativeSet invocation lost its
matching retained inline-template path. Keep that original template available
through declaration restoration after extraction; dropping it is a setup
failure, not a source-body rejection. Only those 14 cases were rerun, with
first/final logs retained in `results/p-native-binding-bulk-20261013/`.
The metadata control's initial named C FUNC also had a different prototype ID
from the original callback member; the selector correctly refused it. The
corrected control uses an ELF alias, like the actual assembly trampoline,
without weakening the existing FUNC/member identity check. Nine selector and
three image-preference host controls pass; actual 28-caller paired KVM loads
supply no admission gain and no native-entry execution.

The [October16 iterator-import regression/CSVs](../archive/experiments/u-imports/compiler-kfunc-imports-20261016/analysis.md) exposes the same boundary in dependency accounting: a valid `.ksyms` call with emitted BTF still appeared as an outside eBPF body when its compiler native-call record was absent. Matching its unique image FUNC, physical ABI and retained source pointee graph at the final compiler boundary recovers __pick_last_entity without changing either ELF or field table. Both diagnostic pre-repair and repaired KVM objects admit; the gain is one strict-module admission, not a new verifier gain. Two unrelated native-call witnesses and the unverified root stay open. A compiler dependency record grants no registration, pointer fact or execution credit.


The [October17 macro scope importer/CSVs](../experiments/p-asm-files/macro-source-scopes-20261017/analysis.md) repeats declaration/emission separation in Clang:adding a synthetic function to the translation-unit AST alone produced unresolved external declarations. Notify the main AST/codegen consumer,retain the actual expansion as its body,and let the LLVM importer refuse a defined/incompatible stock target. Host controls preserve the original expansion on refusal. Separately,the first KVM attempt could resolve none of the14 selected programs because the live sleepability control lacked .ksyms,despite its function existing in image BTF. The corrected test declaration uses the exact kernel-header prototype and existing registration;no extern,source operation or verifier check is dropped. Final KVM executes3 valid graphs and refuses11 invalid ones.

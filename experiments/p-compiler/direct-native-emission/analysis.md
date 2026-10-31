# Send retained inline assembly directly to the backend

## Question

Can the default production pipeline omit its report-only assembly-requirements
roundtrip while preserving source checks, emitted programs and native/JIT
behavior?

For explicit diagnostic requests, can the same analysis also preserve the
serialized input bytes rather than registering an absent metadata kind?

## Setup

After source and type lowering, the default pipeline still launched another
`opt` process for `p-x86-require-lowered,verify`. That pass binds, assembles and
decodes retained inline assembly to print missing IR-lifter diagnostics. It
returns `PreservedAnalyses::all()` and permits the backend's trusted native
form. The backend subsequently assembles the actual native instructions.

The existing `run.stages` now omits this redundant reporting stage. Source
control, ordinary assembly lowering, optimization, types/ABI checks and their
IR verification remain. The actual backend, upstream verifier and JIT still
decide emission and loading. The named diagnostic pass remains available when
explicitly requested, and saved `FROZEN_STAGES` recipes remain unchanged. No
new pass, tool, runtime instruction, gate or KOperation is added.

The existing pipeline-order test replaces its old diagnostic-stage ordering
assertion with an absence assertion; no unit item is added. Focused pipeline
and cache controls also retain historical saved-stage failure handling. The
existing production `compile-source` control executes real extraction,
lowering and emission, including native-layout selection, durable inputs,
cache reuse, backend retry, interrupted-input continuation and its intentional
source-control failure.

For the shared C/LLVM inline-assembly fixture, the explicit diagnostic and
direct arms produce identical disassembled IR after excluding only
`llvm-dis`'s loaded-file ModuleID comment. Their complete emitted ELF objects,
including native instruction records, are byte-identical. The checked ELF is
also identical to the fresh object executed by the existing native-sequence
KVM runner.

The producer is the retained modified upstream LLVM 18.1.3 BPF backend and the
existing frozen assembly plugin in IMAGE's lazy profile. The native comparison
module builds from current shared fixture sources against the retained SDK.
The guest is Linux 7.1.8+ #10, October 30 14:56:54 UTC 2026, with host CPU,
2048 MiB and `noapic`. These prepared tools and predecessor guest are not a
clean build of current kernel HEAD. [config.json](config.json) records commands
and exact input paths.

## Results

| Focused control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Default pipeline and optimizer/cache dependencies | Pass | `direct-native-emission-unit.log` |
| Historical frozen-stage failure recovery | Pass | Same unit log |
| Current production source command, layout, cache and continuation controls | Pass | `direct-native-emission-source-pipeline-unit.log` |
| Fresh fixture IR and complete emitted ELF, direct versus explicit diagnostic | Identical; checked ELF equals the executed ELF | `direct-native-emission-final-identity.log` |
| Initial producer's raw bitcode byte identity | Different; diagnostic registers an unused metadata-kind record | `direct-native-emission-bitcode-kinds.log` |
| Original C versus actual trusted JIT execution | Pass, including complete context memory and caller state | `direct-native-emission-kvm/run/check.stdout.gz` |
| Module load, comparison, missing-frame rejection and unload | Successful statuses; expected JIT rejection diagnostic retained | `direct-native-emission-kvm/run/` |
| Old explicit diagnostic with the new unchanged-byte assertion | Expected assertion failure | `assembly-diagnostic-metadata-before.log` |
| Rebuilt diagnostic with absent, unrelated and present refusal metadata | Pass; bitcode unchanged and diagnostic meanings retained | `assembly-diagnostic-metadata-unit.log` |
| Existing KOperation metadata consumer | Pass | `assembly-diagnostic-metadata-koperation-unit.log` |
| Rebuilt explicit diagnostic on the complete shared fixture | Complete bitcode and ELF byte-identical to the direct arm | `assembly-diagnostic-metadata-identity.log` |
| Actual matching native/JIT execution after the diagnostic fix | Pass, including expected missing-frame rejection | `assembly-diagnostic-metadata-kvm/run/` |

[results.csv](results.csv) summarizes the controls;
[driver-results.csv](driver-results.csv) retains the existing runner's detailed
native/JIT observations. The original bitcode-byte assertion
failed and remains in `direct-native-emission-identity.log`. Analyzer output
identifies the diagnostic-only `ebpfos.asm.mc-refusal` kind. Printed IR and
complete emitted ELF equality are checked separately; raw input hashes are
not silently reassigned. Existing module-build and filename-format warnings
remain in the successful build log.

The explicit-diagnostic follow-up fixes the observed serialization side effect
at its source. Both refusal-record queries now use the existing
`existingKoperationMetadata` helper, whose instruction argument becomes const.
It inspects actual tags without interning an absent kind. No second lookup
implementation or new diagnostic stage is introduced. The existing constraint
test adds byte-preservation assertions and absent/unrelated/present metadata
cases without adding a unit item. The old frozen plugin fails that assertion;
the rebuilt and pinned plugin passes while retaining existing refusal messages
and KOperation behavior.

On the complete prepared C/LLVM fixture, the rebuilt explicit diagnostic now
preserves raw bitcode as well as the complete emitted ELF. The ELF matches
the previously prepared native/JIT input exactly. The existing KVM runner
executes that matching input again, including the native C oracle, context and
caller-state comparisons and missing-frame rejection. It reuses the prepared
native module, SDK and guest rather than claiming a new kernel build.
[diagnostic-driver-results.csv](diagnostic-driver-results.csv) retains this
fresh run's observations. The earlier failure and kind-table evidence above
remain historical; no old input hash or cache receipt is relabelled.

## Limits

The change removes a default diagnostic subprocess; no whole-rung timing,
memory bound, disk-recovery result or coverage was measured. In particular,
this does not attribute the earlier extractor/controller interruptions or
establish that omitting this stage prevents them. No active source job,
frozen producer or retained measurement input was replaced or replayed.

Changing a default recipe and its serialized intermediate bytes can change
cache keys. Existing cache identity rules remain in force; no old receipt is
assigned a new identity to manufacture reuse. Earlier valid prefixes retain
their existing dependency rules. Explicit historical recipes can still name
the old diagnostic stage and preserve their recorded outcomes.

The byte-preservation fix covers these lookup sites; it does not normalize
arbitrary differing LLVM contexts. The source-command control is a host compiler diagnostic. Real execution
evidence comes from the finite shared inline-assembly C/LLVM fixture in KVM,
whose checked ELF matches both arms. It does not establish arbitrary assembly,
all configurations, private-stack parity or whole-image equivalence. No AOT
link/boot is repeated for this pipeline-only change.

## Conclusion

The default source pipeline reaches the real backend without a redundant
assembly-report roundtrip. Focused source/cache controls pass, fresh fixture
IR and emitted ELF agree, and the matching native/JIT comparison passes in
real KVM. The rebuilt explicit diagnostic also preserves serialized input bytes through the
shared metadata lookup; frozen producers and historical receipts remain unchanged.

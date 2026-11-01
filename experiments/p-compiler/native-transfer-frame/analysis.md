# Preserve native transfer addresses through result captures

## Question

Can the existing upstream BPF native-sequence lowering retain the local-frame
repair while compiling and executing production-packaged assembly with fixed
low/high register inputs and multiple outputs?

## Setup

The matching Native49 all-source A check passed. Its production AOT image linked
but reset before the Linux banner. IMAGE's hardware breakpoint established that
`__pi_startup_64_setup_gdt_idt` stored a descriptor through its aligned local R12
base while carried LGDT read through RBP. Source local alignment was only two
bytes; the JIT still realigned the native frame. The initial generic frame
repair is recorded in [the verifier report](../../verifier-call-boundary/analysis.md).
The original boot failure remains under
`results/rung1-minimal/native49-early-boot/{gdt-break,gdt-step}/`.

That repair exposed a separate backend register-pressure failure on the retained
`fixed_high_registers` regression after the ordinary `census-unit` packager added
the production DI/BTF frame contract. The original fixture adds AL/BL/CL/DL to
AH/BH/CH/DH, then returns their XOR. Native returns 246. The earlier retained
backend emits the same packaged input; the initial frame candidate refuses it
with unavailable registers. The untyped fixture alone missed this regression.

The existing `prepareBPFNativeInlineAsm` now places its compiler-owned high-byte,
vector and x87 transfer cells in distinct aligned extents of one allocation.
The addresses share a frame carrier without changing their contents, alignment
or source allocas. The existing machine-address pass constrains generated
high-byte transfer bases to the existing native legacy-register class: an
extended base would require a REX prefix, which cannot encode AH/BH/CH/DH.

Address carriers must remain live until every hidden output reload finishes.
The previous KILL marker has no side effects and is removable by LLVM's machine
dead-code pass. Adding result dependencies to KILL alone still fails. The
replacement `NATIVESEQ_LIVE` pseudo retains those dependencies and address uses
through allocation; the assembler emits no bytes for it. Thus output carriers
cannot overwrite a still-needed address. Deliberately overlapping fixed source
inputs and outputs remain allowed. No runtime check, call, storage limit, named
function rule or native fallback is added.

The existing backend unit item now packages the high-register fixture through
`census-unit` and checks emitted address/output separation. The related modules
also retain frame alignments 2/8/32 and their ordinary register/assembly controls.
No unit item is added. The first arena candidate erased the LLVM builder's
insertion anchor and crashed; all replacement addresses are now built before
any old allocation is erased. That failed candidate and intermediate build/test
setup errors remain raw.

The focused execution uses the same retained reduced original IR for native
x86 compilation and production BPF packaging. The existing production exporter
loads the BPF object in a real, unchanged Native49 KVM guest, the ordinary AOT
linker replaces the fixture body, and the existing `execute_pair` helper runs
native and linked JIT binaries in KVM. Both arms must return zero and print the
same result, checked against 246. Each guest uses host CPU and 2048 MiB; available
memory met the repository requirement. [config.json](config.json) records the
exact producers, commands, inputs and raw script. This focused fixture does not
replay the rung's Source compilation or preparation.

## Results

| Check | Result | Evidence |
|---|---|---|
| Initial packaged frame candidate | Backend refuses unavailable registers | `results/asm/native-local-base-typed-high-unit.log` |
| First shared transfer arena | Compiler crash: erased builder anchor | `results/asm/native-local-base-transfer-crash.log` |
| Corrected arena without address-class restriction | Assembler refuses high-byte transfers through R14 | `results/asm/native-local-base-typed-high-transfer-v2.log` |
| Legacy-address v3 | Host emits; real native prints 246, JIT exits 139 | `results/asm/native-local-base-transfer-kvm/` |
| v3 exported text | First output reload overwrites RDI; later reloads still need it | Same raw run; independent retained disassembly in `results/test-20261101T034029Z/v3-linked-disassembly.txt` |
| KILL with result dependencies, v4 | Address/output-separation assertion still fails; no guest run | `results/asm/native-local-base-transfer-v4-unit.log` |
| Final v5 focused host modules | Pass, including production packaging and address separation | `results/asm/native-local-base-transfer-v5-unit.log` |
| Final v5 actual packaged failure | Emits successfully | `results/asm/native-local-base-typed-high-transfer-v5.log` |
| Final v5 real KVM export, ordinary AOT link and execution | Pass in 12.9484 seconds overall; native/JIT both return 0 and print 246 | `results/asm/native-local-base-transfer-v5-kvm/` |
| Actual retained startup body, v5 | Emitted LGDT/LIDT use allocated RDI; no body execution claimed | `results/asm/native-local-base-gdt-transfer-v5.json` |
| Independent TEST qualification | Same packaged input and existing frame controls pass; completed focused KVM receipts agree | `results/test-20261101T034927Z/` |
| Subsequent complete rung-1 A/B with v6 metadata repair | Full export/link and native49/AOT51 finite workloads match; startup body remains trusted in the full manifest | `results/rung1-minimal/native49-frame-memory/function-check/boot-01-minimal/` |

The final exported body is trusted after ordinary verifier rejection -13; export
and link succeed. Its final disassembly retains a separate address through all
reloads. [results.csv](results.csv) retains verdicts and timings. Failed v3
execution stays separate from the passing v5 run.

## Limits

The initial focused result qualifies the transfer/address mechanism. The
startup-body inspection alone supplied no execution claim. Subsequently IMAGE
completes the full retained-input A/B continuation with v6's BTF repair: native49
and AOT51 both launch and match BusyBox, block and captured-console workloads.
The published full manifest selects the startup GDT/IDT body and
`do_clear_cpu_cap` as trusted. This actual boot completes rung-1's configured
finite comparison; it does not prove every kernel path. The static fixture has no
arguments or native imports beyond the normal return boundary; it does not
prove arbitrary source constraints or vector semantics. Existing broader host
controls retain their stated scope. Intermediate candidate failures are not new
main regressions or reasons to select native fallback.

The final backend is published at a unique versioned path using the existing
atomic publisher. IMAGE alone performs retained full binding/re-emission,
production export/cache, link and the same Native49 B function. Native source,
its matching image and successful preparation remain unchanged.

## Conclusion

The shared backend now compacts existing transfer cells, uses encodable
high-byte addresses and preserves those addresses through every result capture.
Focused host and real KVM native/JIT comparisons pass. The tested immutable
producer was handed to IMAGE; the subsequent v6 continuation completes the
configured rung-1 A/B comparison.

The subsequent full export exposes a BTF line-info regression in this producer:
a zero-byte liveness marker can create the same line offset as the next emitted
instruction. The [emitter follow-up](../native-line-info/analysis.md) retains the
actual -22 load failure, controlled producer comparison and generic repair.
The repaired v6 emitter preserves the failing body's executable bytes and
passes its real Native49 load/export check. The focused execution result above
remains scoped to its original inputs. IMAGE's subsequent complete export and
native49/AOT51 production boot now pass; network and later rungs remain open.

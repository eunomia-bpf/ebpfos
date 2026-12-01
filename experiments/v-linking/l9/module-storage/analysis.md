# Module storage in automatic binding publication

## Question

Why did the previous prepared module lose a real operations table from BTF, and can the existing encoder and publication code retain that table and publish its compiled holder through the default kernel mapping?

## Setup

The missing allocation was a local `v_ops_callbacks` object in `.rodata`. Its ELF symbol and DWARF location survived, but the older prepared canonical encoder omitted the allocated VAR. The repository’s retained patched pahole v1.31 encoder already describes the allocation correctly. No new encoder implementation or metadata exception is needed.

The comparison uses the actual failed module from the Native result-copy experiment. Detached encoding with each producer retains the raw difference in `canonical-vars.log` and `current-vars.log`. The successful encoder is `/workspaces/link-inputs/build/native-encoder/pahole`, built for the earlier repository static-storage work. Its original temporary source cache has since been removed; it was not rebuilt in this experiment. The failed producer is the distinct older canonical encoder with the same upstream version string.

Fresh module preparation uses the existing Kbuild path and that patched encoder for module BTF. Original and selected compiler inputs are captured from the same configured C unit. The existing reader derives the table binding and a caller component containing `v_ops_constant_result` and `v_ops_step`, using the previous fixed-result ownership rule. The Native getter returns 30 and the selected Source getter returns 330; the method adds its argument. `V_OPS_NO_OWNER` remains enabled.

KVM uses the retained Linux 7.1.8 #62 image, Ubuntu Clang/LLD 18.1.3, the matching retained context-entry producer and the shared image loader. This is the same prepared guest interface as the successful prior holder test. Exact commands are under `results/autobind-l9/module-storage/`; reusable inputs are under `/workspaces/link-inputs/module-storage/`. The single build directory is still `/workspaces/link-inputs/build`.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Older canonical encoder | Omits the real table allocation; the focused host assertion fails | `canonical-vars.log`, `before-unit.log` |
| Repository-patched encoder | Retains the table VAR at its actual `.rodata` offset and extent | `current-vars.log`, `module-final-build.log` |
| Existing allocation/alias host check | Passes for linked and relocatable ELF with traditional and indexed DWARF addresses; allocated machine bytes remain unchanged | `unit.log` |
| Ordinary table and function publication | Verified holder returns 337 through table and direct calls, with the other method still 49 | `kvm.log`, `kvm/image/run/controller.stdout.gz` |
| Actual mappings | The selected table and function have private backing; restored observations return to Native mappings | `kvm/image/run/selected-checks.csv.gz`, `restored-checks.csv.gz` |
| Identity and rollback | Original table address and Native entry bytes remain intact; rollback restores 37 and module unload succeeds | Same checks and `kvm/image/run/rmmod.rc.gz` |

The focused host check passes in 1.07 seconds and KVM passes in 9.35 seconds. The existing image manifest retains the automatically derived table binding; unlike the earlier function-only diagnostic, table publication is selected. The receipt records the getter and caller as verified and records publication and restoration through `kernel_rule`. The strengthened existing KVM case is listed as a function check in `docs/testing.md`.

## Limits

The change strengthens the existing unit and KVM checks and corrects preparation. The repository’s static-storage encoder rule was already implemented. An upstream version string alone did not identify the storage matching implementation used in an old prepared encoder. No producer-identity gate is added; actual allocation matching remains the existing metadata rule.

The guest is retained #62, not a clean build of current kernel HEAD. It uses the already-retained context-entry producer. The previous current direct-entry producer’s trusted load and `EPROTOTYPE` publication failure remain recorded in the Native result-copy report. This experiment does not establish current direct-entry compatibility or the final whole-system instruction condition.

This is a focused module and holder test. Complete automatic binding, mutable-holder coherence, reused-work enqueue inheritance and precise graph release remain open; L5 remains second in the workstream’s order. No coverage command or full test suite was run.

## Conclusion

The apparent module storage defect was a prepared-producer mismatch. The existing repository encoder supplies the missing BTF allocation, and the normal table-plus-function transaction now executes the verified caller holder with address preservation and rollback. The added table-page observation prevents a function-only mapping from passing this function check.


## Current-main replay, 2026-11-06

The existing constant-results function check now uses kernel
8752fd5b818cd94165a4feae23d3c6a9118397f4 and the current shared CMake
encoder and loader. Its SDK is results/function-ftrace-empty-core/current-native-build;
its image is the matching diagnostic Native build with no built-in ftrace
sites. The fixture is rebuilt from current source with the retained case
flags, and preparation refreshes allocation coordinates from that provider.

The generated BTF binding publication row in
[the function table](../../../../docs/function-status.md) owns the verdict.
Raw execution, table/function observations, transaction and module retirement
are retained under results/function-runtime-20261106/btf-publication-current-kernel.
The existing check retains Native addresses and code bytes, observes selected
and restored results, and requires module unload. This also exercises release
of a module that supplies the first ftrace sites in an empty-core image.

This is the retained module-storage input's focused function check on current
kernel code. It does not establish the additional complete/private-holder
inputs, deferred contract checks, whole-image live coverage or campaign A/B.

## Untraced module entry lookup, 2026-11-06

Queue job 382 ran the same function check on root 685c8879cf and the c65db3fee Native configuration without FUNCTION_TRACER. Its generated BTF binding publication verdict is failed. The provider rebuilt successfully but insmod returned ERANGE before the controller or publication executed. Raw evidence is results/function-runtime-unpadded/btf-publication and receipt results/function-checks/2026-11-06T194619.267225+0000/799ebe87ea2292d3.json.

The provider initialization observes its original entry through ebpfos_ptview_entry. That exported cold API still returned only ebpfos_ftrace_entry, yielding zero on a normal untraced body; ebpfos_ptview_read_native therefore read an invalid address. The previous task-view publisher fix had not updated this API. This is not a BTF allocation loss or an actual publication refusal.

Kernel 3f43a7820 moves the existing private-view entry calculation into the shared Native helper and uses it for both publication and the exported page-view entry query. Ftrace locations are retained where present; otherwise the actual entry follows any IBT landing pad. Existing provider observations and function assertions remain unchanged, and no runtime, compiler or verifier check is added. Qualification on a rebuilt matching image is pending.

## Current-main phobos replay, 2026-11-07

The complete `constant_results` function check passes on phobos-vt in Pueue
job 14, run `20261107T221939784161Z`, testing repository `dca0aa8cf6` and
pinned kernel `8c001aa8f`. Native, the module, its BTF model and selected
Source are generated in the persistent `/workspaces/store/trees/edit-loop-native`
configuration tree. The command and compact original pytest receipt are in
`config.json` and `current-receipt.json`; raw output remains in the run directory
recorded there. The earlier prepared-image failures remain historical evidence.

Preparation now supplies the actual optimizer input and remarks, preserves
provider global/weak bindings in its analysis ELF, and discovers the complete
text/table holder transaction. Source replay omits saved-preprocessor
intermediates whose relocated output path changed the compile-unit identity.
The correct generated-operations observer records the intended one-member
update: selected values 337/49 and restored values 37/49. The matching profile
enables module unload. Kbuild CONFIG dependencies use the kernel object tree;
module metadata also depends on its configuration, so a changed profile cannot
reuse a module with the old vermagic. No output is deleted to rebuild it.

The existing KVM check passes module load, publication, direct/table results,
original entry bytes and table addresses, private mapping observations, rollback,
module unload and the correspondence of every prepared source/caller/program
copy to its publication receipt. Scalar entry programs verify; ioctl holders
use the trusted tier after their actual stock-verifier rejection. This is a
finite fixture and complete requested-holder transaction, not whole-image live
coverage, M4 acceptance, a verified-only transaction or M9 bug detection. No new
verifier, runtime or compiler check is added.

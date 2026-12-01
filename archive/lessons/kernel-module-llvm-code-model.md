# Native LLVM entries need the kernel module code model

SC's [status-dispatch diagnostic CSV](../archive/experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015-diagnostics.csv)
and raw `results/sc-checked-status-20261015/` retain two real KVM module-load
failures: default LLVM output uses relocation 42 (`GOTPCRELX`), then a static
small-model retry overflows `R_X86_64_32`. Marking native symbols `dso_local`
and selecting static relocation with the kernel code model fixes those loads.
The final emitter also preserves IBT, external return-thunk and retpoline
settings; earlier objtool warnings are retained as diagnostics, not successful
mitigation validation. `kvm-error/module-build.log.gz` and the emitted object
retain the completed build. The final three-entry KVM differential succeeds.

The L5 mixed cached/static-field case reproduced relocation 42 even with the
actual Kbuild code model and target flags. Recreating the retained global and
its added-field global dropped the source's visibility and `dso_local` binding,
so both acquired `R_X86_64_REX_GOTPCRELX` data references. Preserve those source
bindings on Native imported and added storage; retain BPF's existing import
convention. The kernel-code-model host comparison checks that these data
references do not use the GOT. The real failed module load and subsequent runs
are retained under `results/v-l5-mixed-fields/` and in the [L5 CSV](../experiments/v-linking/l5/results.csv).

These are native L1 build requirements, not changes to BPF verification or
permission to change kernel text. Borrow the actual kernel configuration and
headers, inspect relocations/objtool output, and keep failed loads distinct
from verifier rejection. The product transformation stays in C++/LLVM; the
Python runner only builds and records the existing class PoC.


The [destructive-dispatch class/CSVs](../archive/experiments/sc-static-calls/DISPATCH-EFFECTS-20261016.md) reproduces a mitigation mismatch:LLVM emitted local `__llvm_retpoline_r11`,and module objtool rejected its unannotated intra-function call. Retain the rejected object,then use the configured kernel's external thunk (`+retpoline-indirect-calls,+retpoline-external-thunk`) with the kernel code model. The corrected product entry object passes module construction and all4 class KVM arms. Raw results/sc-dispatch-effects-20261016/kvm/ records the failed construction; kvm2/ records the completed comparison.

The [October28 component source build/install controls and CSVs](../archive/experiments/rt-linking/component-source-20261028/analysis.md)
expose another configured-build requirement: a single-object LTO module's saved
recipe has `clang; ld -r; mv; objtool --link`, rather than just compiler and
objtool commands. Preserve the linker flags and substitute the generated
object's paths; the final composite module must receive objtool once through
ordinary Kbuild. The initial grammar refusal and successful final-link command
are retained. The builder also omits ftrace instrumentation in its native
bodies, so a tracing observer cannot be assumed to attach. Distinct source
results, actual map/program IDs and module retirement provide the bounded KVM
evidence here; native call counters remain unmeasured. Neither source-module
construction nor this execution establishes source/shared-type contracts or
verifier admission for those native bodies.


The L5 layout-policy Native fixture exposed two pre-guest build failures.
`llvm-extract` promoted its private helper to external hidden linkage, so
compiling one returned source object per component produced duplicate helper
symbols. The fixture preserves each private helper's local binding after Native
ELF code generation; its entry symbols stay external. A custom Kbuild rule using
`KBUILD_CFLAGS` still inherited `-flto`, despite `ccflags-y += -fno-lto`, so the
first localization attempt received bitcode instead of ELF. The explicit Native
object rule ends its flags with `-fno-lto` before localization. These failures
precede program loading and are not verifier verdicts. The build logs and exact
preparation recipe are retained in `results/v-l5-layout-policy/` and
`/workspaces/v-inputs/l5-layout-policy/`; the workstream CSV records their outcomes.

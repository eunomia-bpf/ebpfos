# Native fixed results are private parts of their callers

## Question

Can the existing component reader find a Native caller that retained a function’s old constant result, even when the function has its own tracing entry and was never inlined, and replace that caller through the existing kernel mapping?

## Setup

The original compiler input is retained before optimization and supplied through the existing `--inline-input` interface. The reader extends its existing ownership records, using the shared `native_constant_entry.h` query for pure constant-return bodies. It follows original direct calls, aliases and supplied inline records through the caller graph. Each declaration stays paired with its original compilation unit. Caller ancestry is conservative: it may include a caller even when that particular optimization did not occur. No new compilation pipeline, function eligibility decision or runtime check is added.

The diagnostic module defines a public, noinline/optnone getter returning 30 and an ordinary caller adding its result to its argument. The selected Source getter returns 330. The actual Native disassembly keeps the getter call but then adds the immediate 30; the returned register is unused. This fixture has no compiler barrier hiding the result and uses `V_OPS_NO_OWNER`.

KVM uses the retained Linux 7.1.8 #62 image from the Native-return lifetime experiment, Ubuntu Clang/LLD 18.1.3, the existing operations controller and the shared image loader rebuilt from current sources. It is a prepared kernel, not a clean build of current kernel HEAD. The successful producer uses the already-retained context-entry image API and driver matching that guest. Exact commands and inputs are under `results/autobind-l9/native-dependencies/` and `/workspaces/link-inputs/native-dependencies/`. The single build directory remains `/workspaces/link-inputs/build`.

The reader derives a `function:v_ops_step` component containing the getter and caller while retaining the getter’s independent tracing entry. The focused transaction selects this ordinary function entry through the existing per-view kernel mapping API. Optional table publication is unselected; the original table address stays in use. This is a focused holder test, not a whole-image update.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Previous reader, callback result | Misses the caller; the focused assertion fails | `before-unit.log` |
| Scalar/callback results, intervening caller and repeated header definitions | Pass; caller dependencies stay in their own configured units | `unit-transitive.log` |
| Body erased from optimized Native and Source inputs | Pass; the original input still names the containing Native holder | `erased-unit-final.log` |
| Central minimal-component regression | Pass with field bit offsets retained | `minimal-regression.log` |
| KVM function mapping | Verified component returns 337 through the table and direct call paths; rollback restores 37, while the other method stays 49 | `final-kvm.log`, `final-kvm/image/run/constant-result-image.json.gz` |
| Original storage and code | Original table address and Native entry bytes preserved in selected and restored observations; module unload succeeds | `final-kvm/image/run/selected-checks.csv.gz`, `restored-checks.csv.gz`, `rmmod.rc.gz` |

The final focused KVM test passes in 9.27 seconds. The receipt records the getter and its caller as verified and records successful publication and restoration through `kernel_rule`. No coverage measurement or full test run was performed.

## Limits and failed attempts

The query covers pure constant-return bodies in the supplied original compiler inputs. It does not establish every possible interprocedural result assumption, indirect dependency or missing-input relationship. Cross-unit copies need the original definitions and their supplied compiler records. Erased members remain source selectors, as existing inline members do; they are not invented executable definitions.

The first prepared image mixed an older context-entry driver with the current manifest API and failed loading. The current direct-entry producer was then tried explicitly: normal verification rejected context-pointer arithmetic, trusted loading succeeded, and the retained guest rejected publication with `EPROTOTYPE`. The successful run uses the saved matching context-entry producer. It is not evidence that the current direct-entry producer publishes on this kernel. Its existing entry adapter also prevents this experiment from proving the final whole-system call-path instruction condition. This patch adds no padding, reserved entries, adapter or call-path instrumentation.

The older prepared canonical encoder omitted `v_ops_callbacks` from module BTF despite its ELF allocation. Table-publication attempts consequently failed before execution, and using a composite Kbuild module did not repair that omission. The raw failures and both module inputs are retained. The focused function transaction uses the existing API to leave optional table maps unselected; it does not claim table-BTF repair or owner participation. The subsequent [module-storage check](../../../../../experiments/v-linking/l9/module-storage/analysis.md) identifies the producer mismatch: the repository-patched encoder retains that allocation and enables table publication in a newly prepared module. This earlier run selected only the function entry.

An initial erased-body unit assertion incorrectly expected a missing IR definition in executable `members`; the existing catalog places it in `source_functions`. The corrected assertion passes. The earlier mixed unit log is retained with that failure rather than relabeled as a passing suite. The central regression item and corrected erased-body test have separate successful logs.

## Conclusion

Original compiler input now supplies a generic holder rule for fixed results copied into Native callers, including transitive callers and erased source bodies. The focused verified KVM replacement and rollback work without changing original table addresses or Native entry bytes. L9 remains open: reused-work enqueue inheritance, complete escape release, mutable-holder coherence, the current direct-entry ABI and complete binding-point publication are not solved here. L5 remains next in the workstream’s stated order.

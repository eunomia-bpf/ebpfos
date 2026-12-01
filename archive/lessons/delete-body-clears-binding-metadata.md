# Replacing a function body removed its binding contract

LLVM 18's `Function::deleteBody()` clears function metadata as well as
instructions. A generated entry's second target selection therefore lost
`ebpfos.binding`; another selection would skip that entry and source prototype
lookup would lose its contract.

## What happened

On 2026-10-10 [e04638c33](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33)
published SC's repair and controls in a mixed LS commit. The producing workstream's
[analysis and CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md)
retain the failed intermediate and completed host tests; LS did not run them.

The retained intermediate `rebound-missing-metadata.ll` has the selected entry
body and attributes but lacks its binding metadata. Saving and restoring all
function metadata around body deletion fixes the loss. The existing static
control now selects xor, add, then xor again, checking direct callers, the
address-bearing body and retained metadata after replacement. Two bindings
selecting the same target retain separate entries. Final LLVM verification
and BPF code generation pass; no runtime switch or KVM execution is claimed.

Evidence: [analysis/CSV](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md),
`results/sc-binding-values-20261010.tar.gz`: `rebound-missing-metadata.ll`,
`static-controls-final/{bound,rebound,republished}.ll`, `static-tests-final.log`,
`codegen-counts.json`. Product rule:
[binding.h](../../tools/componentizer/static_calls/binding.h).

## Root cause

Replacing instructions used `deleteBody()`, whose reference cleanup also
removed function metadata. The binding record carries permitted targets and
source BTF prototype; attributes and an executable forwarding body do not
reconstruct that record. Thus a successful second selection did not imply a
third could recognize the same binding. [Repair and three-selection test](https://github.com/eunomia-bpf/ebpfos/commit/e04638c33).

## Options and trade-offs

The following alternatives are inferred. Recreating the function would
require updating every address-bearing reference and preserving distinct
binding identities, with greater effort and risk to Linux function-value
semantics. Mutating only instructions could retain metadata but needs careful
reference cleanup. Reconstructing only the binding record after deletion is
narrower, yet could silently lose another compiler contract. Saving all
function metadata around deletion retains existing contracts with little
host work; generated debug information must still describe the new body.
The implemented helper restores metadata and creates the forwarding body's
debug scope. [C++ helper](../../tools/componentizer/static_calls/binding.h).

No option itself establishes stock admission or safe runtime publication.
The selected approach fits [Design Components and Safety](../../docs/design.md):
preserve binding identity/prototype while compiling direct calls; publish
verified targets and quiesce old calls through a separately required runtime
protocol. Emitting one direct call in each host object measures code shape,
not runtime overhead or a completed switch.

## Decision and rule location

`defineBindingEntry` preserves metadata across body deletion; the C++ binding
pass retains permitted-target and calling-convention checks. The
[host test](../../tools/componentizer/static_calls/test.py) selects xor/add/xor,
checks callers and entry bodies, and keeps two bindings distinct even when
they select the same target. Incomplete/unpermitted selections still refuse.
Runtime publication, stock admission and KVM differential remain pending in
the [producer report](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md).

## Notice it early

Exercise at least three target selections rather than only creating and
replacing a body once. Inspect the retained contract and address-bearing
uses after each replacement, and include distinct bindings selecting one
target. Preserve the failed intermediate IR so a valid final body does not
hide the missing metadata. [Control evidence](../archive/experiments/sc-static-calls/BINDING-VALUES-20261010.md).

## Related lessons

[Read-only metadata lookup](binding-lookup-interned-metadata-kind.md),
[component call contracts](component-call-contract-loss.md),
[static-call bindings](static-call-bindings.md).

## Call-merge recurrence, 2026-10-12

[Fixed-width buffer windows/CSV](../../experiments/v-verifier/BUFFER-MOV-20261012.md)
records a second LLVM mutation that removes binding metadata: O2 merges
three identical normal/fault store calls in the real nofault body and drops
their custom metadata. WK’s `121823070440Z` scope consequently loses that
compilation, although the representative without duplicate stores passes.
The selected before-repair IR and missing-call list are retained under
`results/v-buffer-mov-20261012/metadata-loss.*`.

Equal call attributes retain the operation ID and exact payload across
the merge; consumers require agreement when metadata is also present.
This keeps the existing instruction/prototype checks without interpreting
assembly spelling or changing verifier budgets. A merged-store counterexample
and 8,192 fresh separate-native pairs pass; WK’s `125228317280Z` retry restores all five real compilations, then reaches the stock jump limit with zero hub admissions.
LLVM 18 CallBase accepts a constructed string Attribute rather than Function’s
two-string addFnAttr overload; the failed and repaired host builds are retained.

The [finite-selector regression check/CSV](../archive/experiments/sc-static-calls/LITERAL-SELECTORS-20261013.md)
also catches a stale negative control: replacing a marked call with ordinary
assembly clears its metadata but leaves the durable identity attribute. Remove
both encodings when constructing that unmarked control. The original assertion
failure and corrected test remain in `results/sc-literal-selectors-20261013/`;
the product identity/consistency checks are unchanged. Its first frozen test
build also omits `kernel/tools/lib` and fails on `bpf/btf.h`; restoring the
actual include layout repairs that host setup, without touching canonical inputs.

## Optimizer metadata loss, 2026-10-13

The [user-access effect check/CSV](../archive/experiments/sc-static-calls/WINDOW-EFFECTS-20261013.md)
finds LLVM 18 SimplifyCFG merging equal closes and dropping their unknown
instruction metadata. The same source effect is now a call-site string
attribute, retained by that merge without changing memory attributes or
instructions. Fourteen callback-effect boundaries include missing/malformed
facts and neighboring real stores; seventeen actual bodies remove 52 false
writes with equal LLVM instructions. An expired ValueAsMetadata operand is
NULL after its source global is erased; dyn_cast_or_null preserves the actual
footprint instead of crashing. Failed and repaired controls remain compressed
in `results/sc-window-effects-20261013/`. No new operation or admission credit.


## Scheduler callback grouping recurrence, 2026-10-15

The [priority-callback cost prototype/CSV](../experiments/proto/archive/performance/sched-priority-callback-groups/analysis.md) rebuilds a helper callback after cloning its source visits. Retaining attributes alone loses its `DISubprogram` through LLVM18 `deleteBody()`. In real KVM, the unmodified one-step control admits, but libbpf stops all three grouped objects before checking with `missing .BTF.ext function info` / `-ENOENT`. They execute zero grouped source calls. Restoring every original function metadata attachment and the original linkage produces BTF function records again; all four complete135-original objects then admit in RT's native-entry context with17052/17795/19586/23260 processed instructions under the unchanged million limit. The source checks and writer permissions stay intact. Failed objects, loader logs and corrected admission receipts remain in `results/proto-sched-priority-callback-groups-20261015-01/`. This is another instance of the existing metadata-loss rule, not a new checker or binding identity requirement.

U's [X1 compiler work](../../experiments/u-verifier/x1-production/analysis.md) repeats the loss during per-function extraction: the source module has an ownership fact, but the new unit initially copies only selected named metadata. The owned allocation still rejects because its tag never reaches codegen. Mapping the fact into each unit only when its owning body is retained fixes the path. The KVM test now runs preparation, extraction, the driver and codegen before checking admission and allocated-object execution; a prepared-module success alone did not cover that loss. Failed extraction and successful full-path inputs remain under `results/u-x1-production/`.

X3 also found an integer-address ABI replacement that explicitly copied the scope record but omitted the newly added enabled-policy record. It now retains both. The primitive read-contract producer records A when it emits an untrusted interface; recovering only nominal record arguments later had missed primitive memory profiles. These are metadata repairs, with no new call-path operation. [X3 results](../../experiments/u-verifier/x3-defaults/analysis.md).

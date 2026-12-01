# A void pointer has no concrete BTF pointee to resolve

A host BTF reader must distinguish a pointer to `void` from a pointer to a
concrete record before resolving its pointee type.

## What happened

On 2026-10-10, after the [record-pointer KVM prototype](../experiments/proto/archive/loops/bpf-loop-record-pointer-argument/README.md),
the initial C++ libbpf reader compiled but returned 6 while processing an entry's
`void *` parameter. The pointer's pointee ID was zero. Calling concrete-type
resolution for it failed the reader's positive-ID expectation. Checking this
sentinel first produced all 12 function rows, including the two 24-byte `Input`
pointer prototypes with retained const/volatile modifiers. [Reader diagnostics](../experiments/proto/archive/loops/bpf-loop-record-pointer-argument/host-reader.csv)
record return codes 6 and 0; initial/corrected source and output remain in
`results/proto-bpf-loop-record-pointer-argument-20261010/`, compressed.

## Root cause

BTF type zero represents void; it is not a missing concrete type requiring
recovery. The reader now labels that pointee void, with kind/size zero, and
resolves only nonzero pointee IDs. Integer arguments have no pointee, a separate
case visible in the argument-kind column. This host extraction repair occurred
after execution and changed no fixture, pointer contract or stock verdict.

## Options and trade-offs

Resolving every pointer uniformly simplifies the reader but rejects Linux's
ordinary `void *` interface. Inventing a concrete record for type zero would
misrepresent the type and could support an unjustified memory-access claim.
Testing the sentinel before concrete resolution keeps the source distinction
with one host-side branch and no change to verifier work, generated instructions
or runtime performance. Dropping the parameter would lose the prototype the
reader is meant to report. The corrected extraction therefore fits
[Design's typed interfaces](../../docs/design.md), without making a void pointer a
verified object authority. These are design consequences of the retained
reader failure and repair, not additional executed alternatives.

## Decision and rule location

The prototype reader handles type zero as void, reports kind/size zero and
resolves only a nonzero pointee ID. Its report, host-reader CSV and retained
initial/corrected sources above own this local toolchain fact. The prototype's
actual KVM admission/execution evidence remains separate; this repair changed
no product compiler rule or verifier contract.

## Notice it early

Handle BTF's void sentinel before using APIs that require a concrete type.
Keep reader failures separate from kernel load failures and retain both outputs.
Evidence rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Void-return recurrence

The [saved continuation prototype](../experiments/proto/archive/loops/bpf-record-loop-continuation/README.md)
exposed the same sentinel for a function result. The reader returned 5 twice:
first it required a positive result type, then its repair still called
`btf__resolve_type` on return ID zero. Recognizing `proto->type == 0` before
concrete resolution and reporting kind/size zero completed all 23 function
rows. Its adjacent `host-reader.csv` and
`results/proto-bpf-record-loop-continuation-20261010/` preserve both failures,
reader sources, corrected output and the original compiled build. The BPF
fixture was unchanged; host extraction failure was not a stock verdict.

## Compiled loader recurrence, 2026-10-12

The [loaded-effect test and CSVs](../archive/experiments/rt-component-runtime/loaded-effects-analysis.md)
exposed the runtime load interface's `const void *instructions` argument once
the larger caller left `ebpfos_program_reference_load` independently callable.
Run 01 rejected `arg#3 reference type('UNKNOWN ') size cannot be determined:
-22`, at 180 processed instructions. The runtime API actually receives Linux
`bpf_insn` and `bpf_func_info` arrays; naming those concrete UAPI types in both
load declarations/definitions preserves their real size and type across this
boundary. The following runs pass that boundary and expose the separate nullable
registration failure. Runs 04/05 execute successfully, and reference-only and
bare-loader regressions pass. The stock loader still validates every submitted
program. This source API correction neither invents a pointee for arbitrary
Linux void pointers nor removes an observed argument.

## Related lessons

[BTF function linkage uses vlen](px2-btf-function-linkage-is-vlen.md),
[global record-pointer caller work](px2-global-record-pointer-caller-exhausts-work.md).

## Tagged-void storage recurrence, 2026-10-15

The [SC storage repair/CSV](../archive/experiments/sc-static-calls/TAGGED-VOID-STORAGE-20261015.md)
finds the same sentinel behind native `TYPE_TAG` nodes. LLVM represents the
void pointee with no DIType while retaining annotations on its pointer. The
effect matcher rejected that absence before consuming the native tags, losing
eight whole-object storage declarations in seven BusyBox functions. Consume
tags first, then require both the void sentinel and the exact ordered pointer
annotations. Never invent a pointee or discard a tag. Sixteen new controls
retain missing, extra, different, reversed and incomplete tags, width and
code/data refusals, allocation bounds and erased-code storage; the baseline
fails the tagged-void positive. The complete464-function source comparison
removes three unknown stores, with pointer identities and call-field sets
unchanged. Each affected writer still has another unknown store. Raw checks
are compressed under `results/sc-storage-layout-20261015/`; admission and
execution remain pending WK.

The [RT descriptor-entry replay and CSV](../experiments/rt-live/loop-buffer-batches-20261021/analysis.md) on 2026-10-21 reproduces `UNKNOWN` reference size and invalid argument tags for adjustment/cloning bodies. Their descriptor pointers are observed inputs; unused-argument scalar lowering does not apply. L1 admits the source-loop parser at 5,232 processed instructions, but atomic mixed publication keeps prior UID bindings when either descriptor contract fails. A later admitted batch executes 120 parser entries; the failed interfaces remain excluded. Private-object loop admission supplies no live reference contract.

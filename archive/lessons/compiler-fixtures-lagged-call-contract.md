# Compiler fixtures lagged the committed call contract

A compiler test can fail before exercising its intended pointer rule when its positional call arguments or metadata dictionary lag behind the committed tool interface. Such a failure is a fixture defect, not evidence that the generated Linux operation failed compilation or stock verification. [September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).

## What happened

On 2026-09-20 [38c55d97](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4) reported that both per-CPU and runtime-object-root fixtures still passed 24 positional arguments to `pack_program`, omitting the new `nonnull_select_pointer_calls` slot. Their provenance dictionaries also omitted `typed_aggregate_copies` and `typed_aggregate_call_outputs`, which the committed tool indexed directly. The body records `TypeError`/`KeyError` and says both suites passed after adding the argument and keys. These are attributed host-test results; the commit names no raw directory or new KVM execution. The whole patch changes only the two test files.

The September 23 [008c4617 CLI repair](https://github.com/eunomia-bpf/ebpfos/commit/008c46179cdfef3f9ddc2a8812da40128760bce5) shows a related production diagnostic consumer lagging the optional unit schema. Its success summary read `root["components"]`; the patch instead computes `len(root["component_identities"])`, leaving instruction and call-record counts tied to that same root. Inference: a root without the old key could finish generation and still stop while printing its summary. The one-line patch names no failing request, traceback, fixture result or KVM run. This is an inspected interface repair, not a silent coverage skip or a change to stock admission. The same principle applies to fixtures and CLI consumers: follow the selected producer's real contract and retain a report exception as such, rather than attributing it to generated Linux code. [Whole source patch](https://github.com/eunomia-bpf/ebpfos/commit/008c46179cdfef3f9ddc2a8812da40128760bce5).

## Root cause

The fixtures encoded an older invocation/schema independently of the committed tool. Positional assembly of a long argument list made a newly inserted field easy to miss, while handwritten metadata did not reflect the required records. This is distinct from [an incomplete isolated snapshot](test-snapshot-runtime-fixtures.md): the selected tool existed, but the caller supplied the wrong interface. [Reported failures and source diff](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).

## Options and trade-offs

Updating actual test callers with an interface change costs small coordination effort and preserves the intended diagnostic. Named arguments or a shared fixture builder can reduce positional drift, but an overly helpful default can conceal a missing record the production compiler must handle explicitly. Silently changing the compiler to accept the stale fixture is easy and can weaken the tested input contract; blaming a host exception on the verifier invents a rejection. Today's C++ LLVM passes should expose clear interfaces, with Python confined to orchestration and tests. This repair changes neither source Linux behavior, stock admission nor measured runtime performance. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4); [design Compilation/P2](../../docs/design.md).

## Decision and rule location

The historical fixtures gained the missing argument and typed keys; their reported host suites passed. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest stage/failure reporting and preservation of other workstreams' work; [design Compilation and Measurement](../../docs/design.md) separate host compiler diagnostics from real stock/KVM outcomes. This adds no fixture-schema admission gate to the product.

## Notice it early

Run the affected test entrypoint against the committed interface and locate whether the exception occurs before the intended transformation. Review every caller of a changed signature and required metadata fields together. Retain the first host failure rather than rerunning KVM to diagnose a `TypeError` or `KeyError`. [September fixture record](https://github.com/eunomia-bpf/ebpfos/commit/38c55d97232d5557b4591cc72dd9d487679264f4).

The October 9 [union-alias/fill archive](../history/data/v-const-union-alias-20261009.tar.gz.md) retains stale exclusion assertions for `outside` and `incoming_followed`. They fail identically on baseline and candidate, and corrected expectations pass on both. The saved `run-record.json` explains that distinction; the recovered command logs preserve the original failures. An exclusion assertion against the live interface does not by itself identify a new rule regression. Keep this host repair separate from early BPF rejections and the later bounded native/BPF controls; no Linux body admission was established here.

The October 11 [finite-symbol result control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
first supplied a two-pointer wrapper to a runner that calls `int(void *request)`
with five argument words and one result word. Its native guest exited 139 and
produced no differential evidence. The corrected single-request wrapper
compares all six observed words in 8,192 separate native/BPF KVM pairs.
Both attempts remain in `results/v-finite-symbol-results-20261011.tar.gz`.

The October 13 [returned-reader check/CSV](../../experiments/v-verifier/CONTAINER-RETURNED-READERS-20261013.md)
first omitted the existing pointer-result ABI stage: its shared KVM control
rejects a global's pointer return at 84 processed instructions, with zero BPF
executions. Matching WK's type → ABI → argument-packet order verifies ten
globals at 614 and matches 2,048 separate-native pairs. A scoped source check
also initially let GlobalDCE remove private roots; exporting exactly the ten
selected roots before cleanup retains them, while actual reader callees remain
available. The corrected check avoids a duplicate early type stage. All failed
and final artifacts remain compressed; these are diagnostic repairs, not
additional production rules or whole-image admission gains.

The October16 [RT276 readback](../../experiments/rt-live/ready276-analysis.md)
first stops the existing emitted-entry ABI fixture with ValueError before any
case: the comparator moved from function_entries.c to function_contract.h.
Changing only the fixture source path restores all19 controls, including
erased and unknown pointer-result refusals. The actual loaded image's type
comparator equals the tested slice; this still does not establish pointer-result
activation, which has separate emitted-representation, replace-interface and
global-verifier restrictions. [Controls](../experiments/rt-live/ready276-data/abi-controls.csv),
[boundary](../experiments/rt-live/ready276-data/pointer-boundary.csv). Original
host failure and repaired output remain in results/rt-ready276-20261016-01/;
no verifier relaxation or extra KVM claim follows from this fixture repair.

The October 31 component-membership diagnostic inherited the production `bpf-codegen` default without declaring a compiler available on its host PATH. It now declares `llc-18` for packaging diagnostics only. Keep the production backend default and use the actual modified LLVM producer for Native-ABI execution. The original trace is retained in `results/test-20261031T225229Z/host-failures/`; the requested focused rerun passes with terminal status zero in `results/autobind-l9/mutable-code-bindings/requested-unit.log` and `requested-unit.rc`. The separate matching-guest production-backend publication and rollback check passes in `results/autobind-l9/mutable-code-bindings/readonly-kvm.log` and `readonly-kvm.rc`. These execution results do not establish a complete rung.

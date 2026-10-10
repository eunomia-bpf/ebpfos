# Scalar port I/O was mistaken for access to callback storage

An unknown assembly instruction must keep its unknown effects visible, but a decoded scalar port operation does not access ordinary callback storage. Conflating those effects keeps otherwise attributable call bindings open; declaring all port instructions memory-free instead would erase the memory accesses of string I/O.

## What happened

On 2026-10-10 [2b4749bf](https://github.com/eunomia-bpf/ebpfos/commit/2b4749bf) classified twelve scalar `IN`/`OUT` forms in the C++ MC effect analysis. The [analysis](../../experiments/sc-static-calls/port-memory-effects.md) and [ten-row CSV](../../experiments/sc-static-calls/port-memory-effects-20261010.csv) record four changed summaries in `acpi_pm_read` and `acpi_pm_read_verified`; all ten inspected source calls remained unchanged. Six clock-path controls retained their effects, including four memory writers. Raw: `results/sc-port-memory-effects-20261010.tar.gz`. LLVM 18.1.3 host controls covered register changes, neighboring memory operations, string I/O exclusions and retained attributes. No new KVM run, own-body admission or full-image gain was measured; unresolved writers still kept these bindings open.

The [CPU-read follow-up and CSV](../../experiments/sc-static-calls/cpu-read-effects.md)
extend the same distinction to control-register reads and descriptor loads.
MC `MOV64rc` reads CPU state; `LIDT64m`/`LGDT64m` read a 10-byte source
descriptor. Treating their unmodeled CPU-state effects as possible source
writes added two false writers in `setup_arch`. Paired LLVM 18.1.3 C++ queries
retain 93 other assembly summaries and all 95 source calls. Sixteen added
controls retain reversed-direction stores, neighboring writes and changed
address registers. Raw: `results/sc-cpu-read-effects-20261010.tar.gz`
(`flow-before.jsonl`, `flow-after.jsonl`, `checks.json`, MC/control logs).
The descriptor load supplies no pointer or binding authority; source CPU
operations still need faithful compilation. Its immediate 10-byte operand
does not describe later CPU reads through the published table address;
the final rule retains opaque reads, tested by the scoped comparison and
MC controls. APIC/clock remain open; WK
admission and KVM differential evidence are pending.

## Root cause

The conservative unknown-instruction fallback included possible callback-memory access. Decoding scalar I/O supplies a narrower fact: it reads or writes a port and registers, rather than memory through a callback-storage address. Input-register changes still affect attribution of later memory addresses. This mechanism is supported by the [committed analysis and MC change](https://github.com/eunomia-bpf/ebpfos/commit/2b4749bf), rather than inferred from the absence of an IR store.

## Options and trade-offs

Keeping all unknown effects is safe but loses analysis precision and possible closure progress. Treating every I/O opcode as memory-free is cheap and wrong for string forms. Per-instruction classification costs MC analysis and negative controls while preserving the source operation, ordering and attributes. It changes neither Linux port semantics nor the stock verifier; runtime cost and admission benefit remain unmeasured. Exact decoded effects fit [Design P1/P2/P4 and closed call targets](../design.md). A source-specific clock-reader exemption would violate that generic compiler requirement.

## Decision and rule location

[The MC effect analysis](../../tools/componentizer/indirect_calls/asm_control_effects.h) owns instruction effects; [Design](../design.md) owns closed target sets and faithful lifting. This narrower storage fact grants no memory-write authority or port-operation admission contract.

## Notice it early

Compare decoded effects with actual registers and addresses. Place a memory access after scalar input to test changed-register attribution; retain string I/O and neighboring stores as negative controls. Publish which summaries changed and which unresolved writers still block closure, as in the cited report.

## Related lessons

[Assembly write census](assembly-write-destination-census.md), [instruction semantics](exact-text-assembly.md), [source write-site reporting](field-binding-write-site-publication.md).

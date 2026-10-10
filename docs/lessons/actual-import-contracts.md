# Export checks missed a stale compiled caller's import ABI

A matching manifest and exporter cannot establish that the actual compiled caller uses their interface. Its import may have a different integer width or pointee layout even while its own exported entry remains unchanged.

## What happened

On 2026-10-05 [7d4c495a](https://github.com/eunomia-bpf/ebpfos/commit/7d4c495a) reproduced an accepted two-component plan with caller ELF `foo(int)` while manifest/exporter required `foo(long)`. The old export-only check missed that truncation boundary. Binary caller-import checks refused it and a second case changing an imported record from 16 to 24 bytes behind an unchanged scalar entry. Matching contracts passed with one actual caller import and none in the exporter. The full [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#actual-caller-import-contracts-and-disk-cleanup-2026-10-05) records host contract/order/SCC controls, no new KVM run and no admission or performance claim. Raw: `results/lk-actual-imports-20261005.tar.gz`.

## Root cause

The report identifies checking planned importer records and actual exports while omitting actual import BTF. Inference: a complete-looking plan concealed an unchecked emitted boundary.

## Options and trade-offs

Manifest-only checks are cheap but cannot detect stale caller objects. Checking actual import prototypes and referenced layouts adds linker work and protects the observed ABI bug without modifying code or verifier semantics. ABI-compatible values still need source calling attributes, lifetime, execution-context and write contracts. Imports absent from the compiled subset need no runtime dependency; future lowering must preserve the contracts of the calls it actually emits. This matches today's compiled component linking. Verification time and call cost remain unmeasured by host compatibility checks.

## Decision and rule location

The C++ planner checked actual caller BTF before scheduling. [Design Loading and linking and Types and layouts](../design.md) own callable compatibility, while [AGENTS.md](../../AGENTS.md) requires stock admission and honest execution scope. The historical native/thunk transport is retired; checking the actual compiled boundary remains necessary.

## Notice it early

Keep the caller's public entry unchanged while changing only one imported scalar width or pointee layout. Inspect the actual emitted import, not just the manifest or export record, before binding it.

# Target-named preparation logs were skipped as binary artifacts

A gzip member named after a compiler target can contain a command log rather than the target binary. Selecting text by the apparent target suffix alone omitted real host build failures.

## Evidence

The [October 8 preparation record](../history/data/p-asm-induction-preparation-build-20261008.tar.gz.md) originally said no result observations were recovered. Its retained members include `build/bindings.so.gz`, `build/driver.gz` and `build/units.gz`. Decoding them yields a JSON command/return-code first line and compiler output, not ELF objects. The adjacent CSV retains all saved commands and diagnostics with decoded line numbers.

The SC binding command records `rc=1`: `llvm::dwarf` lacks named `DW_TAG_*` constants, and `ebpfos::normalizePrivateParameters` is unavailable. Other saved commands record zero return codes. These are host preparation observations; they validate neither emitted artifacts nor stock admission or guest execution. The historical report labels the build concurrent, but these logs do not establish concurrency as the failure cause.

## Interpretation

The 2026-10-11 P focused check repeated the artifact-role trap: decompressing
WK `build/{assembly,kop-bindings}.so.gz` produced JSON build-command logs,
and opt stopped with `invalid ELF header`. Using WK's actual shared libraries
allowed the one-unit compiler diagnostic to proceed.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw
`results/p-configured-refusal-20261011.tar.gz`, preserve the failed invocation,
decoded logs and corrected invocation. This preparation failure precedes
source lowering; no BPF load or KVM execution ran.

The record-only reread recovers omitted fields; it does not change the generic reader or fix the compiler. Check decoded content and command-record format before calling target-named compressed payloads binaries or interpreting an empty extract as an empty run. [Missed summaries](host-test-summary-extraction.md) concerns result selection; [nested compressed tables](nested-compressed-table-extraction.md) concerns table routing. [AGENTS.md Execution evidence](../../AGENTS.md) owns publication and honest scope; no new gate or rule is added.

The [typed-target readback/CSV](../../experiments/sc-static-calls/TYPED-TARGET-DESCRIPTORS-20261013.md)
initially applies `json.load` to WK's `native-set.gz`, raising `Extra data`:
the JSON command/return-code header is followed by text diagnostics. Reading
that first line and preserving the remaining text recovers the actual importer
counts. The failed host read and corrected record are retained compressed;
neither launches a compiler or guest or changes a verdict.


The [scheduler transport replay/CSVs](../../experiments/sc-static-calls/SCHEDULER-PROMOTED-TRANSPORT-20261015.md)
repeats the same artifact-role trap: decoded WK `build/loop-counts.so.gz` is
a 1,149-byte command log, not ELF. The saved readback records its first JSON
line and hash; the exact plugin is recovered from the recipe's output CAS
hash instead. All16 recovered plugins have their recorded binary hashes.
The failed selection and final scoped replay remain in
`results/sc-promoted-joins-20261015/evidence.tar.gz`; no guest execution follows
from these preparation records.

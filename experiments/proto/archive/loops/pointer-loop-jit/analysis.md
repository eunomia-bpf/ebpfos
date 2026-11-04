# The real pointer-loop steps execute with matching state

The previously admitted allocation-watermark and XArray marked-walk cuts now
execute through the stock BPF JIT. All 50,184 completions match the separate
native source results, with full continuation and fixture comparisons at
every return. Raw: `results/proto-pointer-loop-jit-20261011/`; `final/` supplies
execution, while `attempt-1/` supplies six admissions followed by six
pre-execution fixture-layout failures.

The input bodies are the corrected retained units in
`results/proto-zone-compiled-steps-20261011/attempt-2/` and
`results/proto-xarray-compiled-steps-20261011/attempt-3/`. Their analyses already
cover the original source loops, cuts, native oracles and admission failures.
This prototype changes only the diagnostic entry and storage. [bodies.csv](bodies.csv)
compares complete ELF `.text` sections before and after: all six are identical,
including the read helpers, steps and groups. Their sizes are 1,880/2,000/2,384
bytes for watermark and 3,976/4,128/4,608 for XArray. No bytecode is rewritten.

The watermark fixture contains a 1,216-byte zone and 44 private 16-byte list
nodes. XArray uses its 56-byte cursor, 16-byte array and up to four 576-byte
nodes. Userspace fills these exact source layouts and encodes internal
addresses relative to the fixture; the BPF test entry initializes each pointer
field from the map's own checked base. NULL, value tags and cursor sentinels
retain their representations. This happens once per case, before invoking the
unchanged source step. The two records occupy separate locations in the same
map; the fixture stays live and fixed throughout re-entry. Map sizes are
2,480 and 3,288 bytes, records 272 and 448 bytes.

Clang/LLVM is 18.1.3, BPF v3; QEMU is 8.2.2. Six final objects independently
admit on canonical stock Linux 7.1.8 #10, four vCPUs / 4 GiB, limits unchanged.
The larger test entry accounts for most loaded instructions and verification
work: it initializes 176 watermark or 270 XArray pointer fields. These setup
costs are not estimates for a compiled runtime. [admission.csv](admission.csv)
and [named-checks.csv](named-checks.csv) retain the actual verdicts and counts.

| Function / group | Loaded slots | Stock processed instructions | Stock states | JIT completions | Pending returns |
|---|---:|---:|---:|---:|---:|
| Watermark / 1 | 3,068 | 7,634 | 826 | 15,288 | 42,305 |
| Watermark / 4 | 3,083 | 7,649 | 828 | 15,288 | 9,321 |
| Watermark / 16 | 3,131 | 7,697 | 834 | 15,288 | 1,161 |
| XArray / 1 | 4,838 | 11,938 | 1,285 | 1,440 | 381 |
| XArray / 4 | 4,857 | 11,957 | 1,287 | 1,440 | 2 |
| XArray / 16 | 4,917 | 12,017 | 1,294 | 1,440 | 0 |

Execution uses existing NET-enabled test Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63`, four vCPUs / 4 GiB, the same carrier
used by the [NMI prototype](../../../../../archive/experiments/proto/archive/native-abi/nmi-context-contract/README.md). Its project
KOperation support is present; these objects use ordinary BPF instructions,
no KOperation and no native source callee. The stock syscall test-run interface
invokes its BPF JIT. The process is pinned to CPU 0. Canonical stock admission
and separate-image execution remain distinct in [guests.csv](guests.csv).

The oracle is the already retained separate canonical-native KVM output:
45,864 watermark and 4,320 corrected-position XArray records. This avoids
repeating measured native questions. The runner captures their complete CSVs
compressed; [native.csv](native.csv) cites both original raw paths. Native
builds of the same cuts provide additional per-return state diagnostics in
the execution process, while the differential result comes from the separate
source guest. Fixture addresses are translated between the private native
and map allocations before comparison.

Each pending return copies the entire record to the other map location and
poisons its former bytes. Each return compares status, every record cell,
the inactive record, selector, full fixture and final result. XArray includes
all cursor fields and tree bytes. Completed and invalid-phase entries must
leave all storage unchanged. [summary.csv](summary.csv) records 190,379 watermark
and 13,343 XArray JIT entry calls, including those controls, with zero errors.
Maximum completion calls are 30/8/2 for watermark and 5/2/1 for XArray.
This bounded sequential comparison does not observe every intermediate JIT
read or establish arbitrary allocator/tree invariants, concurrency, typed
pointer lifetime, kernel-context transport or equivalence for all inputs.
The prior untrusted-read ABI remains a historical diagnostic, not the approved
typed-store memory model or a product implementation.

In `attempt-1/`, removing the old loader function left dead LLVM constant
users of its globals. The map still included a 16-byte tail plus 272-byte
record for watermark, or a 448-byte record for XArray: actual sizes 2,768 and
3,736. All objects admitted, but the harness returned 4 before test-run.
`removeDeadConstantUsers()` before unused-global selection removes those
allocations in `final/`; source `.text` stays identical. This repeats the
[unused-dependency lesson](../../../../../archive/lessons/unused-native-extern-metadata.md).
Stock log level 4 supplies compact final statistics; execution retains level 2
named checks. Only diagnostics differ. [attempts.csv](attempts.csv) preserves
both map sizes and zero initial completion rows. No product edit, whole-image
batch, verifier change or performance measurement occurred.

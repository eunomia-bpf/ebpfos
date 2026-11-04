# Bounded entries retain progress beyond their ceilings

Raw attempts: `results/proto-continuation-bounded-handoffs-20261012-01/`,
`results/proto-continuation-bounded-handoffs-20261012-02/` and
`results/proto-continuation-bounded-handoffs-20261012-03/`. Frozen sources,
selected IR, objects, full read streams, commands and guest/verifier logs remain
compressed. Private scratch is archived and checked before removal, after
publication. This answers the next question in
[compiled handoff](../../../../../archive/experiments/proto/archive/loops/continuation-compiled-handoff/README.md); earlier authored
command-loop prototypes did not repeatedly move this cut Linux record.

Only `strpbrk` is extracted from canonical `linked-ir.bc`, read in place.
Historical selection: WK rank 20, 12,263 recorded compiled callers in
`wk-20261011T175901Z`, not new whole-kernel coverage. Clang/LLVM 18.1.3 emits
BPF v3 and native x86-64; C++ uses the libbpf C API with canonical
`libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM, four CPUs and 1 GiB. Actual guests
report Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0, October 3.
Image SHA-256: `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the typed-store/global-
argument extension image. No verifier semantics, budget or kernel changes.

The outer C++ LLVM loop allows 1/2/4/8 calls per entry. Each private static
handoff calls the global step; on pending it calls the global copy, invalidates
the old phase and selects the other map. It returns early on source completion
or invalid state. Exhausting the outer ceiling returns pending, retaining
progress for the next invocation. The controller does not overwrite the next
selector or either record between resumes. Initialization and the deliberate
invalid-phase re-entry test write records; trace resets write the source map.

The two record maps still hold 80-byte values: six header words, three encoded
pointer words, three bytes and five padding bytes. Source arrays remain in a
19,520-byte map; value bytes total 19,680, excluding map overhead. Actual BTF
reports 144 record-field rows and 40 initial/final function rows. Step and copy
independently check nullable 80-byte arguments; reader also verifies globally.
Source-byte observation uses stock `bpf_probe_read_kernel` in the published
reader: valid fixture-array reads are logged by role, offset and byte. This
measures compiled loop structure, not typed direct kernel loads or fault behavior.
The handoff is checked in caller context. Entry uses zero local stack, handoff/
reader eight bytes, step/copy zero. Encoded source pointers have no new typed
source authority or lifetime proof.

| Entry ceiling | Loaded BPF slots | JIT bytes | Processed instructions | Total/peak states |
|---|---:|---:|---:|---:|
| 1 | 284 | 1,439 | 486 | 37/37 |
| 2 | 284 | 1,440 | 768 | 56/56 |
| 4 | 284 | 1,440 | 1,301 | 77/76 |
| 8 | 284 | 1,440 | 3,015 | 106/90 |

Sizes come from `bpf_prog_info`, work/states from complete verifier logs, stack
from compiler sections. Each log retains the one-million instruction-work
limit. Work increases across these ceilings; no general scaling law or timing
result follows from four points. Per-call diagnostics remain part of measured
code. Copy still uses ten word loads/stores with genuine private-record
alignment; it introduces no widened typed source-field access.

Final native execution checks original/observed source on 1,961 inputs. Every
BPF form matches all source pointer results and the exact role/index/byte stream:
7,844 comparisons, 1,854,280 reads, unchanged arrays, zero errors. Pending result
sentinels and completed/invalid re-entry controls pass. NULL accept is tested
only with the two empty inputs that the source handles without dereferencing it.

| Ceiling | Inner calls | Handoffs | Pending returns | Outer entries |
|---|---:|---:|---:|---:|
| 1 | 464,308 | 458,425 | 458,425 | 464,308 |
| 2 | 464,308 | 458,425 | 228,794 | 234,677 |
| 4 | 464,308 | 458,425 | 114,010 | 119,893 |
| 8 | 464,308 | 458,425 | 56,890 | 62,773 |

Counts include completed/invalid diagnostics. Per input, pending returns equal
floor(handoffs/ceiling); outer entries add three, while inner calls always equal
handoffs plus three. All 1,849,388 address comparisons, 1,857,232 selector checks
and 881,651 inactive-phase checks pass. Diagnostics report each inner executing
argument and next selector, so movement is checked inside the outer invocation.
All 858,119 last-copy comparisons at pending returns pass, including padding;
older intermediate record versions have been overwritten and are not separately
byte-compared. Their address sequence and full source reads/results are checked.
The longest input completes 261,631 handoffs and 261,634 reads at every ceiling.
Thus the ceiling limits entry work without truncating that tested Linux loop.
Native invocation, CPU/context retention between entries, source lifetime,
faults, concurrent publication and a complete compiled runtime remain open.
No latency or bandwidth saving is claimed from fewer entries.

Attempt 01 inherited the former public entry's debug name/global locality after
making its ELF helper private. All four actual stock loads return -EINVAL,
`Caller passes invalid args into func#1 ('handoff_entry')`, after seven processed
instructions: the inherited global void-pointer contract is invalid. No BPF
case runs. Attempt 02 fails its C++ build on one `auto` declaration mixing
DIBasicType/DIDerivedType pointers, before any guest. Attempt 03 recreates debug
metadata with the actual local name/linkage and splits that declaration.
All four admit and execute. Every initial/final executable section is
byte-identical; only metadata repair changes that verification boundary. Global
step/reader/copy remain global; no Linux export is internalized. The existing
[helper linkage lesson](../../../../../archive/lessons/compiler-subprogram-symbols.md)
records this recurrence. Nonfatal token/compiler warnings remain raw.

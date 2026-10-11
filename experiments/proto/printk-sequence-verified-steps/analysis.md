# Printk sequence retry result

The reported run is
`results/proto-printk-sequence-verified-steps-20261011-06/`. It uses separate
native and stock-JIT KVM guests, with four CPUs and 1 GiB each, LLVM/Clang
18.1.3, BPF v3 and QEMU 8.2.2. Both controllers return zero. Both guests
use the existing diagnostic Linux 7.1.8 `b809cfaaf37b-dirty` #63, GCC 13.3.0,
built October 3. This is its stock verifier, not WK's current L1 image.
The command records retain the actual image hash. Raw retains frozen sources
and relative C++ dependencies, selected IR, generated objects, verifier
streams, stack sizes, native observations and full guest output. Canonical
inputs and images are never copied. Native execution is the compiled Linux
function in userspace inside its separate native Linux guest, rather than a
call from a live printk subsystem.

The parser prototype's [priority CSV](../integer-parser-verified-steps/priority.csv)
ranks this function fourth, reaching 12,273 compiled callers in WK `175901`'s
recorded graph. Those overlapping sets have other blockers and predict no
isolated admission gain. Existing prototype READMEs contain no measured
`prb_next_reserve_seq` question. This prototype extracts only this root with
`llvm-extract --recursive` from WK `210138`'s prepared `linked.bc`; there is
no full-image compilation or verifier batch.

The extracted closure contains `prb_next_reserve_seq`,
`desc_read_finalized_seq` and `desc_read`, plus LLVM intrinsics. The root
loads the last finalized sequence and head ID, validates the descriptor,
retries on an inconsistent nonzero sequence, handles the initial empty and
reserved cases, and computes the next sequence from its captured head ID.
The helpers check descriptor ID/state, copy the actual text-position fields,
load the info sequence and reread state to catch recycling. Reusable or lost
data returns -ENOENT from validation, which this root deliberately still
uses for its sequence arithmetic. Both real helpers are inlined for the
step and native observation clone; the uninstrumented native original keeps
its real calls. There are no source-code replacements for validation.

The C++ pass uses LLVM loops, dominance and ScalarEvolution. It retains loops
with a proven small constant maximum trip count (at most 64); the actual
inner byte-copy bound is 16. Only the unrestricted retry is cut. Values
defined before a cut loop and needed across resumption are spilled; the
retained copy loop keeps its ordinary induction PHI and memory index.
The source's 24-byte local descriptor and eight-byte local sequence move
into record storage. Constant record-relative addresses are recomputed from
the record argument at their uses, avoiding a scalar spill of an interior
record pointer. Four spill slots and four local slots plus six adapter slots
make a 112-byte record. The fixture reserves 1,024 bytes, but the actual BTF
record prototype describes only 112 bytes. The entire diagnostic map is
99,952 bytes, dominated by its trace array; it is not continuation storage.

Phase zero runs the prelude, phase one resumes at the original retry header,
and phase two marks completion. Pending returns have no source answer.
The sixteen-call group stops on completion. Re-entry comes from userspace
test-run calls; this experiment supplies no compiled runtime dispatcher.
Its 4,096-call controller limit detects an incomplete test rather than
returning a truncated sequence. The measured largest history needs 65 source
attempts. Record accesses and local stores remain typed accesses; source
pointer fields and subsequent source reads use the diagnostic nofault reader.
The source's empty assembly compiler barriers remain memory-clobber barriers
in BPF, with x86-only clobber names removed. Any nonempty assembly is refused.
These controlled single-thread histories test neither an SMP ordering
contract nor the full Linux publication protocol.

| Calls per entry | Loaded slots / JIT bytes | Processed / states | Pending returns | Test-run calls | Source reads |
|---:|---:|---:|---:|---:|---:|
| 1 | 385 / 1,832 | 693 / 43 | 1,245 | 1,725 | 28,903 |
| 16 | 448 / 2,117 | 756 / 51 | 75 | 555 | 28,903 |

The unsplit load returns -EINVAL with `infinite loop detected at insn 61`
after 153 processed instructions and ten states. It still contains both
loops, with an 80-byte local-storage adapter and no continuation spills.
Failed-load translated/JIT sizes are unavailable; CSV zeros mean missing
measurements. Both accepted forms have named independent `sequence_step`
successes against nullable memory of extent 112; the group also has its own
success as `parser_group_16`. The diagnostic reader verifies independently.
Every processed-instruction limit is 1,000,000. Counts include the entry and
reader as well as the selected primitive/group. Stack sizes are 40 bytes for
the step, 48 for the reader and zero for the entry/group. All logs retain the
void entry-context `UNKNOWN` size diagnostic before ordinary entry checking;
it does not prevent either accepted load or stand for a named step rejection.

The native guest constructs aligned private byte-layout fixtures: a 48-byte
descriptor ring, four 24-byte descriptors and four 88-byte info records.
The fixture changes fields immediately before selected source reads. Its
histories are diagnostic inputs, not a proof that every snapshot and change
can arise from actual Linux producers. Full-width head and sequence arithmetic
also includes artificial values around wraparound. The native observation
clone logs read offsets, widths, pointer/scalar kinds and values; addresses
are normalized relative to the input allocation. Its inherited function
attributes are cleared because the observation hook logs and stages writes.
The original native function retains its source body and attributes.

There are 96 stable cases: eight initial sequence values including zero and
UINT64_MAX, three head distances, finalized/reusable states and present/lost
data. There are 60 retry cases: three nonzero sequences, failure prefixes of
1/2/16/64 attempts and five causes (reserved, committed, sequence mismatch,
recycling after copying, and ID change before copying). Each retry advances
the finalized sequence by four, exposing an incorrectly retained old value.
On the third state read, the live head advances by 17, exposing an incorrect
reload of the head captured earlier in the attempt. Four additional cases
cover the initial empty state and reserved fallback. All 100 cases without a
failure prefix also execute the uninstrumented native original and match the
observation clone. Only the 60 retry histories require staged native hooks.

For each accepted form, all 160 results, retry counts, exact source-read traces
and final fixture input bytes match the separate native observations. All
error columns are zero, including source-read faults, completed-phase and
invalid-phase behavior and test-run failures. Each form reads 28,903 source
values, at most 1,755 in one case. One-call entries have 1,245 pending returns;
sixteen-call entries have 75. Test-run call totals include one completion and
two phase controls per case. The small CSVs retain the complete comparisons.
This finite differential is not an all-input proof, arbitrary pointer or
lifetime admission, concurrent printk validation, interrupt/preemption
preservation, or a boot result. It changes no product code or verifier budget.

All construction and earlier admission results are retained:

- `results/proto-printk-sequence-verified-steps-20261011-01/` and `-02/`
  stop at host compilation because `InlineAsm` was incomplete without its
  header. Attempt two includes selective-loop preparation but emits no object.
- `results/proto-printk-sequence-verified-steps-20261011-03/` stops while
  linking the reader: `wchar_size` differs between ordinary C and kernel IR.
  Compiling the fixture with `-fshort-wchar` repairs that module flag mismatch.
- `results/proto-printk-sequence-verified-steps-20261011-04/` completes
  148 native cases, then rejects the unsplit and single-step loads: the
  observer incorrectly treated the adapter's record input-address slot as a
  source load and passed a typed record pointer to a scalar helper argument.
  No BPF entry executes. The observer now excludes record-relative loads.
- `results/proto-printk-sequence-verified-steps-20261011-05/` completes
  all 160 native and 320 JIT comparisons after adding advancing retries and
  UINT64_MAX. The step still inherits the source's hidden visibility and
  receives caller-context verification; the group verifies independently.
  It uses 693/6,460 processed instructions for one/sixteen-call entries.
- `results/proto-printk-sequence-verified-steps-20261011-06/` publishes
  the existing step record interface with default visibility after cloning.
  Both primitive and group now verify independently. One-call work remains
  693 processed instructions; sixteen-call work falls from 6,460 to 756.
  The complete comparison counts, native outputs and loaded program/JIT sizes
  match attempt five. Host compilation retains a warning in the included,
  renamed parser driver's unused function; that function is never called.

The recurring distinction is between a typed record-relative address and a
source pointer encoded in that record. Keeping the former as a typed argument
repairs the observed fixture failure. It grants no type, read authority or
lifetime to the latter; those remain compiler obligations before this loop
form could become product code.

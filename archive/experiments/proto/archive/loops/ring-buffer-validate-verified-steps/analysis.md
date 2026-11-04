# Ring-buffer validator result, 2026-10-13

The compiler cuts `rb_validate_buffer.bb.12 → rb_validate_buffer.bb.2`
after a complete record passes all original checks and advances its offset.
The saved tail/data base and offset/count/full-timestamp PHIs resume directly
at the next record's length-helper read. The volatile commit and initial
timestamp are sampled once. [Exact shape and state](README.md),
[every emitted cell](saved-state.csv).

Selection comes from WK's `wk-20261013T184705Z` completed run: the body has
a `loop_bound` failure and lies on 841 overlapping BusyBox paths. Its source
record walk is already inlined; the actual remaining callee is
`rb_event_length`. The physical root returns `i32` and accepts one page
pointer; optimization removed the unused CPU argument. The native root
retains its real length call. The observation clone and BPF forms inline
that same body. No source condition, new KOperation, native entry, memory-copy
routine or product change is introduced. [Selection](priority.csv).

Raw **`results/proto-ring-buffer-validate-20261013-preflight/`** records the
initial extraction refusal for an already-inlined `rb_read_data_buffer`,
root-only inspection, corrected real callee selection and layout queries.
These host setup attempts supply no verifier or execution verdict.
**`results/proto-ring-buffer-validate-20261013-01/`** retains the complete
frozen compiler/controller sources, LLVM IR, objects, separate native and
compiled KVM output, libbpf/verifier logs and guest identities. This first
complete pair passes; no guest failure is hidden. [Attempts](attempts.csv).

The existing Linux #63 diagnostic image, LLVM 18.1.3 and QEMU 8.2.2 are
identified in `context.json.gz` and the two guest command/serial records.
WK uses a different L1 image. On this fixture the unsplit form rejects with
8,193 jumps after 61,005 processed instructions; the source WK body retains
its recorded loop-bound rejection. One step/group independently admit at
422/503 with the unchanged 1,000,000 instruction limit. The changed fixture
memory interface means this is not an isolated original-admission delta.

Each of 2,304 native cases runs the original and the access-observed clone
against the same private input. Both agree with the fixture model on return
and all input bytes. The separate compiled guest runs both admitted forms:
**4,608 comparisons / 121,984 ordered reads**, zero errors and no input writes.
Truncation, malformed/wrapped/signed-negative length and backward-time errors
remain unchanged after earlier suspensions. Pending traces match native
prefixes and leave the result sentinel intact. Final return, repeated
completion and invalid-phase controls pass. [Measurements](measurements.csv),
[compact comparisons](cases.csv), [encoding coverage](coverage.csv).

The report independently parses the native access stream, retaining the
length helper's reads, its original pre-processing length rejection, the
second header read, time-extension/absolute-time word reads and resulting
next-record edge. Its **22,836** recovered edges equal single-step pending
returns; the group has 1,068 pending returns. [Boundary](boundaries.csv),
[per-case recovered edges](native-edges.csv). Initial high timestamp bits,
59-bit correction and overflow remain full-width saved state. Maximum
pending returns 62/3 describe the tested fixtures only.

The experiment establishes this compiler cut for bounded private reader
storage. Typed live page extents, lifetime and continuation context remain
U/runtime work; concurrent page changes are unmeasured. No original admission,
closure or BusyBox boot gain is claimed. WK alone owns whole-image runs.

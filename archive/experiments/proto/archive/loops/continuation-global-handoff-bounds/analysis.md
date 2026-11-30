# Increasing the entry ceiling preserves source completion

Raw: `results/proto-continuation-global-handoff-bounds-20261012-01/`. Frozen
compiler sources and shared cut, selected IR, objects, complete read streams,
commands, stack reports and guest/verifier logs remain compressed. Builds,
guests and extraction pass on the first attempt. The inherited unused-main
warning and nonfatal libbpf token diagnostic remain raw. After publication,
scratch is archived, read back and removed only if every file is preserved.

This answers the [global handoff](../continuation-global-handoff/README.md)'s
recorded next question. It differs from [repeated static calls](../../../../../../experiments/proto/archive/loops/repeated-loop-calls/analysis.md):
that experiment unrolled calls to an authored masked-count arithmetic function.
Here one actual bounded loop repeatedly moves saved Linux state between two
allocations. Historical selection remains `strpbrk`, WK rank 20 with 12,263
recorded compiled callers in `wk-20261011T175901Z`. No new whole-image coverage
or product admission gain is measured. Canonical IR is read in place; only
this named leaf is extracted.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the libbpf
C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 runs real KVM with four
CPUs and 1 GiB. Both fresh guests report Linux `7.1.8-00269-gb809cfaaf37b-dirty`,
#63, GCC 13.3.0, October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the newer typed-store
and global-argument extension image. No kernel, verifier or budget change.

The inherited generic backedge cut retains source cursors and cached bytes
in an 80-byte record. `handoff_once()` has zero arguments, global linkage and
matching BTF. It executes one step, copies a pending record with ten aligned
word loads/stores, invalidates the old phase and changes the selected map.
The entry's LLVM loop uses a 32-bit counter, returns early on completion and
returns pending only after its ceiling. No source iteration count is capped.
All three actual logs independently validate the named handoff, step, copy
and reader; the step and copy arguments retain their nullable 80-byte bounds.
Actual BTF supplies 15 function rows and 108 record-field rows.

| Ceiling | Loaded slots | JIT bytes | Processed instructions | Total/peak states | Pending returns |
|---|---:|---:|---:|---:|---:|
| 8 | 282 | 1,428 | 529 | 36/36 | 56,890 |
| 32 | 282 | 1,428 | 889 | 40/40 | 14,101 |
| 128 | 282 | 1,431 | 2,329 | 54/45 | 3,442 |

The work limit stays 1,000,000. Sizes come from `bpf_prog_info`, work/states
from full logs. Non-entry executable text is 1,936 identical bytes in all
three objects; the 176-byte entry changes only instruction 19's comparison
immediate, 8/32/128. LLVM stack reports stay zero for step/copy/entry and eight
bytes for reader/handoff. Larger ceilings do not duplicate the helper body.
This measured growth is no general bound on verifier work or a cycle result.

The previous eight-call fixture kept four-word events in its frame. That
space cannot cover 128 calls safely. All new forms append a 512-word handoff
buffer after source and byte-trace storage; the byte trace allows 512 events.
LLVM derives the buffer offset from the actual structure layout: 21,568 bytes,
with total source/diagnostic value size 25,664. Existing source array/control
positions stay fixed. Two separate 80-byte record maps make total map values
25,824 bytes, excluding map overhead. This is diagnostic storage, not a
continuation-size increase. The eight-call control is freshly rebuilt and run
with this same layout. The buffer reset occurs outside the measured program.

Fresh native execution checks original and observed Linux code on 1,961
inputs. All three compiled forms match 5,883 pointer results, both unchanged
arrays and every event in 1,390,710 ordered reads. Each form executes 464,308
inner calls and 458,425 pending handoffs. Outer entries, including two re-entry
controls per input, fall 62,773→19,984→9,325. Input 1832 completes 261,631
handoffs and 261,634 reads at every ceiling, requiring 32,706/8,178/2,046
outer entries. Thus larger batches retain this tested source call's completion.
NULL accept is exercised only with the two source-valid empty inputs.

All 1,387,041 executing-address comparisons, 1,392,924 selector checks,
92,082 inactive-phase checks and 74,433 last-copy comparisons pass. Pending
sentinels and completed/invalid re-entry controls also pass. Intermediate
records are overwritten and not individually byte-compared; their executing
addresses, selectors and full source read sequence/results are checked.
Source observations use stock `bpf_probe_read_kernel`, not typed direct
kernel loads. Native code still initializes maps, resets diagnostics and
invokes the next entry without rewriting records between resumes. Typed
source authority/lifetime, faults, CPU/context retention, concurrent switching
and a fully compiled re-entry runtime remain open. Finite matching cases
establish measured behavior, not a proof for arbitrary Linux loops.

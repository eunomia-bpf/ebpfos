# A reject-string cursor has two different reset boundaries

Linux `strcspn` finishes only when the input reaches NUL or a byte matches
the reject string. Its nested `strchr` restarts at the beginning of the
reject string for every input character. The prototype measures that
control-state requirement, rather than another timing method.

Raw evidence is `results/proto-strcspn-nested-steps-20261011/`. Both completed
KVM guests use the in-place canonical Linux 7.1.8 `#10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026` image, four CPUs and 4 GiB. The first executes a static
native user process; the second performs five stock `BPF_PROG_LOAD` calls.
Neither executes BPF entries. [guests.csv](guests.csv) retains commands'
important parameters and serial paths. LLVM/Clang is Ubuntu 18.1.3; BPF
code generation targets v3. The loader uses canonical libbpf `cc0b` and a
256 MiB level-two diagnostic buffer, with unchanged verifier semantics
and budgets. Builds on the host are preparation, not execution evidence.

## Selected real source and failure

The only historical WK row read is `strcspn`, ID 20773 from `002309`.
[wk.csv](wk.csv) records its own-body rejection, 63 root slots and 69 load
slots. That row's cached verdict originates in WK `201109`; the historical
verdict is distinct from the fresh loads here. The selected compilation
cache record and unit are retained under the raw path.

The unit contains the root and a direct one-byte read helper. Its existing
ABI takes a 16-byte scalar tail holding two encoded buffer addresses; the
helper has the existing `arg:untrusted` BTF tag. It retains the outer input
loop and an inlined `strchr` reject-string loop, with source locations at
`lib/string.c:468` and `:331`. The first reject byte is loaded before the
outer loop and retained in the optimized IR. No new memory contract is
inferred from this lowered ABI.

The two fresh real-function objects have identical 63-slot root bytecode.
Global and caller-context static linkage both reject after 143 processed
instructions, with 11 and 12 total/peak states respectively. The global
root's named independent check is present; the static root is checked in
its caller. The reported load instruction 29 maps to root instruction 25,
the comparison setup for the inlined `strchr` at the outer-loop header.
The log records repeated scalar states, not a memory extent tied to the
sentinel. This detects the nested source shape; it does not isolate every
backedge's rejection in a separate experiment. No numeric-length argument
exists here for the caller-range approach used by the memcmp prototype.

## Native completion and deliberately broken continuations

The saved unit is compiled to x86 with only the root symbol renamed
`saved_strcspn`; its body and read helper are retained. The static native
executable supplies the existing tail ABI over private live strings.
An independent oracle builds a 256-entry byte membership set and scans
the input once. Neither calls a native kernel export or serves as a runtime
fallback. The comparison is against native compilation of the saved Linux
IR, not against a newly built kernel or a compiled BPF entry.

There are 40 exhaustive strings over `a,b,c` of length zero through three,
plus six controls for lengths 17, 65 and 257, a late match and high bytes
`80,ff`. All are NUL-terminated and immutable. [inputs.csv](inputs.csv)
retains exact bytes; every ordered pair is tested at all three budgets.
[cases.csv](cases.csv) contains 6,348 rows; [summary.csv](summary.csv)
extracts the native guest footer and maxima. The saved native function runs once per pair (2,116 calls); its answer
is compared with each of the three step budgets. Native source/oracle/step
answers agree in every row.

The step cursor is four 32-bit fields: input offset, reject offset, phase
and sampled input byte. OUTER samples an input byte, finishes on NUL, or
starts an INNER scan with reject offset zero. INNER compares one reject
byte, finishes on a match, advances the input after reject NUL, or advances
the reject offset. DONE returns the completed input offset. Buffers remain
allocated; only the scalar cursor is copied, cleared and restored across
each return. The prototype does not transport typed pointers or replace
an in-flight function.

| Actions per call | Comparisons | Pending returns | Maximum calls |
|---|---:|---:|---:|
| 1 | 2,116 | 243,960 | 17,220 |
| 4 | 2,116 | 60,187 | 4,305 |
| 16 | 2,116 | 14,688 | 1,077 |

Of the 318,835 pending returns, 241,633 retain an INNER scan with a nonzero
reject offset. The largest case scans 257 `d` input bytes against 64 `a`
bytes followed by `b`, needing 17,220 actions. Total work depends on both
string lengths; limiting inner visits to input length alone would have no
source justification.

Two negative controls discriminate the reset boundaries. Resetting the
reject offset to zero on every pending INNER return fails 1,864 comparisons.
All are observed repeated complete scalar states on unchanged inputs;
the next full quantum reproduces the same state, so these are cycles,
not watchdog expiry. No diagnostic watchdog fires. Retaining the previous
reject offset when OUTER advances instead changes 1,341 completed answers.
For example `ba` with reject string `aa` should return one; the broken
cursor starts the second scan at reject NUL and returns two. Counts include
the three budget variants. Pending `-1`, invalid-fixture `-2`, cycle `-3`
and diagnostic watchdog `-4` remain distinct from completed prefix lengths.

This compares answers and work partitions on immutable strings. It does
not compare read-event arrays, faults or concurrent changes. In particular,
the hand-written phases reload the first reject byte between input bytes,
whereas the saved optimized IR caches it. Their agreement here establishes
no equivalence under concurrent mutation or preservation of every source
memory observation.

## Stock admission of the small step shape

The BPF fixtures compile the same `action` implementation over two 512-byte
arrays in one private map value. Index checks refuse invalid fixture cursors
with `-2`; they are not source `strcspn` exits and establish no kernel string
extent. All tested native strings finish within these buffers. A global
entry runs at most the stated number of actions and returns pending when
its quantum ends. The source count remains visible to the verifier; no
bytecode rewriting, hidden backedges or verifier budget changes occur.

| Fixture budget | Translated slots | Processed | Total states | Peak states |
|---|---:|---:|---:|---:|
| 1 | 57 | 58 | 4 | 4 |
| 4 | 60 | 550 | 47 | 43 |
| 16 | 60 | 23,762 | 619 | 82 |

[admission.csv](admission.csv) retains all five load verdicts, statistics
and raw log paths; [btf.csv](btf.csv) retains function linkage. Successful
slot counts come from translated `bpf_prog_info`; rejected counts describe
the assembled load program. Success rows' errno 22 is stale, and `rc=0`
determines admission. The three fixtures have one global entry and no
separately verified kernel-string subprogram. Larger quanta buy fewer
native re-entries here but cost more verifier work even at the same loaded
slot count. This finite set is neither a maximum admissible quantum nor a
runtime performance measurement.

The compiler still needs a generic transformation over actual loop cuts,
typed buffer extents/references and exact live values, plus a compiled
runtime that resumes pending work in a legal context. Strings have no
numeric length parameter, and their source sentinel is a completion
condition rather than a verifier-visible bound. These results supply that
source obligation and a stock-admitted fixture shape, with no WK credit.

All execution and preparation output remains compressed under the cited
raw directory, including `native-guest-output.tar.gz`,
`stock-guest-output.tar.gz`, serial logs, emitted objects and `work.tar.gz`.
Extraction requires the completed guest records. Scratch is eligible for
retirement only after this analysis and its CSVs are committed and pushed;
compressed raw evidence remains retained.

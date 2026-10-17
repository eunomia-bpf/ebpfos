# Stock may_goto on live Linux loops

## Question

Can the stock `may_goto` escape make real Linux string loops verifiable, return
an error when its budget expires, and complete an actual BusyBox workload
without reaching that escape? Earlier READMEs measure returning steps and
source bounds, not this instruction or its error exit.

## Setup

C++ [shape.cpp](shape.cpp) clones canonical `strnlen`, `strcmp`, `strncmp` and
`strlen`, retaining their original arithmetic, branches and byte reads. Source
reads use checked `bpf_probe_read_kernel` calls for this diagnostic. LLVM 18
has no `may_goto` assembler mnemonic; the compiler emits the stock instruction
through the same `asm goto` byte spelling used by Linux's `can_loop` fallback.
The branch is visible to the ordinary verifier. No bytecode is rewritten.

Paired kprobe/kretprobe programs save each actual call's arguments by thread
and function, then compare the transformed result with the original return
before the native caller resumes. Signed comparator results use their original
i32 bits. The original function's behavior is not replaced by the observer.
All eight programs load and attach in each boot; every program receives normal
verification. A shared byte reader has its required nullable-argument check.

Separate real four-CPU/1-GiB KVM boots run the same 24-round BusyBox workload:
create/copy/compare files, pipes and byte counts, directory/path operations,
proc/sysfs reads, hostname writes and a final hash. The native boot observes
original returns only; the second executes the transformed loops as well.
`strncmp` receives no workload calls and gets **no execution credit**.

Both use the existing Linux **7.1.8-00269-gb809cfaaf37b-dirty #63** image,
GCC 13.3.0/binutils 2.42, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF is **18.1.3/v3**. This historical diagnostic image is distinct from
current WK's image and pristine upstream. Checker rules and limits are
unchanged; the retained last-program log reports **281 processed / 1,000,000
limit**. That number is not a sum over the eight loaded programs.

## Result

| Actual Linux loop | Workload comparisons | Byte reads | Taken back edges | Maximum per call | Exhaustions/errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `strnlen` | 596 | 6,258 | 5,662 | 12 | 0 / 0 |
| `strcmp` | 2,854 | 31,480 | 12,886 | 16 | 0 / 0 |
| `strlen` | 7,118 | 85,951 | 78,833 | 33 | 0 / 0 |

All **10,568 comparisons** match, and separate-guest workload output is
byte-identical, including 24 files and their final SHA-256. This confirms
non-exhaustion for this executed workload, not for every valid Linux input.

A separate stress phase calls the actual three original functions on valid
**8-MiB** strings in a small native module. Each transformed body reaches the
escape once, at **65,536 taken edges**, returning **-110 / `-ETIMEDOUT`**.
Original native results remain 8,388,608 / 0 / 8,388,608. Other short calls
caused by module loading are counted separately in [stress.csv](stress.csv).
Its three expected comparison errors are the three deliberately exhausted
bodies; the workload still has zero errors. These controls demonstrate an
error path rather than merely declaring that it was never used.

## Exact shape for U

| Function | Original edge | Values retained on the ordinary edge |
| --- | --- | --- |
| `strnlen` | `%11 -> %6` | Advanced cursor `%13` and decremented i64 count `%12`; original start/end pointers retain the source exit calculation |
| `strcmp` | `%12 -> %3` | Advanced right/left cursors `%13/%14`, after equal non-NUL bytes; mismatches and equal NUL remain source exits |
| `strlen` | `%2 -> %2` | Advanced cursor `%6`, after a non-NUL byte; original start remains live for the pointer difference |

LLVM LoopInfo identifies the taken back edge. Split it, retain PHI incoming
values on the new normal edge, and emit **stock `MAY_GOTO` to an error block**.
The fallthrough branches to the original header. The error block records
exhaustion and returns -110 from a widened diagnostic i64 interface. All source
returns preserve their original value bits. The named source IR is retained
as `source.ll.gz`; `strncmp`'s unexercised extra edge remains separately listed.

There is **no saved continuation record or re-entry**. Original loop values
remain ordinary SSA/register/stack values in one invocation. The 32-byte
`State` is observation data (reads, edges, exhaustion, read faults). The stock
x86 JIT supplies its own counter/timestamp stack slots. In this kernel it
starts at 65,535, periodically checks a **250-ms** interval and refreshes the
counter if time remains. It is not a configurable total-iteration bound.
Long-input escapes at the first check are consistent with expensive observed
byte reads; no source or verifier budget is raised.

## What it teaches

The instruction admits these loops and stays off their error exits on the
measured workload. It also changes behavior on valid longer inputs. U can
use this exact shape to evaluate an explicit timeout policy, but it is **not
an equivalent replacement for arbitrary Linux loops**. A caller needs an
error channel and must handle partial effects; the three exercised bodies
here only read source storage. No bound inferred from this workload is a
proof of universal non-exhaustion. Observation costs are included; no speedup
or uninstrumented timing is claimed.

The prototype changes no product code, kernel image, verifier analysis or
limit. It supplies no WK admission, BusyBox kernel replacement or boot credit.

[Short analysis](analysis.md), [workload CSV](workload.csv),
[stress controls](stress.csv), [measurement](measurement.csv),
[boundaries](boundaries.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-may-goto-live-20261015-01/` through `-08/`.

```sh
python3 experiments/proto/archive/loops/may-goto-live-loops/run.py --out results/<fresh>
python3 experiments/proto/archive/loops/may-goto-live-loops/report.py --raw results/<fresh>
```

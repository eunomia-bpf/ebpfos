# Measured scope

Raw evidence is `results/proto-sched-placement-linked-cost-20261015-01/`:
`attempts/02-native/02-native/`, `03-compiled/03-compiled/`, and
`04-context/04-context/`. Each contains compressed controller output, return
code, clocks, verifier logs and extracts; the compiled run also retains actual
JIT bytes. Host build/audit/control receipts are in `attempts/01-build/`,
`image-build-01/`, `image-build-02/`, `audit/`, `controls/` and top-level setup
receipts. No whole-image compiler batch was run.

The baseline ELF is byte-for-byte RT's published
`af92c343fd048da06ed57bed1ae70befa2e924a03f431016848e5ecca199b939` object.
All 121 originals and 19 support globals are retained; the load driver makes
141 checked functions. The combination adds one pure scalar function, making
142. The exact 356-row table is unchanged. [Identity](identity.csv),
[admissions](admissions.csv), [artifacts](artifacts.csv).

| Form | BPF slots | Processed instructions | JIT bytes |
|---|---:|---:|---:|
| original | 3,410 | 17,615 | 21,390 |
| inline placement callee | 3,466 | 17,718 | 21,776 |
| accounting high-zero division | 3,418 | 19,931 | 21,430 |
| inline + accounting range/outline | 3,483 | 20,228 | 21,886 |

Each has five syscall-context admissions and one non-sleepable replacement
admission. No refusal or limit change is omitted. Replacement-context loads
do not publish native entries. Every unchanged original's normalized BPF body
matches: only placement changes for inlining, accounting for division, and
those two for the combination. [Bytecode](bytecode.csv), [IR](ir.csv),
[frames](frames.csv), [executed code](code.csv).

# Inputs and timing

KVM uses four configured CPUs, 2 GiB, `maxcpus=1`, CPU0 affinity, TSC selected
before and after, BPF statistics disabled. Native and compiled runs use the
same derived native image (boot digest in [guests.csv](guests.csv)). Native
`.text.place_entity`, `.text.avg_vruntime`, `.text.cputime_adjust` and complete
BTF match the borrowed image exactly: [native audit](native-audit.csv).
Executed C/C++ matches the archived source: [source replay](source-replay.csv).

Cold publication resolves function names/indices, holds program references,
and patches ordinary static-call sites. A publisher mutex covers entire test
batches. Lookups, validation, locking, preparation, oracle calls and restoration
are outside each measured interval; the interval contains a direct call plus
two ordered TSC reads. Native calls inside the source body remain timed.
Preemption and interrupts are disabled during each controlled batch. This
does not prove whole-task drain, NMI-atomic publication or physical retirement.

Placement constructs 32 distinct native C records of the actual `cfs_rq` and
`sched_entity` types, with BTF size/member assertions. Sixteen cases vary empty
versus populated queues, current pointer/on-rq state, signed lag and average,
weight shifts, custom slice, relative deadline, initial flags and a heavy new
entity. Inputs have positive valid divisors and do not test the warning/error
path. `sched_feat` uses the real scalar global in this configuration
(`CONFIG_JUMP_LABEL=n`); no feature key or global is forged. The source reads
real Linux globals through U's existing typed lowering. These C-constructed
objects are not BPF maps. The fixture does not call normal enqueue machinery.

Accounting uses the current task's real `prev_cputime`. Its original lock
functions protect snapshot, reset and restoration outside timestamps. Every
source call resets the same previous values before timing, so a 32-call record
does not silently become 31 filtered calls. Nine distinct conditions cover
filtered, zero-system, zero-user, small/32-bit-edge products, large factors
with zero high half, wide high half, monotonic correction and near-maximum
values; indices9–15 repeat the first seven. The original 64-round fallback and
two native lock calls remain. All fixture bytes and final written accounting
fields are compared to native, then deterministic return/state extracts are
compared across the separate guests.

There are 63 individual-call and 31 32-call records per input/copy/direct arm.
The latter are means of 32 separately timed calls, not one amortized clock
pair. Per-copy median/p95/p99/min/max preserve outliers. The table in README
uses medians of five copy medians. [Checks](checks.csv) credit only recorded
windows: 150,400 and 1,688,000 timed calls. Warmups/oracle requests add 231,200
timed calls and the kernel separately executes an untimed native comparison
sequence of the same length for every request. These are not additional
recorded samples. No clock-floor subtraction is made.

# Attribution and limits

Whole121 static inventory: ten spilling originals /176 B, 41 roots with 63
named NULL checks, eight roots /ten source-level loops, six roots /twelve
native source-call sites. Support helper loops/guards are not included in those
root counts. Moving accounting arithmetic into a helper lowers original-frame
bytes to152 and root loops to nine, while the complete helper loop still
verifies and executes on wide inputs. Counts do not establish dynamic costs.

1. Wide division is the largest controlled removable excess here. Small input3
   is native28.13, original185.63, guarded33.44 and combined28.13 ns. Input4 is
   25.94/182.19/30.00/27.19. Actual native calls and memory guards remain.
2. Inlining placement's actual compiled callee removes a BPF call and ten
   static frame operands; it does not remove its 24-byte spill allocation.
   Input medians save0.63–3.13 ns. One copy/input has a −0.31 ns control-adjusted
   contrast; the five-copy median remains positive. Parent memory guards grow
   four→eight as callee guards move into it; checks were not disabled.
3. Accounting outlining reduces seven spill slots to four, with none in its
   pure helper. It also skips limb work on small operands, so the additional
   3–6 ns improvement over the high-zero form is not a per-spill latency.
4. Native boundary calls, NULL checks and saved loop state have separate
   historical controlled studies linked in handoff. This run does not retime
   or assign a universal cost to them. Small unchanged controls move by up to
   a few ns; wide tails move substantially. Guard-only wide-copy regressions
   reach11.56 ns; the combined wide-input medians are about0.94 ns slower.

For example, 32-call-mean p99 for accounting input3 is native28.75,
original187.19, combined30.31 ns. For wide input6 it is32.81/185.94/477.82 ns:
the latter tail is not erased by the favorable small-input result. Individual
call p99 is reported separately. [Full contrasts](contrasts.csv).

[Coverage](coverage.csv) retains 99 historically timed names /121, with only
two retimed on this object and 22 lacking controlled timings (three always
trap). New WK `215253Z` has234 own admissions; both measured names remain own
admitted but are not closure-complete there. That newer compiler/image is not
this timing cohort. RT's real-path observer windows also have different
inputs and instrumentation, so they are not added to this body ranking.

The first native fixture build refused a guessed member name; `sum_shift`
fixes it before any guest. One host frame audit was interrupted because it
repeatedly scanned the complete MIR; one-pass indexing reuses the compressed
output. Both receive zero execution credit. The complete-product recognizer
accepts the real expression and refuses corrupt high/low expressions:
[controls](controls.csv), [diagnostics](diagnostics.csv).

Finished raw output was retired after the measurement commit was pushed;
[cleanup record](cleanup.md) retains the removed path and byte count.

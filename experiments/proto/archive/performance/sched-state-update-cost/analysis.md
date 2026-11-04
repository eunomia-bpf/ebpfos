# Measurement

Raw evidence is `results/proto-sched-state-update-cost-20261015-01/`:
`attempts/03-native`, `05-compiled`, `06-share`, `07-clean`, `08-paired`, and
`rt-context-01`. Six real KVM boots use four CPUs, 2 GiB and taskset CPU 0.
The native and compiled timing arms use the same diagnostic image and TSC
clock before and after execution. They execute separately. The paired guest
holds three independently loaded copies of each full form resident and
alternates them, including native controls. See [guests.csv](guests.csv),
[bindings.csv](bindings.csv) and [toolchain.csv](toolchain.csv).

No Linux body is rewritten by hand. The baseline is RT's complete
`final/component.o`, SHA256
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`.
All 135 original GLOBAL functions are independently checked on every load;
the linked objects have 153 total functions including existing helpers.
Three copies each of baseline, cleanup control and quotient reuse load in the
separate arms; another nine objects load together in the paired guest.
Baseline and quotient reuse also load through RT's actual non-sleepable
`TRACING` / `BPF_TRACE_REPLACE` entry context, for **20 successful full-object
admissions**, not 20 installed sets. The latter use 15,517 and 15,519 processed
instructions, respectively, against the unchanged 1,000,000 limit and all
842 writer rows. [Admission extract](admissions.csv),
[RT context](rt-context-admissions.csv).

The small native diagnostic uses unshared, initialized instances of the exact
native `rq`, `sugov_cpu`, `task_struct` and `sched_attr` layouts. Native BTF
sizes and all named non-bitfield offsets are checked against native headers.
Objects are never linked into real runqueues, tasks, governor lists or timers.
Globals remain actual typed kernel storage; min/max deadline parameters and
the fair base slice are read from Linux's real objects. Private object test
inputs are not substituted for globals. The native originals run on identical
arguments and freshly initialized object bytes before each measured window.
After the entire window, the diagnostic compares complete object bytes for
every call and the sum of returned values, and records eight logical state
words. All **309,072 windows / 3,468,840 timed calls** match. Warmup, reference
calls and verification work are additional untimed calls.

Each input/copy/path has 63 single-call windows and 31 windows of 32 calls.
The measured window contains the same loop and result-array writes on both
paths; it is not a subtraction of two timers. Locks, program pinning, target
lookup, cold patching, object initialization, native reference execution and
full byte comparisons occur outside the entire TSC window. IRQs and
preemption are disabled before the window. BPF timing statistics are disabled.
Calls reach independently verified JIT bodies through patched direct calls,
without call-time locks, atomics, maps or target lookups. This controlled
fixture holds its publisher mutex during each trial; it makes no claim about
whole-kernel call draining or RT's publication protocol.

Input cases include governor boost/pending states and elapsed times on either
side of the 4,000,000 ns tick boundary, load/idle updates, deadline period zero,
equal or unequal to deadline, zero runtime, and a special scheduling flag.
Some parameter combinations deliberately reach the source helper outside its
normal caller's validated domain. They are defined diagnostic inputs, not
claims about BusyBox frequency or normal scheduler state. No supplied sample
is promoted to an equivalence proof. The source parameter checker is measured
separately and rejects invalid combinations as native does.

# Arithmetic change and attribution

The exact C++ rule is in [shape.cpp](shape.cpp). It recognizes two unsigned
64-bit divisions with the same pure numerator expression. The first divides
by a selected denominator and joins a zero result on its original zero test.
That joined value dominates the second division. At the second division,
compare the two actual denominator values. If equal, reuse the first joined
result; otherwise execute the original second division. A new PHI selects the
result. Preserve original zero/overflow/special-value tests, loads, writes and
contracts. Apply ordinary InstCombine and dead-code removal only to the
changed function. The recognizer is structural and contains no function name;
its one match in this linked object is `__setparam_dl`.

Host controls reject a different numerator, nonzero first join value and an
inverted zero-test edge; restoring each original shape recognizes it again.
These are recognizer checks, not semantic proofs. Normal verifier checks are
still mandatory. A cleanup-only control produces the exact baseline bytecode
and JIT body. Re-emitting all three objects reproduces their earlier bytes.
All 134 other original computations stay identical after resolving the stored
`cpupri_find` function-address relocation; 133 are raw-byte-identical.
[Bytecode extract](bytecode.csv), [RT object](rt-context-bytecode.csv).

The JIT deadline setter grows from 349 to 357 bytes and still contains two
static division instructions, but the new equality path executes only the
first. The same four protected read guards remain. Baseline native is 144
bytes. [Code](code.csv) and [frames](frames.csv) distinguish code generation,
protected reads and register spills. No native call, source loop, saved loop
state or register spill exists in any of these eight measured BPF bodies.
Compiler NULL checks and protected record-load guards are distinct operations.

The paired 32-call window results below are medians over the three copies.
The savings column instead summarizes trial-paired differences, so it need
not exactly equal the difference of separately summarized medians.

| Deadline setter input | Baseline ns | Reuse ns | Paired saving ns |
|---|---:|---:|---:|
| 0: implicit period equals deadline | 14.69 | 10.63 | 4.06 |
| 1: explicit period equals deadline | 15.00 | 10.31 | 4.38 |
| 2: period differs | 14.69 | 14.69 | 0.00 |
| 5: zero input | 10.00 | 10.31 | −0.31 |
| 7: special flag / maximum runtime | 9.06 | 9.38 | −0.31 |
| 10: large equal period and deadline | 15.31 | 10.31 | 5.00 |

Unchanged `sugov_iowait_apply` and the native controls have zero paired median
differences in these six cases. Cleanup-only target differences are also zero.
The 31-window p99 is the maximum sample and is noisy: input 0's baseline/reuse
p99 is 16.56/17.19 ns, despite its median improvement; input 10 is
16.88/11.88 ns. All tails and placement spreads remain in the CSVs. Timing
resolution is about 10 ns for a whole window, or 0.3125 ns per call for 32
calls. Do not claim a universal tail improvement or a workload-weighted gain.

The largest remaining gaps here are `__checkparam_dl` (median input cost
4.69 native /13.75 compiled ns) and `dl_param_changed` (4.06/11.25 ns).
Their JIT bodies contain six and eight protected record-load guards, versus
none in the four near-native record updates. They also include one and two
compiler NULL checks and longer branch sequences. These observations narrow
the cause to generated access/check code; they do not isolate each guard's
nanoseconds, justify removing checks, or prove that all input paths pay the
same gap. A proposed elimination needs a real typed producer and complete
existing argument/field contracts. No unchecked argument is marked trusted.

# Scope, failures and handoff

[Coverage](coverage.csv) keeps the complete RT 135-name inventory with spill,
NULL-check, native-call and loop counts. Timing coverage is now 82 names,
including the previous 74; 53 are untimed. Across the fixed inventory only
one of four functions containing loops and two of five with native boundary
calls are timed, so a full-set dynamic ranking or saved-loop-state cost is
still unmeasured. See [handoff.md](handoff.md) for measured priorities and
existing controlled compiler changes, without inventing percentages for the
unmeasured set.

WK completed a newer, different-context table during this measurement:
`wk-sched-compiler-refresh-20261015T161029Z`, 551 compiled /168 own-admitted
/82 closed of 827. Six selected names remain admitted there. Both governor
bodies now stop on typed-object transport in that context, although the
retained RT object passes every load here. Preserve these different identities;
this diagnostic neither revokes historical execution nor restores latest WK
admission. The subsequent 172810Z refresh is pending at extraction time.

RT still owns the BusyBox switch and rollback journal. Its retained
`entry-kvm-01-compiled` evidence has 87 entries published together and six
compiled functions observed. There is no same-input body attribution in that
observer run and no new real entry published here. Its empty stop-machine
callback does not prove old calls have drained; old-program retention is a
separate obligation. [Callback-layout diagnosis](../../../../../archive/experiments/proto/archive/native-abi/sched-callback-layout/README.md)
provides P/RT a concrete way to test 23 of the remaining 24 preflight refusals.

Raw failures remain compressed: first carrier compile used a literal macro
slot instead of a generated constant; the second link hit the retired pahole
path. The final link restores only the retained pahole 1.31 tool and borrows
canonical image/BTF/IR in place. Native executable prefixes of all 19,752
original sections and 2,599,655 original BTF bytes are unchanged; final native
bodies differ only in normal link relocations. No kernel product code or
verifier/JIT is changed by this prototype. [Native sections](native-sections.csv),
[BTF](btf.csv). Raw scratch is retired only after this analysis and extracts
are pushed; earlier PX2 `.build` trees are already absent.

Replay: `run.py --out <raw> --stage build`, `image.py --out <raw>`,
`run.py --out <raw> --stage variants`, then stages `native`, `compiled`,
`clean`, `share`, `paired`; `context.py`, `report.py`, `audit.py` take the same
`--out`. These borrow RT's fixed retained inputs and original native headers;
they are a small diagnostic, not a whole-image batch.


Retained artifacts: `results/proto-sched-state-update-cost-20261015-01/work-retained.tar.gz` preserves 156 regular files and 20 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.

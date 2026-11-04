# Retain callback prototypes and compose nested source providers

The scoped pipe-control cut grows **3→4 complete graph admissions and 1→2
linked entries**. The new composed graph, `do_proc_uint_conv_pipe_maxsz`, runs
192 times at its original Linux entry while BusyBox reads/writes the actual
pipe-size sysctl. **New whole-image names: 0**: both selected entries already
appear in the committed 3,603-name union at `40c9c034a`. This is new composed
source execution evidence, not another whole-image count or independent WK
own-body admission. [Counts](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/summary.csv),
[headline](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/headline.csv).

Raw output: `results/rt-pipe-conversion-20261019-01/`. Eight names from the
existing pipe/allocation refusal cut select only configured `fs/pipe.c` and
`kernel/sysctl.c`. The named source pipeline uses their original Kbuild recipes,
full ordinary compilation, field extraction, actual L1 verification and the
same link/unlink/rollback framework. No function-specific runtime handling,
source rewrite, native registration, verifier change, budget increase or new
per-call operation is introduced.

## Two generic repairs

The first arm reproduces two code-generation stops: callback-taking helpers
remain extern calls with more than five arguments. The prior source join only
includes direct providers. The second arm adds dependency-first source
composition within the finite selected cut, using byte-identical compiled
inputs. Each child join passes the existing logical-source and physical-ABI
checks before its caller consumes it. Cycles and failed child joins refuse;
already admitted root graphs retain their earlier version. No unchecked
transitive module is passed to LLVM symbol coalescing. This arm alone gives
**no admission or linking gain**.

The retained refusal identifies the second defect: `proc_uint_k2u_conv` is used
only as a callback address in the pipe TU. Its LLVM declaration has no source
prototype. The existing Clang witness collector visits direct calls, so it
misses the actual declared callback type. It now visits function references,
including callback operands and table initializers. Unsupported declaration or
parameter annotations remain excluded; the strict source comparer is unchanged.
The existing LLVM pass consumes and removes the compile-time witnesses before
lowering. Real O0/O2/Os controls check preserved source types, continued tag
refusals, identical executable IR bodies and identical native instructions.
[Controls](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/controls.csv).

Fresh compilation with that witness repair makes all three selected source
joins pass. The new graph includes actual `proc_uint_conv`,
`proc_uint_k2u_conv`, `proc_uint_u2k_conv_uop`, `round_pipe_size_ul` and
`u2k_pipe_maxsz` source bodies. All three earlier complete admissions retain.
The full graph admits on the unchanged image and passes native-entry checks;
no partial graph is promoted to a complete component.
[All eight outcomes](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/comparison.csv),
[join receipts](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/retained-joins.csv).

## Real call path and state checks

Three source arms each run separate native/compiled BusyBox guests with
continuous FIFO traffic and the same named switch/restore sequence. The final
callback-specific pair adds reads, rounded writes, rejected writes and explicit
restoration of `/proc/sys/fs/pipe-max-size`. Native `proc_dopipe_max_size` and
its parser invoke the callback at its actual entry; the switched callback
executes the composed helpers and writes the real scalar state. The parser,
locking and unrelated pipe functions remain native. There is no test entry
calling the selected body.

The final pair passes **264 cases in six windows**, with five exact compiled
stdout comparisons against the separate native window. Each window checks
32 successful rounded writes/readbacks, 12 rejected writes with unchanged state,
and final restoration. The compiled guest switches **2→0→2→0**;
10 entry-word checks and four decoded nonzero targets pass. Removable observers
record **192 compiled callback calls**, with zero calls to the other linked
entry `proc_uint_k2u_conv` (its code is also composed inside the callback).
The final native/compiled FIFO checks are 32/701, all correct. The preceding
three pairs are retained separately; they do not add callback-specific cases.
[Callback checks](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/callback-checks.csv),
[entry readback](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/callback-checked-run/live/readback.csv),
[calls](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/callback-checked-run/live/functions.csv),
[background checks](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/background.csv).

The first callback pair fails during phase zero in both guests: the fixture
incorrectly expects `4294967296` to refuse. Original Linux converts the callback's
ulong argument to `round_pipe_size`'s unsigned int, then rounds zero to 4096.
The corrected fixture explicitly expects that native behavior. Both failed
guests and their outputs remain; they had not switched an entry.
[Retained failure](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/retained-failures.csv).
An initial resume also lacked the copied named manifest and starts no guest;
its traceback is retained. An initial declaration control executed the old
plugin before its rebuild finished and reproduces the missing-callback failure;
the final plugin passes all three optimization controls. The initial unittest
command names a nonexistent module; its 22 successful checks and import error
are retained, followed by the correct 34-check source suite and 22 common named
protocol/history/recovery controls.

## Limits and next barrier

This provides bounded return/state observations for this sysctl workload;
it does not establish arbitrary argument equivalence, competing mutable writers,
per-process policy routing, a second independent pipe implementation or a
usefulness benefit. The group and residency trials' negative usefulness results
remain unchanged. PoCs 5/6 and complete pipe/allocation replacement remain open.
The frontend repair removes a callback-evidence refusal class; it does not erase
incomplete source records, pointer contracts or unknown callback sets.
`proc_dopipe_max_size`'s larger composed graph still stops at `_printk`'s source
ABI mismatch. Independently selected open-callback helpers still refuse.
The header-only field table is retained: the callback writes its scalar pointer
argument through the checked argument contract, rather than acquiring direct
named kernel-field authority.

No new timing study is run. Per-call median, tail and binding cost are
**unmeasured**; observed workload durations receive no performance credit.
Execution uses retained image72, the frozen `0d3c5f9ab` compiler plus the earlier
NULL/source-closure additions, Clang/LLVM18.1.3 and the actual L1 verifier;
it does not measure the current kernel gitlink. The exact tools, source and
image hashes are extracted beside the analysis.
[Identities](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/identities.csv),
[actual intervals](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/interval.csv).

After analysis/CSV commit `552547886` was pushed, exact archive-to-file checks
preceded retirement of1,544 own files/28 symlinks/46,121,910 logical bytes from
the step's build subtree and eight expanded result directories. Borrowed
images/compiler inputs and the two active RT SDK roots remain. Both ZIPs and
top-level logs/commands/publication records remain. Restore outputs.zip from
the repository root before re-extraction; inputs.zip retains the selected
source/build products. [Archives](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/archives.csv),
[retirement](../../archive/experiments/rt-live/pipe-conversion-20261019-01-data/retirement.csv).

On the subsequent controller-unlink step `7ffa3113e`, retired this run's
pushed outputs.zip (3,067,069 bytes), the largest inactive
RT output archive, after44 core reader CSVs reproduced byte-for-byte. inputs.zip,
analysis and committed extracts remain;earlier full output-replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-retirement-20261019-01-data/retirement.csv).

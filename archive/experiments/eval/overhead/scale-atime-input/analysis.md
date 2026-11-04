# Access-time decisions and input iterator cleanup

Eight separate native/compiled KVM boots pass312 workload windows, adding two
real-entry body comparisons. Both original functions load, link and restore;
9,600 retained samples have zero recursion losses, unmatched returns,
migrations or read failures. Both forms use the same monotonic clock with
TSC clocksource checks. [Window checks](workload-checks.csv),
[entry counts](scale-counter-totals.csv), [repeat prices](scale-function-repeats.csv).

| Function | First repeat, native→compiled ns | Second repeat, native→compiled ns | Actual root code |
|---|---:|---:|---|
| `atime_needs_update` |45→70|40→70|86→162 instructions; four checked-read calls, three explicit NULL guards, one adapted native `current_time` call.|
| `input_seq_stop` |30→40|30→40|12→24 instructions; two checked-read calls, four explicit NULL guards, a separate unlock helper.|

The complete reachable generated graphs contain222 instructions/757 bytes for
the access-time function and73 instructions/238 bytes for iterator cleanup.
Each has one native-call boundary. The iterator root's immediate call goes to
its compiled forwarding helper, which calls `mutex_unlock`; native Linux
inlines the fast unlock and jumps to its slow path when needed. Root-only
native-call counts therefore miss that nested boundary. All44 actual exported
JIT functions and16 paired native/JIT roots were decoded across four loaded
copies. No root has generated loop checks or loop-state storage.
[Root counts](scale-code-counts.csv), [reachable graphs](graph-code-summary.csv),
[actual call destinations](graph-code-edges.csv).
These static changes explain additional work without assigning a timing tax
to each check or boundary.

The access-time source is unchanged, with its original `make_vfsuid` and
`make_vfsgid` bodies already composed. The broader image supplies the original
clock helper through its checked native-call interface. The iterator reuses
the exact prepared object from the preceding catalog study. This is source
composition and image coverage, not a new compiler/verifier rule.
[Source outcomes](source-outcomes.csv).

Each main boot checks192 strict-access-time reads: reset a file's timestamp
to2000, read known bytes, verify access time advanced, and verify modification
time, size and mode stayed correct. It also checks390 complete input-device
listing reads using17- and4096-byte buffers, with byte-for-byte readback and
matching output digests across arms, plus192 exclusive tmpfs creates. Totals
are1,536 access-time reads,3,120 listing reads and1,536 creates. The ordinary
BusyBox, file, pipe and process checks also pass.

Body classes match repeat, workload window, CPU, suspension state and pointer
NULL state. The iterator's second formal is unused in both original/prepared
IR and excluded by the existing argument analysis. Inode/path contents and
object identities are not equated. Access-time workload windows include
executable/output-file accesses: their80 retained samples contain both zero
and one returns, with equal result sets but sometimes different frequencies.
An initial host extraction incorrectly required every return to be one; its
failure is retained and corrected. The fixture's timestamp checks establish
its requested behavior; these window prices do not isolate its64 reads.
[Prices by workload](per-job-body.csv), [all matching classes](scale-matched-classes-00.csv).

Probe-free workload ratios, by repeat, are BusyBox1.144/1.392,
files1.291/1.711, pipes1.113/1.386, processes1.220/0.817,
access-time reads3.155/0.964 and input listings1.030/1.263.
Large/reversing workload intervals are not explained by the short sampled
bodies alone. Three windows per job/repeat, mutable kernel state and shared
host scheduling limit causal attribution. These replace two entries, not a
completed compiled OS; body times include probes and exclude the binding
jump. [Ordinary and observed timings](scale-workload-ratios.csv).

Two four-boot pilots pass48/52 windows and retain1,440/1,600 samples; both are
excluded from main prices. The first preserves the conservative full inode
address and has no access-time input match across boots. The second uses the
explicit coarse pointer classes and adds the checked timestamp fixture.
One focused admission guest verifies the newly composed original; no
whole-image batch runs. Host setup refusals and the graph reader's file-glob
repair remain in the compressed setup notes; they are not guest failures.

Raw: `results/u-overhead-atime-catalog-20261019/` with `source/`,
`pilot-ready/`, `pilot-coarse/`, `primary/`, consumed `inputs.zip`,
`source.tar.gz`, `derived-inputs.zip` and `comparison-inputs.zip`.
The latter freezes readers, assembly and consumed tables; exact earlier
compiler/audit snapshots remain cited by the preceding catalog study.
LLVM18.1.3 and inherited L1 Linux7.1.8 checks/budgets are unchanged.
No canonical IR, BTF or image is copied. [Replay checks](readback.csv).
Source annotations added: **0**.

Current coverage is **225/279 body comparisons,229 sampled/235 active**;
227 have any matched span. Fifty-four body prices remain missing:44 inactive,
six active/unobserved and four without common non-suspended classes,
including two suspended-only comparisons. Main comparisons and helper/reader
diagnostics total226 KVM boots/5,200 passing windows. Original266-name reports
stay frozen; RQ2 remains incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv).

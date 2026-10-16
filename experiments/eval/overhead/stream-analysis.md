# Continuous-client and BusyBox costs keep observation and policy separate

Two ordinary native/unchanged-copy/policy triples reverse guest order and
policy source-slot order. Three additional guests count native/unlocked policy/
default-locked policy entries. Each guest uses four workers pinned to CPUs 0–3,
with one persistent 256-byte libsodium allocation per worker. Each warms 4,096
updates with four fork/COW checks, then runs until STOP. The controller issues
32 trial requests at approximately 20 ms intervals, two faulty admissions in
compiled guests, then restores native code and waits another 100 ms.

Every 64 updates the C client retains the sum and maximum of all timed
RW/update/NOACCESS pairs, exact maximum endpoints, and the last pair as a
systematic sample. Each pair changes 32 words plus a shadow. Validation and CSV
writes occur between blocks; COW every 1,024 updates has separate intervals.
The full-stream pair maximum covers every timed pair, with interruptions
included. Sample p99s use only one pair per block and are not whole-stream p99s.
Neither measure includes the complete COW or allocation/free lifecycle.
[Worker pair maxima/sums](../switching/stream-worker-latency.csv),
[sample distributions](../switching/stream-sample-latency.csv),
[COW distributions](../switching/stream-cow-summary.csv).

Complete resident-window throughput includes intervening validation, COW and
reporting time. Whole blocks fully inside a window supply a completion lower
bound; every intersecting block supplies an upper bound. The resulting rate
ratio intervals account for boundary-block uncertainty, not statistical error
or future performance. [Rates and limits](../usefulness/stream-analysis.md).

After streaming, each source selection runs BusyBox, round-robin workers,
pipe/syscalls and CPU accounting. Across all ordinary copies, compiled/native
whole-command ranges are 0.958–1.040x, 0.913–1.494x, 0.955–1.069x and
1.002–1.047x respectively. [All job times](stream-workloads.csv),
[native comparisons](stream-job-ratios.csv). These cover one selected memory
entry in partial native Linux, not an all-kernel compiler tax. Shared-host and
loaded-copy variation remain. No new per-call spans are collected; the
[corrected prior per-call result](exec-call-analysis.md) retains its scope.

Raw: `results/ev-eval-20261016-33/`, nine serial real KVM guests, four vCPUs,
2 GiB, TSC readbacks before/after. Same Linux 7.1.8 #6 image:
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
No separate cross-CPU synchronization proof. Clang/LLD 18.1.3 built the retained
kernel/body inputs. Original/revised full-source roots freshly admit at
508/720 JIT bytes and 220/279 processed instructions.
[Admissions](../safety/stream-admissions.csv).

This step builds only the C worker (GCC 13.3.0) and C++ evaluation controller
(Clang 18.1.3). The latter includes the exact frozen runtime loader/linker source
from EV29's archive; manager, authority objects, call counter and libraries
remain EV31 inputs. Libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged, with unknown
prebuilt compiler. Build argv, warnings and compiler-discovered dependencies
are archived. The inherited 2,048-subprogram cap versus upstream 256 and
million-instruction limit remain. No kernel/product-runtime/verifier/JIT,
authority, budget or source-policy change; no whole-image batch.
[Runner](../stream_run.py), [reader](../stream_report.py).

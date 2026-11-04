# NMI acquisition while compiled code owns a lock

**Question.** Can a compiled NMI body observe a lock held by the interrupted
compiled caller, leave its protected data intact, and acquire it after release?
Do additional nonblocking attempts change that result? Earlier latch-reader
controls ran native code; earlier compiled NMI controls did not share a lock.

**Setup.** Separate native and stock-JIT four-vCPU KVM guests use a private
64-bit lock word and payload. Each outer call acquires the word with atomic
compare/exchange, initializes the payload, and triggers an NMI while still
owning it. The NMI makes 1, 8 or 64 nonblocking acquisition attempts. The caller
checks its data, releases the word and triggers a second NMI, which can acquire,
change the payload and release. Sixteen volatile words remain live in each body.
The compiled task and NMI entries are two distinct programs sharing one data
map; the stock recursion guards remain in place. This is an acquisition fixture,
not a replacement for Linux's blocking spinlock implementation.

**Result.** In the final run, each guest completes 768 outer calls and 1,536
actual NMIs, with zero measured errors and recursion misses. All native and
compiled case fields match. Counts below are per guest, aggregated over four CPUs.

| Attempts allowed per NMI | NMIs while caller owns lock | Acquisition attempts while held | Acquisitions while held | Acquisitions after release |
|---|---:|---:|---:|---:|
| 1 | 256 | 256 | 0 | 256 |
| 8 | 256 | 2,048 | 0 | 256 |
| 64 | 256 | 16,384 | 0 | 256 |

Every acquisition after release succeeds on its first attempt. Protected
payloads and checked locals survive all interruptions. The task and NMI
programs admit at 268/310 BPF instructions and 1,298/1,487 JIT bytes; each keeps
the stock 1,000,000-instruction verifier work limit.

**What it teaches.** Atomic acquisition can execute in this bounded compiled
NMI body, but admission and atomicity do not let the interrupted owner advance.
More attempts do not release its lock. A nonblocking source operation may
report failure; silently turning a blocking source lock into that failure would
change Linux behavior. Native NMI entry and a test-only interrupt trigger still
carry this fixture; general compiled entry, same-program recursion, nested NMI,
reclamation, remote contention and arbitrary Linux lock implementations remain
outside the measurement.

[Analysis](analysis.md), [cases](cases.csv), [summary](summary.csv),
[admission and code sizes](programs.csv), [attempts](attempts.csv).
A new [verifier-log lesson](../../../../../archive/lessons/shared-object-verifier-buffer.md)
records the initial parser failure: both guests passed, but one object-level
buffer retained only the last program's trace. Separate buffers repaired logging;
the final repeat uses a byte-identical BPF object. Both runs are retained.

Raw: `results/proto-nmi-interrupted-lock-20261011-{01,02}/`, compressed.
Image read in place: Linux 7.1.8-00269-gb809cfaaf37b-dirty #63,
GCC 13.3.0/GNU ld 2.42; BPF/controller Clang 18.1.3, QEMU 8.2.2.
No kernel, verifier, JIT, budget or product-path change.

Reproduce from the repository root with a fresh raw directory:

```sh
python3 experiments/proto/archive/native-abi/nmi-interrupted-lock/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/nmi-interrupted-lock/extract.py --raw results/<fresh-run>
```

To regenerate the published CSVs, pass both retained raw directories as
successive `--raw` arguments.

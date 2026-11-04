# A repaired final result hid duplicate completed pipe effects

`results/px1-completion-retry-pipe-effect-20261010a/` executed the native module
in [probe.c](probe.c) and its C++ [client](client.cpp) under real KVM. All 16
completion-only redirects caused a retry and two complete, identical pipe
outputs. All 32 unchanged/whole-request controls produced one output. Yet every
selected request ended with successful status and the expected single-write
return value. The adjacent [measurements.csv](measurements.csv) contains 48
cases, client/module results, separately labeled derived totals and two console
reassembly records: 53 records, 15,852 bytes. [extract.py](extract.py) retains
the complete received byte strings and compares them with separately executed
unchanged controls. It does not infer side-effect uniqueness from final status.

## Small setup and the actual OS effect

A native request contains a completion, status and returned byte count. The
original starts with `status=-EINPROGRESS` (-115) and result -1. A producer
kernel thread captures that original pointer, announces readiness and blocks
on an unrelated completion. The controller either leaves the original selected
or copies its semantic fields into an independently initialized replacement
under the two completion locks, then publishes the selected pointer with a
release store. Neither queue nor lock bytes are copied; the producer remains
gated during copying.

Each case's C++ client creates a fresh nonblocking Linux pipe with both ends
open and passes its write descriptor to the diagnostic ioctl. The module takes
a native `fget` reference before starting workers and releases it with `fput`
after both joins. The shared pipe is outside both versioned request objects.
The effect itself is native `kernel_write` of one or seven bytes, all `A` (65)
or all `Z` (90), with a kernel-memory source and no file position. The total
possible output is at most fourteen bytes, far below pipe capacity; no pipe
writer waits for capacity, no reader closes early and no SIGPIPE is induced.

[Native write source](../../../../../kernel/fs/read_write.c) constructs a kernel
vector iterator and invokes the file's ordinary write method.
[Native pipe source](../../../../../kernel/fs/pipe.c) publishes the bytes into pipe
buffers. Every recorded producer and retry write returned the full requested
length. This is actual native pipe output, not a diagnostic counter standing
in for an effect. The request/retry controller is a small invented diagnostic
policy, not a Linux subsystem function or compiled component.

The three methods choose producer addressing as follows:

| Method | Consumer uses | Producer stores result/status | Producer signals |
| ---: | --- | --- | --- |
| 0 | Unchanged original | Captured original | Same original |
| 1 | Replacement | Captured original | Reloaded selected replacement |
| 2 | Replacement | Reloaded selected replacement | Same reloaded request |

A consumer loads the selected request and enters actual
`wait_for_completion_timeout` with 100 ms (100 jiffies). Before releasing the
producer, the controller inspects the selected queue under its native raw
spinlock and observes one entry, consumer state `TASK_UNINTERRUPTIBLE` (2),
and consumer off CPU. All 48 cases record this checkpoint. All signal targets
also contain one actual waiter when the producer begins its operation.

The producer writes the pipe first, then records the returned length and
status 0 on its chosen request. Only after that does it signal the chosen native
completion with `complete` or `complete_all`. The consumer records selected
status/result immediately after wake, along with the original object's status.
If the selected status is still -115, it explicitly calls the same request
execution routine again, synchronously, using the selected request. That second
call writes the same byte sequence into the same pipe and stores its result
and status on the selected request. It emits no second completion signal.
The retry rule is part of this diagnostic, not implicit native completion behavior.

The controller waits once for each worker's completion and joins both real
threads with `kthread_stop_put` before recording final queue/count state or
reusing requests. All request storage, module code and task references remain
resident. The ioctl returns only after the joins and module pipe-reference
release. The client closes its own pipe writer, reads the entire remaining
stream to actual EOF, and closes the reader. No live writer remains, so EOF
also bounds the observed history. It records exact received bytes in hexadecimal
and checks them against one or two complete copies of the configured payload.

Three methods × lengths 1/7 × bytes A/Z × ordinary/persistent completion ×
two repeats produce 48 cases. The misc-device ioctl serializes cases; one
producer and one consumer run per case on the four-vCPU guest.

## Final request success versus byte history

| Method | Cases | Notifications received | Retries | Final selected status/result correct | Received bytes | Duplicate bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 16 | 0 | 16 | 64 | 0 |
| Completion only | 16 | 16 | 16 | 16 | 128 | 64 |
| Whole request | 16 | 16 | 0 | 16 | 64 | 0 |

All 48 producers captured the original before publication. All 48 timed waits
returned positive remaining jiffies: 100 in methods 0/1, and 95 or 100 in method 2.
Method 1's first selected status was -115 and result -1 in all 16 cases, while
its original status was already 0. Its original producer write had returned
one or seven bytes before signaling. Every such consumer retried exactly once;
every retry returned the full length. Selected final status then became 0 and
final result became one or seven, indistinguishable on those fields from controls.

The received history was not equivalent. One-byte completion-only requests
produced `41 41` or `5a 5a`; seven-byte requests produced fourteen matching
bytes, comprising two exact copies. Unchanged and whole-request methods
produced one or seven bytes respectively. The client checked the complete
strings to EOF; the CSV retains their exact hex values and their matched
unchanged control's `baseline_received_hex`. `duplicated_bytes` subtracts that
control's actual received length, and every completion-only string equals
two concatenated copies of the matched unchanged string.

There were 192 producer bytes and 64 retry bytes, all 256 observed by the
receivers. For one output per request the matrix's history would contain
192 bytes. The final result fields report only one write's length; retry did
not compensate or undo the first output. These are fully completed writes,
with the producer effect ending before signal entry and the retry beginning
after the consumer's first wait returned in every case.

Method 2 selected one replacement pointer before writing and used it for both
result storage and signaling. Its initial captured original stayed -115/-1,
but the selected first status/result was already correct and no retry occurred.
Method 0 retained the original for the whole operation and behaved the same
at the pipe receiver. This is a controlled addressing alternative, not an
automatic rewrite of arbitrary saved old pointers.

In ordinary cases active completion counts were consumed to zero. In persistent
cases the selected completion remained `UINT_MAX`; the unselected count was
zero. Both queues were empty after every join, every native error counter was
zero and the client observed EOF for all 48 pipes. The client reported
`cases=48 retries=16 received_bytes=256 status=pass`; module removal reported
`cases=48 status=pass`; the guest reported `PX1_EXIT=0` before poweroff. Passing
includes the intentional duplicate-effect cases, not successful replacement
or exactly-once execution for that method.

## Timing evidence and limits

`transfer_ns` times semantic-field copy and pointer publication under both
locks; initialization, thread creation and handoffs are excluded. The unchanged
control times an empty branch. `effect_ns` covers the producer's native pipe
write plus its result/status stores. `retry_ns` covers the same routine in the
consumer, and is zero when uncalled. `wait_ns` covers the native completion wait.

| Method | Samples | Copy/publication minimum–maximum ns | Producer effect minimum–maximum ns | Wait minimum–maximum ns | Retry minimum–maximum ns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 30–200 (empty branch) | 49,090–117,150 | 117,160–210,310 | 0 (uncalled) |
| Completion only | 16 | 80–350 | 69,770–131,540 | 157,560–443,460 | 1,300–5,150 |
| Whole request | 16 | 120–540 | 85,010–132,140 | 175,520–244,950 | 0 (uncalled) |

One-byte retries measured 2,010–4,050 ns and seven-byte retries 1,300–5,150 ns.
All 32 actual locked copies/publications measured 80–540 ns. First pipe writes
and retries perform different allocation/buffer work, and the measurements
include native scheduling, instrumentation and clock effects. A watchdog notice
is retained below. No performance ranking, ordinary-call cost, general migration
pause bound or universal retry latency follows. The byte histories establish
the duplicate-effect result independently of those short timing readings.

## Console fragments and retained evidence

The first build and KVM run succeeded. Initial host extraction rejected case
41's incomplete physical line. Inspecting raw revealed two exact kernel-message
insertions in otherwise retained client records:

- Case 41's `final_statu` prefix was followed by the 3.151326 s watchdog message,
  then the suffix `s=0 final_result=7` and the remaining fields.
- Case 47's `empty_new=` prefix was followed by the 3.284024 s module-result
  message, then the suffix `1 errors=0` and remaining fields.

The final extractor removes only those two observed messages from a parsing
view at those known field boundaries, retaining every original prefix, suffix
and numeric character. It records each insertion with its actual case index
and full message text in `console-reassembly` CSV records. It supplies no
missing value or timing. The original compressed console is unchanged, and
module/client results are checked separately against raw before reassembly.
This is the already documented [serial-interleaving trap](../../../../../archive/lessons/interleaved-serial-records.md),
not printk truncation; these long rows are emitted by the userspace client.
There was no second KVM run.

The unchanged [small runner](../rcu-function-switch/run.py) built only this
native module and static C++17 client against the existing kernel/toolchain,
then booted the existing image in place with `-enable-kvm -cpu host -smp 4 -m 512`
and a tiny temporary initramfs. Temporary files were removed by the runner.
No canonical IR, BTF or image was copied and no whole-image batch ran.

The boot banner identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Later uname output was interleaved
with a stack-depth notice; the full boot banner remains intact. Recorded tools
were GCC/G++ 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The console switched to `kvm-clock` at 0.956148 s
and reported the remote CPU 3 watchdog read timeout at 3.151326 s. No later
clock-source switch, WARNING, Oops or kernel BUG was recorded. Native out-of-tree
module loading tainted the guest.

Raw remains untracked and compressed under
`results/px1-completion-retry-pipe-effect-20261010a/`: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz` and
`compiler-qemu.txt.gz`, totaling 18,548 bytes. Commands and summary were
compressed losslessly after the run. This analysis and its adjacent CSV are
published before raw deletion; raw is retained.

## What this adds and excludes

The [preceding result-owner control](../completion-result-owner/README.md)
stopped at stale selected fields after successful wake. This run performs the
configured retry and observes repeated native pipe output despite repaired
final fields. The older [entry-replay lesson](../../../../../archive/lessons/px1-entry-restart-partial-effects.md)
covered a partially completed sleeping write. Here the original operation's
whole output had already completed, and stale replacement status prompted a
separate full execution. This is not a Linux pipe/completion defect.

The fixture tests one chosen retry rule and one non-idempotent pipe effect.
No partial I/O, signal restart, cancellation, deduplication, rollback, concurrent
publication, waiter transfer, BTF layout migration, expired pointer, code
retirement or weak-architecture proof is tested. Request layouts are identical
and resident. Whole-request reload works here because no subsequent publication
changes the chosen object. There is no eBPF compilation or verifier admission
claim. The [lesson](../../../../../archive/lessons/px1-completion-retry-pipe-effect.md)
records the completed-effect boundary without adding product policy.

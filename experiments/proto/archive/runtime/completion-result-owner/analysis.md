# Redirecting completion did not redirect the associated result writes

`results/px1-completion-result-owner-20261010a/` executed the native module in
[probe.c](probe.c) under KVM. All 48 completion waits succeeded. In all 16 cases
where only completion was redirected, the consumer still read the initial
replacement result and status, although the original object contained the
producer's finished result. Unchanged objects and whole-request reloads supplied
all 32 correct result sets. The adjacent [measurements.csv](measurements.csv)
contains 48 case records, the module result and separately labeled derived
totals: 50 records, 15,582 bytes. [extract.py](extract.py) checks all 50-field
raw rows and derives signal-to-read intervals. All rows were intact; no raw
data was repaired or synthesized.

## Small request and native ordering

The diagnostic request contains a native completion, a 64-bit value, an unsigned
sequence and a signed status. The original starts with value 11 or 4294967301,
sequence 23 and status `-EINPROGRESS` (-115). The producer is configured to
write value plus 7, sequence 24 and either success (0) or `-EIO` (-5). These
fields describe a small diagnostic request, not an extracted Linux device
operation or compiled component implementation.

The producer kernel thread loads the selected original object, saves that
pointer on its live stack, announces readiness and parks on a separate native
completion. While it is gated, the controller either retains the original or
copies `done`, value, sequence and status into an initialized replacement under
the two completion queue locks. It publishes the selected replacement with a
release store. Each replacement lock and list stays initialized independently;
neither queue nodes nor lock bytes are copied. Studied queues are empty and
no producer executes during this copy.

Three methods differ in which object owns the later result stores and signal:

| Method | Consumer reads | Producer writes | Producer signals |
| ---: | --- | --- | --- |
| 0 | Original | Captured original | Same original |
| 1 | Replacement | Captured original | Reloaded selected replacement |
| 2 | Replacement | Reloaded selected replacement | Same reloaded request |

A consumer thread loads its selected request, announces enrollment and enters
actual `wait_for_completion_timeout` on that request's completion. The timeout
is 100 ms, observed as 100 jiffies. The controller examines the selected queue
under its native raw spinlock until it has one entry, the consumer is
`TASK_UNINTERRUPTIBLE` (2), and it is off CPU. Every case records this actual
parked checkpoint before the producer gate opens.

After release, the producer chooses writer and signal object according to the
method. It records their identities and the signal queue's actual entry count.
It writes value, sequence and status using `WRITE_ONCE`, then calls native
`complete` or `complete_all`. Timestamps record that the three writes finish
before signal entry. Method 1 deliberately changes only the notification target;
method 2 captures one selected request pointer before writing and uses that
same pointer for signaling. No later publication intervenes.

Immediately after its native wait returns, the consumer reads all three fields
from its selected request and also reads all three original-object fields with
`READ_ONCE`. It records those values before calling two native
`try_wait_for_completion` operations on the selected completion. This preserves
the distinction between consumed ordinary completion and persistent completion.
The controller waits once for each worker's completion, then joins both threads
with `kthread_stop_put` before inspecting final queues/counts or reinitializing
the objects for the next case. Both request objects, task references and module
code remain resident throughout.

The matrix is three methods × two initial results × two producer outcomes ×
two signal forms × two repeats: 48 cases. The observation is one producer and
one consumer per case, with two actual threads on the four-vCPU guest.

## Notification delivery versus request outcome

| Method | Cases | Positive timed-wait returns | All three selected fields correct | Selected fields stale |
| --- | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 16 | 16 | 0 |
| Redirect completion only | 16 | 16 | 0 | 16 |
| Reload whole request | 16 | 16 | 16 | 0 |

All 48 producers captured the original before publication. Every signal target
had one actual waiter before the signal. All 48 wait returns were positive,
with 99 or 100 jiffies remaining in methods 0/1 and 100 in method 2. Every
consumer returned to `TASK_RUNNING` (0). There were no timeout returns.

Method 1 wrote the original and signaled the replacement in all 16 cases:
`same_owner=0`. The selected value remained 11 or 4294967301, sequence remained
23 and status remained -115. In the same post-wait observation, the original
held value 18 or 4294967308, sequence 24 and status 0 or -5. Thus the producer
stores were observed after notification; the consumer's selected object simply
was not the one receiving those stores. The eight successful producers and
eight error producers both left the selected status misleadingly in progress.
All three selected fields disagreed with their configured produced values in
every completion-only case.

Method 0 kept writes, signal and reads on the original. Every selected result,
sequence and status matched the producer outcome. Method 2 explicitly reloaded
the entire selected request before writing and used that same pointer when
signaling. Every replacement result matched too; the unused original retained
its initial result, sequence 23 and status -115. It did not attempt to rewrite
the pointer saved on the original producer stack automatically.

Native ordinary signals were consumed, leaving both completion counts zero
and both follow-up tries unsuccessful in all 24 ordinary cases. Native
`complete_all` left the active completion at `UINT_MAX` and both follow-up tries
succeeded in all 24 persistent cases (48 successes). Persistence was preserved
even in the eight completion-only cases that carried stale selected data.
A correct completion count therefore supplied no independent payload-correctness
verdict.

Both queues were empty after all 48 joins, and every error counter was zero.
The module reported `cases=48 status=pass`, removal succeeded and the guest
reported `PX1_EXIT=0` before poweroff. Passing includes the deliberate method-1
payload mismatch; it is not a correct-migration claim for that method.

## Measured intervals and limits

`transfer_ns` covers semantic-field copying and selected-pointer publication
under both completion locks; initialization, thread creation and handoffs are
outside it. The unchanged control times only an empty branch. `write_ns` covers
the three producer stores. `signal_ns` covers the native signal call, including
wake work. `wait_ns` covers the consumer wait. The CSV's derived
`signal_to_read_ns` runs from signal entry through the consumer's reads of both
objects; on another CPU those reads can overlap the producer's signal call.

| Method | Samples | Copy/publication minimum–maximum ns | Native signal minimum–maximum ns | Wait minimum–maximum ns | Signal-entry to reads minimum–maximum ns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 16 | 30–230 (empty branch) | 2,320–25,290 | 70,400–227,850 | 14,950–80,190 |
| Completion only | 16 | 80–500 | 13,970–27,030 | 57,630–526,080 | 29,650–188,690 |
| Whole request | 16 | 80–480 | 12,950–22,500 | 55,130–221,200 | 16,440–97,950 |

The 32 actual locked copy/publications measured 80–500 ns. Store intervals were
30–240 ns, 30–160 ns and 30–40 ns respectively. These short observations include
clock resolution, instrumentation and scheduling effects, with result reads
adding diagnostic work. They establish neither a performance ranking nor
ordinary-call cost, a general migration pause bound or complete switch latency.
Actual field observations and pointer choices supply the behavioral result
independently of their timing ranges.

## Raw evidence and scope

The first build and KVM run succeeded. The unchanged
[small runner](../rcu-function-switch/run.py) built only this native module
against the existing kernel build and booted its image in place with
`-enable-kvm -cpu host -smp 4 -m 512` and a tiny temporary initramfs. Temporary
module/initramfs files were removed by the runner. No canonical IR, BTF or image
was copied and no whole-image batch ran.

The guest identified Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools were GCC 13.3.0
(Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The console switched to `kvm-clock` at
0.956182 s. No later clock-source switch, watchdog read timeout, WARNING,
Oops or kernel BUG was recorded. Native out-of-tree module loading tainted
the guest.

Raw remains untracked and compressed under
`results/px1-completion-result-owner-20261010a/`: `build.log.gz`,
`console.log.gz`, `commands.json.gz`, `summary.txt.gz` and
`compiler-qemu.txt.gz`, totaling 19,141 bytes. Commands and summary were
compressed losslessly after the run. This analysis and its adjacent CSV are
published before raw deletion; raw is retained.

The [previous saved-producer control](../completion-old-producer/README.md)
missed notification delivery after exact copying. This control redirects the
notification successfully, then exposes the separate result-owner dependency.
This is not a native Linux completion defect or a compiler memory-ordering
failure: native completion operates on the object passed to it, without moving
unrelated request fields. The measured fields were visible in their original
owner, while the consumer read the replacement.

No concurrent publication, waiter migration, code retirement, freed reference,
rollback, result-pointer conversion, BTF layout migration or weak-architecture
proof is tested. The request uses the same native physical layout in both
versions. Explicit whole-request reload works here because no publication
changes its chosen object afterward; it is not a protocol for arbitrary
admitted old frames. The fixture performs no externally visible side effect
or consumer retry, and establishes no compiled eBPF or verifier admission.
The [lesson](../../../../../archive/lessons/px1-completion-result-owner.md) records the
ownership boundary without adding product policy.

# Returned drain bytes versus removed packet state

The first build and four-vCPU KVM run on 2026-10-10 completed 192 cases.
Raw is retained under `results/px1-rollback-packet-pipe-drain-20261010a/`.
The adjacent [measurements.csv](measurements.csv), 58,434 bytes, contains 192
case records, client/module verdicts, derived totals and three serial-reassembly
records. The native C module and C++ client use the unchanged
[small runner](../rcu-function-switch/run.py) and existing image in place.
No product, kernel or verifier was changed.

## Setup and field meanings

This extends the [ordinary shared-pipe drain](../rollback-shared-pipe-drain/README.md)
with a paired ordinary/packet comparison. Every case creates a fresh nonblocking
pipe; packet cases add `O_DIRECT` to `pipe2`. The module writes one or seven
uppercase bytes via `kernel_write`; a separate process writes one or five
lowercase bytes via `write`. Native socket handoffs and a process join enforce
both write orders. Both writes finish before the rollback, and no receiver
has read any data. Maximum queued output is 12 bytes. All writes returned
their full requested lengths without capacity blocking or EPIPE.

Three methods restore the same saved request tuple
`{generation=1, counter=100, status=-EINPROGRESS, result=-1}` after injecting
EIO: full drain, one read capped at the module's byte count, and a control
that fails before the module write and performs no drain. The staged fields
are diagnostic state, not actual code publication or layout migration. Method
2 changes the staged generation/counter but leaves the result in progress.
All ABORT ioctls return actual EIO; FINISH releases held reader/writer files.
After the other process exits and the parent closes its writer, the receiver
reads the whole remainder through EOF. There is no retry.

The module snapshots buffer occupancy, flags and summed lengths under the
native pipe mutex immediately before and after rollback. In this prototype,
the inherited field name `discarded_bytes` counts bytes **copied back by drain
reads** and the packed `discarded_lo/hi` fields contain those copied bytes.
It does not claim to count a packet's uncopied remainder. `removed_bytes`
is the independently observed difference in queued bytes before and after
the drain. CSV `unreported_bytes` is removed minus copied bytes. Both totals
are needed to account for this native packet-read effect.

Three methods × ordinary/packet × two orders × lengths 1/7 and 1/5 × two
patterns × two repeats give 192 cases, 16 per method/mode/order. Disjoint
uppercase/lowercase patterns distinguish the producers without adding tags
to the pipe. Matched pre-write controls execute the expected remaining other
payload for every mode, order, length pair, pattern and repeat.

## Results

All 192 local tuples were restored exactly and every child exit was zero.
All 64 actual two-write packet cases occupied two buffers with packet flag 8;
the 64 ordinary two-write cases occupied one mergeable buffer with flag 16.
All 64 pre-write controls occupied one buffer with the corresponding mode's
flag. Packet framing worked in this bounded setup, while selection by producer
did not.

| Pipe mode | Rollback method | Order | Cases | Bytes copied by drain | Bytes removed | Bytes received | Wrong histories |
|---|---|---|---:|---:|---:|---:|---:|
| Ordinary | Full drain | Module first | 16 | 112 | 112 | 0 | 16 |
| Ordinary | Full drain | Other first | 16 | 112 | 112 | 0 | 16 |
| Ordinary | Count limited | Module first | 16 | 64 | 64 | 48 | 0 |
| Ordinary | Count limited | Other first | 16 | 64 | 64 | 48 | 16 |
| Ordinary | Pre-write control | Both orders | 32 | 0 | 0 | 96 | 0 |
| Packet | Full drain | Module first | 16 | 112 | 112 | 0 | 16 |
| Packet | Full drain | Other first | 16 | 112 | 112 | 0 | 16 |
| Packet | Count limited | Module first | 16 | 64 | 64 | 48 | 0 |
| Packet | Count limited | Other first | 16 | 32 | 48 | 64 | 16 |
| Packet | Pre-write control | Both orders | 32 | 0 | 0 | 96 | 0 |

The ordinary cases reproduce the preceding loss: reversing the write order
leaves the expected length with bytes from the wrong producer. Full drains
lose unrelated output in both modes. Count-limited packet drains correctly
remove the first module packet in all 16 module-first cases, but remove the
other packet in all 16 reversed cases, leaving the entire abandoned module
packet. Those failures split into three observed cases:

- Four equal one-byte pairs return the requested byte count and leave an
  equal-length packet from the wrong producer.
- Four one-byte requests on five-byte other packets return one byte, while
  the native queue loses five. Case 116 copies `k` from `klmno`, removes all
  five other bytes, and leaves `A`, rather than the control's `klmno`. The
  four uncopied bytes per case total 16.
- Eight seven-byte requests on one/five-byte other packets return only that
  first packet's length. Case 120 returns `k` for a seven-byte request and
  leaves the module's `ABCDEFG` packet, rather than control `k`. These short
  positive returns are native packet behavior, not setup failures.

In total, 96 receiver histories differ from their controls. Other writers
produced 576 bytes; module writes produced 512. Drains copied 672 bytes but
removed 688; receivers read 400. The 16-byte difference occurs only in the
four truncated-packet cases. Across both modes 272 unrelated bytes were lost
and 96 abandoned module bytes leaked. Twenty wrong results still matched
their control length: 16 ordinary cases and four equal-size packet cases.
The CSV keeps exact copied and received strings, observed queue state,
source-configured payloads and actually received matched control strings.

The [native read implementation](../../../../../kernel/fs/pipe.c) limits the copy
to the user's read size, then sets a packet buffer's remaining length to zero
and releases it. It stops after that packet even if the requested size would
also accommodate another. These two source behaviors explain both the
uncounted tail deletion and the short packet-boundary returns. Neither
behavior supplies a producer-selective inverse.

## Measured native rollback intervals

| Method | Ordinary range | Packet range |
|---|---:|---:|
| Full drain plus restoration | 0.63–3.83 us | 0.99–2.94 us |
| Count-limited drain plus restoration | 0.33–1.91 us | 0.50–2.39 us |
| Pre-write failure plus restoration | 30–180 ns | 30–40 ns |

Full ordinary drains perform one positive read and a terminal EAGAIN; full
packet drains perform two positive reads and a terminal EAGAIN. Every
count-limited method performs one read. Intervals include EIO injection,
drain operations, byte recording, four-field restoration and comparison.
They exclude native pipe snapshots, ioctl entry/exit, process handoffs and
receiver reads. Clocks, cache state and scheduling remain in the samples;
no replacement cost, speed ordering or latency bound follows.

## Serial preservation and raw evidence

The guest logged three messages inside userspace data rows. The input-device
message at 1.305071 s split row 1 between `restored_stat` and `us=-115`.
The CPU 3 watchdog read timeout at 2.435346 s split row 54's numeric field
between `write_end_ns=202` and `2676680`. The module result at 5.268324 s
split row 189 between `candidate_gener` and `ation=2`. Initial extraction
rejected row 1; inspection found all three intact suffixes. The extractor
removes only those exact insertions from its parsing view and retains their
original fragments and indices in the CSV. It supplies no numeric values.
The raw console is unchanged, following the existing
[serial lesson](../../../../../archive/lessons/interleaved-serial-records.md).

The boot banner identifies Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP
PREEMPT_DYNAMIC, built 2026-10-03 23:25:12 UTC. Recorded tools are GCC/G++
13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), GNU ld 2.42 and QEMU 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18). The guest switched to `kvm-clock` at
0.631903 s and was tainted by the native module. The watchdog timeout is
retained; no later clock switch, WARNING, Oops or kernel BUG was logged.
No clock/scheduling bound follows.

Raw consists of `build.log.gz`, `console.log.gz`, `commands.json.gz`,
`summary.txt.gz` and `compiler-qemu.txt.gz`, totaling 33,506 bytes. Commands
and summary compression is verified losslessly. This analysis and adjacent
CSV are published before any raw retirement; compressed evidence is retained.

The clean control fails at a different point, before external output; it
is not a generic method for postponing Linux writes. The fixture implements
no product ledger or Linux transaction. It tests small single-packet writes,
deterministic orders, a quiescent reader and unchanged mode during each case.
Larger writes, mode changes, racing readers/writers, partial successful writes,
signals, actual replacement/reclamation, BTF migration, eBPF compilation and
stock verifier admission remain untested. No whole-image batch ran. The
[lesson](../../../../../archive/lessons/px1-packet-pipe-read-removes-more-than-return.md)
records packet effect accounting under design P4/P5.

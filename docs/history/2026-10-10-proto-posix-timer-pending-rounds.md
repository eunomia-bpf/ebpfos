# Posix timer pending — retained report

Commands retain their original repository working-directory context.

## Original report

# KVM analysis: pending POSIX timer notifications

Run: [results/px1-posix-timer-pending-20261010a/](../../results/px1-posix-timer-pending-20261010a).
Key data: adjacent [measurements.csv](../../experiments/proto/archive/runtime/posix-timer-pending/measurements.csv), 36 case rows plus
header, 3,224 bytes. Counts and timings below come from that extract; nanosecond
columns are integer durations measured with `CLOCK_MONOTONIC`.

The existing image ran native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
PREEMPT_DYNAMIC, four vCPUs/512 MB, selected `kvm-clock`. Host compilation used
GCC `13.3.0-6ubuntu2~24.04.1`, C++17/O2/static/pthread with warnings as errors;
QEMU `8.2.2` (`1:8.2.2+ds-0ubuntu1.18`) used KVM and the image in place.
Raw console/build/version logs are compressed; commands and derived JSON are
retained. No canonical input or kernel image was copied.

The single-threaded probe blocks signals 38 and 39. Each case arms candidate
and reference `CLOCK_MONOTONIC` POSIX timers for one-shot expiry after 1 ms,
with distinct integer payloads and `SIGEV_SIGNAL`. `sigpending` confirms both
expirations queued; both signalfds then report poll readiness. Change only
the candidate, measure its pending bit/readiness immediately after the action,
and consume notifications through zero-time `sigtimedwait` or nonblocking
signalfd. The reference uses the same read API and retains its timer until
consumption. No other consumer, handler or thread is running.

| Policy | Action / read | Pending and ready after action | Old delivered | New delivered | Action median, us |
|---|---|---|---|---|---|
| 0 | Retain / signal wait | 6/6 | 6/6 | 0 | — |
| 1 | Delete / signal wait | 6/6 | 0/6 | 0 | 0.710 |
| 2 | Disarm / signal wait | 6/6 | 0/6 | 0 | 0.705 |
| 3 | Delete / signalfd | 6/6 | 0/6 | 0 | 0.710 |
| 4 | Delete, then `sigqueue` on same signal / signal wait | 6/6 | 0/6 | 6/6, `SI_QUEUE` | 0.775 |
| 5 | Delete, then create/arm replacement / signal wait | 6/6 | 0/6 | 6/6, `SI_TIMER` | 1.075 |

Policies 1–3 returned `EAGAIN` with no record, despite readiness before the
read. All 36 references delivered exactly their original tag with `SI_TIMER`.
Policies 4–5 returned only the fresh tag, with the expected distinct origin.
The replacement case waits up to 200 ms for actual receipt; it does not infer
replacement expiry from the stale pending bit. Its read includes the newly
armed timer's 1 ms delay. All final pending bits/readiness cleared; no extra
records remained. Every completed case deleted two timers, or three for
replacement, for 78 total; all descriptors closed. This measures logical
removal/draining, not physical reclamation or old-code reference counts.

Delete actions plus clocks took 0.630–5.200 us; disarming 0.610–0.840 us.
Reads that discarded the stale event took 1.040–1.180 us via signal wait and
1.360–6.210 us via signalfd. Unrelated `sigqueue` setup took 1.780–284.350 us;
replacement creation/arming 1.510–6.420 us. Replacement reads took
1.041–1.091 ms. Reference reads took 0.410–0.910 us. All outliers retained;
timings include clock calls and establish no retirement or latency bounds.

The inspected [POSIX timer code](../../kernel/kernel/time/posix-timers.c)
increments a signal sequence at deletion or setting/disarming. Delivery
checks that sequence and drops an obsolete signal. The inspected
[signal code](../../kernel/kernel/signal.c) removes the queued record,
calls that delivery check, drops the queued reference and retries;
[signalfd poll](../../kernel/fs/signalfd.c) tests pending bits before this
dequeue. This explains readiness without a deliverable record. Queue-held
references are a source explanation, not measured allocation lifetimes;
the image is not claimed identical to every file in the current checkout.

Three exact printk insertions split record 4 (mouse input notice) and record
33 (ACPI S5 and reboot notices). [extract.py](../../experiments/proto/archive/runtime/posix-timer-pending/extract.py) removes only those
exact strings in its parsing view, then checks all 36 complete records and
the success terminal record. Raw console and runner summary remain unchanged;
`analysis.json` records the full removed strings. No records were dropped.
This is the existing [serial-attribution trap](../lessons/interleaved-serial-records.md).

Publishing check: Python's default CSV writer emitted CRLF, which
`git diff --cached --check` rejected as trailing whitespace on all 37 lines.
The writer now specifies LF; regenerating changed no field values. The failed
check is retained as `csv-crlf-check.log.gz` in the cited run.
[Export lesson](../lessons/csv-writer-git-whitespace.md).

Limits: one-shot process-directed signals, blocked synchronous consumers,
integer payloads. No periodic overrun study, asynchronous handler, callback,
freed payload pointer, BTF migration, eBPF execution or retirement proof.

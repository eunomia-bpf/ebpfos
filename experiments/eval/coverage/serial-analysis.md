# Ordinary serial-driver callers

Four previously installed driver functions are selected from the frozen RT281
handoff. All four install in two independently loaded copies of their unchanged
Linux bodies. A C program uses normal open, termios, poll, write and read on
`/dev/ttyS1`; a host byte echo is the peer. Three originals execute through the
kernel's own serial/TTY callers in both copies. `uart_flush_chars` stays at zero.
The [previous BusyBox cohort](current-cohort-analysis.md) reached none of these
driver entries; this is a separate four-entry experiment, with the other 277
cohort entries left native. No whole-driver coverage percentage is established.

| Entry | Native calls | First copy | Second copy |
|---|---:|---:|---:|
| io_serial_in | 309,763 | 154,143 | 153,956 |
| io_serial_out | 141,664 | 70,832 | 70,832 |
| tty_port_default_wakeup | 8,712 | 4,356 | 4,356 |
| uart_flush_chars | 0 | 0 | 0 |

These are fixed-window counts, all from the serial jobs. Read-register counts
vary with interrupts, timing and polling; byte agreement does not require equal
read counts. Both output and wakeup counts match across native and the sum of
the two copies. [Entry counts](serial-entries.csv),
[every job including zeros](serial-job-calls.csv), [all phases](serial-phases.csv).
Twelve removable counter attachments succeed with zero recursion misses.

The fixed serial windows check 8,192 packets/1,114,112
bytes, in 16-byte and 256-byte cases. Concurrent transfers and post-rollback
transfers are separate. The oracle checks every byte and order; it is not a
per-entry argument/result or complete driver-state differential. Source-function
census, other driver paths and physical-device behavior remain unmeasured.

Raw: `results/ev-eval-20261016-24/`, eight real KVM guests.
[Image, tools and costs](../overhead/serial-analysis.md).

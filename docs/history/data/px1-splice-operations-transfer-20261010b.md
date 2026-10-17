# Whole pipe-buffer moves transfer stored methods without reference callbacks

Recorded from `results/px1-splice-operations-transfer-20261010b/`. GCC/G++ 13.3.0 and GNU ld 2.42 build a native module/client. QEMU 8.2.2 runs four-vCPU/512-MiB KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC. Resident diagnostic method tables count entries and delegate to unchanged Linux methods. No BPF program, verifier/JIT, image change or actual code unload is tested.

Fresh pipes receive anonymous writes or memfd-backed file-page splice. Real pipe-to-pipe splice moves the whole buffer, one byte or half. The client either edits the remaining source binding alone or every live binding, mutates/closes the file, drains/closes the source, completes native RCU, holds briefly, then drains the destination. Mutex-protected edits are sequential with no concurrent pipe user. No observer retains the source file/page between calls.

The [cases, snapshots, timings and verdicts](px1-splice-operations-transfer-20261010b.cases.csv) show whole moves retaining page, offset, flags and old methods at the destination without get/release callbacks during transfer. Splits add a page reference, leave a source suffix and clear the destination merge flag. Source-only handling leaves future old destination confirm/release entries after grace; editing the destination selects new methods. Both complete source/destination byte histories and EOFs match their controls. No steal method executes.

The extract retains the exact console insertion used by the producer's parsing view; raw stays unchanged. The [serial lesson](../../lessons/interleaved-serial-records.md) applies. The [failed first build](px1-splice-operations-transfer-20261010a.md) remains separate.

Current assessment: reference acquisition/release callbacks alone miss a whole transfer of a future call target. The [producer analysis](../../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md) and [transfer lesson](../../lessons/px1-splice-operations-transfer.md) retain this native ownership obligation. Resident code and quiescent edits establish no concurrent creation/publication/reclamation protocol or compiled replacement. Timings include clocks, instrumentation, syscalls, scheduling and untraced watchdog/outliers; no isolated store cost, retirement bound or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

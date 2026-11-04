# Tee duplicates retain independently stored operation bindings

Recorded from `results/px1-tee-operations-rebind-20261010a/`. GCC/G++ 13.3.0 build a native module and C++ client. QEMU 8.2.2 runs four-vCPU KVM on Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC, built with GNU ld 2.42. Two resident instrumented method tables delegate to unchanged Linux pipe methods. There is no BPF compilation/admission, code unloading or actual component switch.

Fresh pipes receive anonymous written bytes or memfd-backed spliced bytes. After installing old instrumented methods, tee duplicates the buffer. Controls rebind only the source afterward, rebind both afterward, or rebind the source before duplication. Edits and snapshots hold both pipe mutexes with no concurrent pipe user. The client mutates and closes the file, completes `synchronize_rcu()`, holds briefly, then drains both pipes in either order.

The [cases and snapshots](px1-tee-operations-rebind-20261010a.cases.csv) retain stored versions, page references, actual get/confirm/release calls, histories and timing windows. Source-only rebinding leaves the duplicate's old methods queued; its old release occurs after the grace period. Rebinding both existing buffers or rebinding before tee removes future old-method calls in this fixture. Both live buffers retain the page after file close; file-backed reads expose the mutation, and both drains preserve their designed histories. No steal method executes. The [terminal verdicts](px1-tee-operations-rebind-20261010a.verdicts.csv) preserve completed designed comparisons.

The [serial fragments](px1-tee-operations-rebind-20261010a.serial-fragments.csv) identify exact input-device/watchdog insertions inside field names. Only the parsing view rejoins these records; raw remains unchanged. The [serial lesson](../../lessons/interleaved-serial-records.md) and expanded [queued page/method lesson](../../lessons/pipe-page-reference-count-includes-non-pipe-holders.md) apply.

Current assessment: a completed grace period does not rewrite an operation pointer independently captured by a duplicated object. Enumerating and rebinding those holders is distinct from retaining their shared page. Resident tables and quiescent edits establish no concurrent migration, code reclamation, rollback or general Linux replacement protocol. Timing windows include instrumentation, syscalls, scheduling and clocksource disturbances; no isolated binding-store cost, retirement bound, native/BPF overhead or WK gain follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.

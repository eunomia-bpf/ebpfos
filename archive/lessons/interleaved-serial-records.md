# Interrupted serial output changed verdict accounting

An otherwise complete guest run can emit a structured record split by asynchronous kernel console text. Dropping the damaged record loses cases; filtering all notices can erase real failures. A repaired parsing view must remain distinguishable from the untouched raw output. Shutdown can also truncate records before the host receives them; transport failure must remain separate from the guest operation’s actual outcome.

## What happened

The [October26 disjoint census audit/CSV](../experiments/wk/wk-ready-shared-fields-20261026-wave06/analysis.md)
retains three libbpf-only records inside an intact exported archive. The existing
collector retries only those missing cases individually, with unchanged CPU,
RAM, compiler and verifier settings. The first host audit assumes every retained
fragment is a complete triplet and stops at record 9955. Its corrected readback
accounts for all three incomplete attempts separately and checks all 1,024
complete verdicts, including the successful retries. The initial guest console
prints three Killed notices; an OOM cause is not established. The raw attempts,
initial traceback and corrected audit remain retained, and no guest is rerun for
the audit. [Incomplete attempts and retries](../experiments/wk/wk-ready-shared-fields-20261026-wave06/incomplete-records.csv).

The [October 20 pointer-result fixture/CSV](../experiments/p-asm-files/pointer-results-20261020/analysis.md) and [typedef-record fixture/CSV](../experiments/p-asm-files/record-source-contracts-20261020/analysis.md) retain buffered stdout split by the runner’s stderr summary. Flush stdout before emitting that summary in both native and compiled runners; fresh guests then supply all 257 pointer-result pairs and 512 typedef-record inputs per BPF arm. Damaged attempts remain separate under their cited raw directories. The pointer-result run also retains an exact power-off notice inserted into base64: its decoding view removes only that observed notice and validates the complete gzip stream. A larger clock-verifier export loses its tail before the end marker; the fresh export delays power-off after sync, and the incomplete stream supplies no verdict.

The [October18 complete-global differential/CSVs](../archive/experiments/u-imports/record-pointer-choices-20261018/analysis.md) completes its native operation but exports tar's leading-slash warning inside the payload marker. Strict decoding initially refuses. Recovery accepts the exact observed warning prefix, then checks strict base64, full gzip CRC, the expected member and all2,048 comparison rows; raw output and initial failure stay retained. The compiled guest uses relative tar paths and exports intact data. This is a specific transport recovery, not general console filtering or a repeated native run.

U's [October18 alias-writer differential](../archive/experiments/u-imports/writer-aliases-20261018/analysis.md)
has a zero-error native summary but a shutdown notice splits case 2031 of its
serial comparison export. The host refuses the comparison. A fresh native
guest adds a flush interval before shutdown and supplies all 2,048 intact
records, matching the already completed compiled guest. Both raw streams stay
retained; the damaged stream is not filtered into execution evidence.

The [October 11 WK two-root KVM checkpoint/CSV](../history/wk-runs/wk-20261011T210138Z-ready-kvm.md)
finds a host extraction variant: `uname` follows terminal reset/control bytes,
so a line-start `Linux` query raises `StopIteration` after both real global
verdicts have been checked. The initial recipe and actual failed reproduction
remain compressed under `results/wk-20261011T210138Z/ready-kvm-checkpoint/`.
The corrected view locates the observed `Linux (none)` substring; raw serial,
both verdicts and counts stay unchanged. No guest is repeated and no general
console filter is added. Serial display bytes are not structured line framing.

The October 11 [WK saved-load coverage readback/CSV](../history/wk-runs/wk-20261011T145603Z-transport-readback.md)
audits 12,800 complete triplets in 100 fixed archives. Guest 50 has QEMU
return zero but no readiness or result marker; its serial ends after boot-ROM
text and the controller's termination signal. Its 128 original candidates
remain unmeasured and are eligible only for the collector's missing-record
retry with unchanged limits. No panic or underlying boot cause is inferred.
The single PID's log spans earlier runs: 363 historical callbacks become 100
current callbacks after the exact current cache marker. The saved archive
inventory independently confirms coverage. Preserve the phase boundary and
complete triplets when counting progress; a launcher return or historical
callback supplies no named-body admission. Raw is
`results/wk-20261011T145603Z/transport-readback/` and `kvm/50.serial.gz`.

The October 11 [WK transport checkpoint/CSV](../history/wk-runs/wk-20261011T052645Z-transport-checkpoint.md)
finds 11,862 complete triplets in 92 fixed archives while the sole full batch
continues. Its guest 47 reaches result export but returns -9 with no end or
completion marker; the retained 434,533-byte gzip serial raises binascii
`Incorrect padding`. No receipt is reconstructed from that prefix, and only
missing loads are retried. The first host assertion expected the wrong
exception type; its failure/recipe stay compressed before the corrected
census. Reaching the export marker after joining loader children does not
provide an intact archive, named-body verdict or evidence of OOM. Raw:
`results/wk-20261011T052645Z/transport-checkpoint/` and `kvm/47.serial.gz`.

The 2026-08-17 [signed recovery review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/signed-file-recovery-20260817/result-review.md) preserves a guest that completed assertions while stack-depth printk split the retirement marker. [9337b5fa](https://github.com/eunomia-bpf/ebpfos/commit/9337b5fa) moved that marker after cleanup; the next signed/control runs retained intact evidence. On 09-20 [f828df20](https://github.com/eunomia-bpf/ebpfos/commit/f828df20) also records reboot splitting compiler_exit=0 during console drain. These were evidence-transport failures, not provider rejection or proof that a successful guest had failed semantically.

On 2026-08-21 [6fc2bd82](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77) replaced the split-repair test's ordinary formatted print with one complete write to /dev/kmsg. It formats into a 512-byte local record, refuses overflow, requires the write to consume the whole record and reports open/write/close errors. This is the specific earlier attempt to keep one diagnostic record intact; it does not make every surrounding marker atomic or change the provider operation. The [whole August 18 result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) and [plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-plan.md) identify the marker's reader/writer frontiers, pending append and exactly-once scope. Their clean historical KVM run used modified Linux 7.1.8-g99e60ab33538 under a signed test graph, with raw on the then-host at /home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a. That earlier provider result is not a rerun of the August 21 output repair or current stock-kernel closure credit; the repair commit retains no named new KVM invocation.

The September22 recurrence is [1d46971e](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05): its full report states that an asynchronous PS/2 probe printed inside a guest token and made an otherwise valid run fail its token check. The complete patch reduces kernel console verbosity with `busybox dmesg -n 1` before fixture oracles and compiler base64 output; it makes the same change in the donor init constructed by the stage runner. The record reports four-vCPU KVM stage/compiler/fixture positives and channel/failure negatives, without naming a raw directory for these particular controls. This audit read the complete patch and attributes that execution to its original report; it recovered no serial bytes and ran no guest. [Patch and dated report](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05).

Inference from the patch: lowering console verbosity reduces one interfering source but does not create atomic UART records, separate channels or a general reconstruction rule. Alert-level output can still reach the console, and suppressing ordinary messages reduces what the serial alone reveals about kernel behavior. A passing token after this change does not by itself establish that all earlier warnings or failure diagnostics were retained. The later exact parsing-view repairs below solve the same shared-stream problem while preserving their original compressed output. [Historical suppression choice](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05).

On 2026-10-10 [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce) recorded printk interruptions in two futex address-reuse records. The analysis records the exact four removed notices and reconstructs only its parsing view; all 36 cases remain checked. The guest also reported unstable TSC from inter-CPU skew, and its timing outliers were retained. Raw: `results/px1-futex-address-reuse-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-address-reuse-rounds.md).

[48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e) recorded four exact printk notices splitting three records in the later unmapped-waiter run. Reconstruction again affects only the parsing view, including recording removed shutdown messages; every case and outlier stays accounted for. Raw: `results/px1-futex-unmapped-waiter-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-unmapped-waiter-rounds.md). Neither correction is an additional experiment or an admission result.

On October 4, U's `guest-8` candidate log records the same console interference inside one failed case return. The [exact fragments](../history/data/u-register-feedback-20261004.tar.gz.serial-fragments.csv) retain `F_CASE_RC 14216__unit` at line 728, the insertion `clocksource: Watchdog remote CPU 2 read timed out`, and `__closure 1` at line 729. Removing only that observed insertion in a parsing view reconstructs `F_CASE_RC 14216__unit__closure 1`; no missing return value is supplied. The [physical load-return extract](../history/data/u-register-feedback-20261004.tar.gz.load-outcomes.csv) therefore has 891 control and 890 intact candidate records, while the [eighteen guest batches](../history/data/u-register-feedback-20261004.tar.gz.guest-batches.csv) retain 891 completed cases per arm with QEMU exit zero. The repaired case is a failure, so neither arm gains an admission. Raw: `results/u-register-feedback-20261004/candidate891/guest-8/guest.log`; [recovered analysis](../history/data/u-register-feedback-20261004.tar.gz.md). The clock warning remains raw evidence; this is a reporting repair, not a clock or compiler repair.

[Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) record a split RC line undercounting `irq_fpu_usable` on 2026-10-03. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records poweroff interleaving, three bitmap loaders killed before results, `WK_COMPLETE` host shutdown and retries of only missing records. Raw controls: `results/wk-transport-state-controls-20261008/`. Original partial compressed output remains retained.

The [syscall user-memory prototype](../../experiments/proto/archive/native-abi/syscall-user-memory/analysis.md)
completed 48 cases in `results/px3-syscall-user-memory-20261010-02/`, but a
kernel stack-depth diagnostic split a result line and corrupted the base64
log archive. Decoding produced a gzip error, so the counter alone could not
support claims about the negative verifier diagnostics. The small control
was repeated with kernel console messages suppressed; `-03/` contains all
records and an intact archive. Its runner now validates gzip integrity and
reads the actual negative diagnostics before publishing its summary. This
check catches the observed transport bug and adds no admission condition.

The [message-publication prototype](../../experiments/proto/archive/native-abi/message-publication/analysis.md)
hit the same archive corruption in `results/px3-message-publication-20261010-02/`
despite `dmesg -n 1`: emergency-level `reboot: Power down` split base64 output
while serial data was still pending. Native measurement lines completed, but
the verifier archive failed gzip validation. The final `-03/` run saves the
kernel ring buffer, then sets console printk level zero after measurement
and before export; both guest archives validate. Ordinary printk suppression
alone did not exclude the shutdown message. The original corrupt output is
retained, and the execution/report distinction remains unchanged.

An independent 2026-10-03 shutdown defect in [10930374](https://github.com/eunomia-bpf/ebpfos/commit/10930374) powered off a `-no-reboot` guest while its serial tty still held the final log bytes. The dummy-network seed 1234/800 falsely failed 4/8 runs; a one-second drain produced 0/8 failures in that bounded check. The [differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) retains the three-seed rerun names. This diagnosis is transport truncation, not a verifier failure or a theorem that a fixed delay always drains serial output. Complete framed output or an acknowledged drain is stronger than assuming a short log or timing delay will suffice.

On 2026-10-02 [b2aaf841](https://github.com/eunomia-bpf/ebpfos/commit/b2aaf841) and [the SCSI event-drain record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-scsi-event-drain-live-summary.md) retain a missing phase-1 QMP action and timeout in `results/m3-vq-event-drain-20261002/live-final/`. The host reader began retaining partial serial lines between reads; `live-final3/` and `live-final4/` passed. The record explicitly treats partial-line loss as a possible cause, not a proven diagnosis. Buffering a record until complete is cheap orchestration work, preserves the actual Linux event, and is stronger than assuming each read ends at a line boundary. It grants no stock-verifier authority or general concurrency proof.

On 10-03 [f0683884](https://github.com/eunomia-bpf/ebpfos/commit/f0683884) caught a substring test accepting `GUEST_LINUX_RC=01` (exit one) as zero. [c237b3de](https://github.com/eunomia-bpf/ebpfos/commit/c237b3de) also found first-match parsing could accept a concatenated earlier passing exit or ignore later fallback batches. Its four negative controls required the authoritative run's complete exit and every relevant dispatch record. The historical per-run evidence gate was later dropped, as [the differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) explains; exact current-run parsing remains a measurement obligation, not a product admission/provenance policy.

The 2026-10-10 U copy regression control completed all 512 compiled outputs and
its success marker, but a poweroff printk interrupted one base64 line in the
verifier-log archive. Removing exactly that observed message recovered the
archive with valid gzip CRC and all expected tar members. The original serial
stream and recovery record remain in `results/u-copy-regression-20261010.tar.gz`;
the reproducer suppresses printk during transfer. This is transport recovery,
not a missing or inferred verifier verdict.
Commit `9d4e5e8a739449578d9b2b327e8dd9753792cd11` and the [original-body control](../../tests/record-copy-regression/README.md) record this exact recovery.

On October 5 [the M2 console record](../history/m2-busybox-unified-rounds.md) repaired two concatenated gzip frames whose separator was missing, recovering the separate payloads and CRCs. All 784 verdicts matched the prior report (six loads admitted); raw `results/m2-unified-console-20261005/report/` and `results/m2-unified-typed-load-20261005/guest-wire.log`. The [U field record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/FIELD-DECLARATIONS.md) also caught case 14092’s RCU printk tearing its pass/return lines: parsing first reported 223 instead of 224. The intact LOAD_RESULT 0 and a focused guest retry confirmed the missing admission, with identical admitted IDs afterward; raw `results/u-program-fields-20261005/`. The [V form-origin record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/ABI-TYPE-PROPAGATION.md) retained six corrupt compressed transport blocks and replayed only their exact objects with printk kept separately, then obtained complete decoding. Raw `results/v-form-origin-20261005.tar.gz`. CRC-validated payload recovery can repair an unambiguous transport view without inventing verdicts; ambiguous or incomplete cases need matched replay. Neither a repaired count nor a decoder test is additional source execution or performance evidence. Keep original wire bytes beside the recovered view, check case identity and actual load results, and distinguish compression framing from compiler/stock-checker failures.

On October 1 [the whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) and [status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md) retain `results/e3-provider-20261001T085302Z/`: the frozen adapter loaded and the raw console recorded its successful program FD, but kernel printk split E3_PROVIDER_LOAD_PASS and the shell exited one. This was the third reported blocker, after two actual load rejections. The record explicitly leaves package admission/publication, live-object use, migration and rollback unexecuted; recovering a load observation does not supply those results.

## Root cause

The shared serial stream interleaved kernel messages with controller output. A line boundary in that stream did not reliably delimit the controller's own records. This is distinct from a malformed controller value or an incomplete guest case.

The October 4 symbol-capture failure affected compiler input before a verdict existed. [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader) reports five console-spliced records. The [complete supplemental mappings](../history/data/i-loader-20261004.tar.gz.addresses-001.csv) contain 33,252 original and 33,256 quiet-capture rows across seven shards; the quiet set restores four names with no removed name: `asm_sysvec_error_interrupt`, `branches_show.417`, `hybrid_format_is_visible` and `umask_show.767`. These table differences do not reconstruct all five raw insertions. The retry lets `apic_ack_irq` emit but still reject on missing `__fentry__` BTF; `__common_interrupt` reaches a backend failure instead. The inventory repair adds no admission. [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md) and [original interrupted bytes](../history/data/i-loader-20261004.tar.gz.diagnostics-001.csv).

The transport lost or interleaved evidence after or during a real load. Inference: failure to observe a complete record was confused with a semantic verdict.

On 2026-10-11 a verbose FS-base boot diagnostic completed its native cases but asynchronous console messages interrupted the base64 execution envelope, so decoding failed. The original serial output remains in `results/p-fsbase-20261011.tar.gz` under `family-debug-transport-attempt/`; it receives no decoded-case credit. The corrected quiet guest retains complete native and BPF case records. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) separates this transport attempt from admission and execution.

## Options and trade-offs

Discarding damaged rows is easy but changes the experiment's scope. Silencing or broadly filtering kernel output can hide failures and clock warnings. Exact recorded reconstruction costs small analysis work and preserves auditable raw evidence; an ambiguous reconstruction should remain unresolved. Separating machine-readable output from the console could reduce future ambiguity at additional harness effort. These options change neither Linux behavior nor stock semantics nor measured kernel runtime; they protect the interpretation required by [Design Measurement](../../docs/design.md).

The September choice suppressed lower-priority console traffic at small harness effort, reducing the observed token interference while also narrowing the diagnostic stream. Keeping separate structured output and complete kernel diagnostics costs harness/transport work; exact reconstruction of a known insertion preserves raw evidence when the split is unambiguous. Broadly deleting notices or declaring all interrupted tokens failed loses useful evidence. These alternatives affect observation, not stock verification or a measured product speedup; the [September patch](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05) is a historical fixture change, not permission to change compiled Linux effects to pass a workload oracle.

Validating symbol/address syntax is cheap but cannot notice filtered-out names. Comparing required source symbols against the captured image inventory catches this observed input loss; a separately labelled quiet recapture costs a diagnostic boot and narrows console visibility, while preserving the original stream keeps its warnings auditable. Neither guessed replacement addresses nor broadly erased notices preserve evidence. This choice changes compiler-input observation, not Linux effects, stock acceptance or measured runtime speed, and fits [Design Measurement](../../docs/design.md). [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader), [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md).

Parsing any fragment maximizes apparent coverage but risks false outcomes. Discarding all partial batches loses complete measurements. Preserving complete records and retrying only missing loads on the same frozen inputs costs recovery effort and limits duplicate work. It keeps stock behavior unchanged and fits honest P9 measurement; successful transport says nothing about source execution or speed.

For E3, preserving the FD observation alongside the damaged marker separates admission from transport at small reporting cost. Ignoring the shell error loses an observed harness defect; interpreting it as a checker rejection invents one. Framed output or a matched replay can resolve ambiguous records without changing Linux behavior or stock checks. No runtime speed or replacement result follows. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

Formatting once and submitting one kernel-log record reduces opportunities for printk to interrupt an ordinary userspace serial record, with a fixed record-size limit and dependency on access to /dev/kmsg. It cannot prevent later console drain loss or interference during separate artifact exports. Separate framed diagnostic transport avoids that shared channel with more runner effort; parser recovery is appropriate only when retained bytes resolve the record unambiguously. None of these choices changes Linux semantics or stock admission, and the [August 21 patch](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77) contains no performance comparison. The later shutdown and base64 failures above retain those remaining limits.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw KVM output and honest limits. The prototype analyses retain the unchanged compressed consoles, exact notice lists and complete-case checks. The historical September token-interference repair used console suppression; its original raw stream and general atomic-record guarantee remain unestablished in the cited record. This lesson adds no broad log-suppression or admission rule.

For this U record the reconstruction is **fixed in the recovered parsing view**, while the original physical rows remain separate. The existing raw-preservation and honest-count rule in [AGENTS.md](../../AGENTS.md) applies; no broad filtering rule or compiler/kernel change follows. [Exact recovery scope](../history/data/u-register-feedback-20261004.tar.gz.serial-fragments.csv).

[AGENTS.md Execution evidence](../../AGENTS.md) requires raw KVM output; [WK recovery protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) separates transport failures from verdicts.

## Notice it early

Match every expected case before publishing totals, inspect the raw bytes around parser failures, and record every exact removed insertion. Keep clock warnings and outliers with the analysis and distinguish reconstructed parsing from original evidence.

Inspect around a missing token before inferring that the application did not run. Record any console-threshold change and retain independent kernel diagnostics when needed; require the actual guest exit channel and semantic output separately. [September choice](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05), [exit-channel lesson](qemu-exit-ignored-after-success-markers.md).

## PX3 archive recovery, 2026-10-10

PX3's [non-temporal store control](../../experiments/proto/archive/native-abi/non-temporal-completion/analysis.md)
on 2026-10-10 encountered one shutdown notice inside a base64 archive line.
The guest completed 150,000 trials and exited zero, but the host decoder
reported `Incorrect padding`. Removing the exact `[   10.108645] reboot: Power down`
insertion, while retaining the line's original base64 prefix, recovered the
complete archive with its gzip checksum passing. Dropping that whole line
instead produced corrupted decoded data. The unchanged compressed console,
recovered archive and recovery metadata remain under
`results/px3-non-temporal-completion-20261010-01/`; the README and adjacent CSV
retain both the original decoder error and the recovered measurements.
No guest was rerun. This is another parsing-view repair, not permission to
filter unknown notices or silently discard damaged output.

The subsequent [per-CPU context control](../../experiments/proto/archive/native-abi/percpu-context-exclusion/analysis.md)
hit the same stream problem in `results/px3-percpu-context-exclusion-20261010-01/`.
Its guest exited zero after 320 cases, but permissive base64 decoding accepted
parts of the `[    2.056070] reboot: Power down` insertion and saved an invalid
gzip archive. The later tar read failed with `EOFError`. Thus successful
base64 decoding alone did not establish an intact archive. The original
decoded archive and console are retained; removing only the exact insertion
produced a separate archive whose full gzip checksum passed. Its README and
325-row CSV retain the extraction error, recovery and independent watchdog
notice. Extraction now checks the actual gzip payload before reading members;
this catches the observed corruption and makes no execution claim by itself.

The [three-writer completion control](../../experiments/proto/archive/native-abi/multi-cpu-completion-order/analysis.md)
encountered the same transport problem after 90,000 completed trials and a
zero guest exit. The exact `[    7.924673] reboot: Power down` insertion
caused base64 decoding to fail before saving an original decoded archive.
Removing only that insertion recovered a separate archive whose full gzip
checksum passed. Raw `results/px3-multi-cpu-completion-order-20261010-01/`
retains the unchanged console, recovered logs and original error/recovery
metadata; its README and 74-row CSV retain the exact transport notice,
independent clock-watchdog notice and complete measurements. No guest rerun
occurred. This recurrence adds no broad filtering rule.

The [EDU DMA completion control](../../experiments/proto/archive/native-abi/device-doorbell-completion/analysis.md)
completed 64 cases / 128 transfers with guest exit zero, then encountered
`Incorrect padding` from the exact `[   15.037843] reboot: Power down`
archive insertion. Raw `results/px3-device-doorbell-completion-20261010-01/`
retains the original console/error and the separately recovered archive;
full gzip checksum validation passes. Its README and 71-row CSV record every
case and the exact removed notice. No original decoded archive existed,
no guest was rerun and no broader filtering rule was added.

The [in-flight EDU reprogramming control](../../experiments/proto/archive/native-abi/device-inflight-reprogram/analysis.md)
completed 48 cases / 112 joined transfers and exited zero before the exact
`[   13.218655] reboot: Power down` insertion broke archive decoding.
Raw `results/px3-device-inflight-reprogram-20261010-01/` retains the unchanged
console/error and separate recovered archive; full gzip checksum validation
passes. The README and 55-row CSV retain all cases and the exact notice.
No original decoded archive existed and no guest was rerun.

The [EDU interrupt identity control](../../experiments/proto/archive/native-abi/device-irq-completion-identity/analysis.md)
completed 48 cases / 144 transfers / 64 hard-IRQ entries and exited zero
before the exact `[   16.620004] reboot: Power down` insertion broke base64
decoding. Raw `results/px3-device-irq-completion-identity-20261010-01/`
retains the unchanged console/error and separate recovered archive with
full gzip checksum validation. Its README and 119-row CSV retain every
entry/case and the exact notice. No original decoded archive existed and
no guest was rerun; this recurrence adds no broader filtering rule.

The [EDU acknowledgment-register control](../../experiments/proto/archive/native-abi/device-irq-ack-bitfields/analysis.md)
completed 160 cases and exited zero before the exact
`[    1.917971] reboot: Power down` insertion broke base64 decoding.
Raw `results/px3-device-irq-ack-bitfields-20261010-01/` retains the unchanged
console/error and separate recovered archive with its full gzip checksum
passing. The README and 167-row CSV retain every case, expected negative
outcome and exact notice. No original decoded archive existed, no guest
was rerun and this recurrence adds no broader filtering rule.

The [direction-flag entry control](../../experiments/proto/archive/native-abi/interrupt-direction-flag/analysis.md)
completed three 128-case hard-interrupt runs with zero guest exits. Exact
`[    1.504325] reboot: Power down` and `[    1.794415] reboot: Power down`
insertions broke first/second archive decoding with `Incorrect padding`.
Raw `results/px3-interrupt-direction-flag-20261010-01/` and
`results/px3-interrupt-direction-flag-20261010-02/` retain unchanged consoles,
original errors and separate recovered archives with full passing gzip
checksums. The third original archive passes without recovery. Its README
and 404-row CSV retain all cases, exact notices and earlier objtool warnings;
recovery itself reran no guest, while subsequent boots tested source changes.

The [CMPXCHG16B alignment control](../../experiments/proto/archive/native-abi/cmpxchg16b-alignment-faults/analysis.md)
retained all 512 final cases and exited zero, but the exact
`[    8.027785] reboot: Power down` insertion corrupted its decoded archive
with `BadGzipFile:CRC check failed`. Raw
`results/px3-cmpxchg16b-alignment-faults-20261010-02/` keeps the unchanged
console, original corrupt archive/error and separate recovered archive with
its full checksum passing. The README and 971-row CSV retain all final
cases, exact notice and recovery; the earlier run's separate printk-buffer
loss is also explicit. Recovery reran no guest and adds no broader filter.

The [bit-index page-boundary control](../../experiments/proto/archive/native-abi/bit-index-page-boundary/analysis.md)
completed 576 cases / 288 hard timers and exited zero before the exact
`[    1.290714] reboot: Power down` insertion corrupted the decoded archive.
Raw `results/px3-bit-index-page-boundary-20261010-01/` retains unchanged
console, original corrupt archive and `EOFError`, plus a separate recovered
archive whose full gzip checksum passes. The README and 583-row CSV retain
all cases, the exact notice and recovery metadata. Recovery reran no guest
and adds no broader filtering rule.

The [divide-error register control](../../experiments/proto/archive/native-abi/divide-error-results/analysis.md)
completed 768 cases / 384 hard timers and exited zero before the exact
`[    2.642518] reboot: Power down` insertion broke base64 decoding. Raw
`results/px3-divide-error-results-20261010-01/` retains unchanged console,
original decoder error and a separate recovered archive whose full gzip
checksum passes. The README and 775-row CSV retain all cases, the exact
notice and recovery metadata. No original decoded archive existed; recovery
reran no guest and adds no broader filtering rule.

Look for complete named checks and end records. Keep timeout, loader kill, boot stall and verifier rejection as different outcomes.

Compare the program-load syscall outcome, raw console and shell marker before classifying a failed run. E3 retained all three, making the transport disagreement visible. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

Exercise record-size overflow and output-write failure as transport failures, then check complete records after shutdown. A single kernel-log write strengthens record emission; it does not establish receipt by the host or the operation's functional correctness. [Actual August marker emitter](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77).

## Related lessons

[global verification attribution](global-verification-attribution.md), [test run not execution](test-run-not-execution.md), [offline cache validity](offline-cache-validity.md).

The 2026-06-13 [artifact-gate report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-validation-and-artifact-gates-implementation.md) records another false verdict: a dmesg scan counted the command-line text panic=30 oops=panic as a crash. Matching actual diagnostic lines after the timestamp fixed it. Raw `results/phase1/20260613T161016Z-0effa4f9/`. Diagnostic words in configuration are not observations that the failure occurred. See the separate [command-line false-panic lesson](kernel-commandline-versus-failure-record.md) for that parser defect.

[report field quoting](report-field-quoting.md), [late futex waker](futex-address-and-wait-state.md#px1-futex-address-reuse), [unmapped futex waiter](futex-address-and-wait-state.md#px1-futex-unmap-registration), [early clock resolution](../../docs/dev/lessons/early-boot-timing-resolution.md).

The [two sleeping copy-fault control](../history/data/px1-mapping-copy-double-fault-20261010a.md) has exact serial insertions inside a destination-word name and a fault-entry timestamp. Generic line extraction retains the interrupted observations but does not reconstruct complete cases. The published [experiment CSV](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/measurements.csv) supplies the complete cases using its [explicit parsing-view joins](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/extract.py); the data index now links it alongside the original observations. The unchanged compressed console retains both notices, including the clock-watchdog message. This repairs reporting completeness without another guest run or a broad message filter.

The [third sleeping copy-fault record](../history/data/px1-mapping-copy-third-fault-20261010a.md) repeats the same transport defect: kernel stack/shutdown output interrupts some destination-word fields in the serial summary. Its generic extracts retain original fragments and the reported native client/guest verdicts, but this data review reconstructs no missing field. Raw stays held for a published exact parsing view before retirement; the pass marker alone cannot supply complete machine-readable cases. No guest was rerun and no broad notice filter was introduced.

The [native division record](../history/data/px3-divide-error-results-20261010-01.md) supplies another observed shutdown-notice insertion inside base64 transport. The original decoder error remains in saved recovery metadata; only a separate recovered archive exists. Its full gzip checksum passes, and parsed case aggregates agree with the saved result. This data review checks the recovered records without rerunning the guest or describing the original failed decode as successful.

The retained [October 4 loader record](../history/data/i-loader-20261004.tar.gz.md) shows clocksource output interrupting a kernel symbol inventory. Filtering the initial console produced valid symbol/address pairs while losing source names; the later quiet no-KASLR capture recovered them. The supplemental diagnostics retain both streams at source coordinates rather than reconstructing unknown bytes. This recovered compiler inputs and exposed later failures, without adding admissions. The same archive keeps an interrupted case-return token and an explicitly repeated unchanged native-relocation object separate from complete census verdicts.

The [October 4 pinned-provider reload](../history/data/m2-u-provider-pinned-20261004.tar.gz.md) retains RCU-stall and clocksource messages inside the structured return records for `find_vmap_area`, `d_walk` and `new_inode`. Its supplemental serial-diagnostics CSV preserves the original fragments and adjacent loader/verifier failures. Intact return records agree with the selected table; damaged tokens remain explicitly interrupted. No broad notice removal or new guest was used to establish that distinction.

The [pipe writer-chain record](../history/data/px1-pipe-growth-writer-chain-20261010a.md) supplied two exact kernel notices inside long user records: an input-device notice splits `received_bytes`, and a watchdog notice splits `joined_done_mask`. A reader of only the line-filtered summary cannot recover the missing continuation; the first data-review extraction stopped on its absent EOF field before publishing a named result. The [reassembly extract](../history/data/px1-pipe-growth-writer-chain-20261010a.serial-reassembly.csv) retains both exact fragments from the complete console, and named case fields agree with the producer's independent extraction. Removing only those known insertions recovers the original values; neither the notices nor a general unknown serial fragment may be discarded as a passing observation.

The [indirect-member archive](../history/data/lk-indirect-members-20261005.tar.gz.md) retains a kernel stack-depth notice inserted inside the explicit-static result's `duplication` name. The [reassembly record](../history/data/lk-indirect-members-20261005.tar.gz.serial-reassembly.csv) preserves that exact CRLF fragment, and [guest verdicts](../history/data/lk-indirect-members-20261005.tar.gz.guest-verdicts.csv) retain the restored field in its actual object/attempt scope. Removing only the known insertion joins the original user record; cumulative loads, unique functions and per-object copies still have distinct meanings.


The [fresh-writer merge records](../history/data/px1-pipe-fresh-writer-merge-20261010a.md) preserve exact serial insertions from input-device and watchdog notices and a module-result message inside a case record. The source-defined reader removes each observed fragment once at its checked case position, then validates all distinct fields against pipe state and final history. The cases CSV keeps the inserted fragment separately. This repair uses the complete console, changes no measured Linux value and supplies no explanation of watchdog scheduling.

The [pipe readiness follow-up](../../experiments/proto/archive/process-versions/pipe-merge-poll-readiness/analysis.md)
passed 24 native KVM cases before its first host extractor rejected row 0
with 302 of 484 fields. An input-device notice split `held_buffer1_len`;
a watchdog notice split row 1's `hold_end_ns`. Raw
`results/px1-pipe-merge-poll-readiness-20261010a/` retains the unchanged
console, first extractor and one unchanged diagnostic replay's traceback.
The initial tool failure is summarized separately, without claiming its
traceback was archived verbatim. The corrected parsing copy removes only
those two exact fragments at checked case positions. Its 32-record CSV
keeps both fragments with CRLF encoded as JSON and both failed host
attempts, then validates all source fields, masks, waits and byte histories.
No guest or measured code is rerun; this recurrence adds no broader filter.

The [sleeping pipe-poll control](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md)
retains three exact clock messages splitting case 6's `fresh_buffer1_tag`,
`held_ring_size` and `held_max_usage`. Inspection of the complete console
identified each fragment before extraction. Removing each once at checked
case/neighbor positions recovers all 190 original fields without a failed
guest or invented value. Its 31-record CSV preserves the full CRLF fragments
as JSON, all 24 native cases and the separate post-join observations. Raw
`results/px1-pipe-poll-merge-wait-20261010a/` stays unchanged; neither a broad
filter nor another guest run was used.

The [native exit-release control](../../experiments/proto/archive/runtime/user-join-exit-release/analysis.md)
retains a watchdog message splitting run A case 2's `dead_gate_open` and a
greatest-stack-depth informational message splitting run B case 23's
`private_fd`. Inspection preceded extraction; its parsing copy removes
only those exact CRLF fragments at checked case/neighbor positions. The
57-record CSV retains both fragments as JSON and every original field
from both guests. Raw `results/px1-user-join-exit-release-20261010a/` and
`results/px1-user-join-exit-release-20261010b/` remain unchanged. Neither
notice is discarded as evidence, the stack message is not treated as a
failure, and no broad filter or guest rerun was used for extraction.

The [exit-RCU descendant control](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md)
retains a watchdog notice splitting case 14's `cb1_queued_ns`. Inspection
of the complete console preceded extraction; only that exact CRLF fragment
is removed at checked case/neighbor positions in a parsing copy. Its
50-record CSV keeps the notice as JSON and all 125 original case fields.
Raw `results/px1-exit-rcu-descendants-20261010b/` remains unchanged;
line-filtered summary output alone loses the continuation. No broad filter
or guest rerun was used to recover it.

The [RCU/work/timer shutdown control](../../experiments/proto/archive/native-abi/rcu-work-timer-shutdown/analysis.md)
retains a watchdog notice splitting case 4's `stopped_task_matches`.
Inspection preceded extraction; only that exact CRLF fragment is removed
at checked case/neighbor positions in a parsing copy. The 31-record CSV
preserves the notice as JSON and all 157 original fields per case. Raw
`results/px1-rcu-work-timer-shutdown-20261010a/` is unchanged. No broad
filter or guest rerun was used to recover the interrupted record.

The [timer-queued work drain](../../experiments/proto/archive/runtime/timer-queued-work-drain/analysis.md)
retains three clock notices splitting case 3's `drain_held_timer_calls`
and `drain_held_work_calls`. Inspection of the complete console preceded
extraction. Only the exact CRLF fragments at checked case/neighbor positions
are removed in a parsing copy; the 24-record CSV retains their full bytes
as JSON and all 203 original fields per case. Raw
`results/px1-timer-queued-work-drain-20261010a/` stays unchanged. No broad
filter or guest rerun was used for extraction.

The [consumed-prefix control](../../experiments/proto/archive/runtime/work-prefix-cancel/analysis.md)
retains four inserted CRLF messages in
`results/px1-work-prefix-cancel-20261011b/`. The first host extractor rejected
239 of 240 fields in case 0 because a mouse-registration notice split
`observe_begin_ns` inside its number. Three known clock notices also split
case 1's work-call/return fields. The corrected parsing copy removes only
these exact fragments at checked case/neighbor positions. Its 35-record CSV
retains all fragments, the summarized failed extraction and all 240 source
fields per case. No guest rerun, broad filter or invented timing was used.

## A verbose prototype archive exceeded its transport deadline

[Migration access ready](../../experiments/proto/archive/runtime/migration-access-ready/README.md)
retains a completed native KVM run and an incomplete first compiled export under
`results/proto-migration-access-ready-20261011-01/`. The compiled serial contains
2,804,977 bytes and the archive start marker, but neither the end nor completion
marker. The 240-second runner deadline stops the guest while it emits that
archive. No completed compiled verdict or source-entry credit is recovered from
this partial stream. This is a transport truncation, not an observed stock
verifier rejection or a source-result failure.

The prototype runner archives the original transport source and a version with
only the host deadline changed to 600 seconds. Its compiled-only retry under
`results/proto-migration-access-ready-20261011-02/` exports a complete framed
archive. BPF object, native object and controller bytes match the first attempt;
all 48 loads admit, and the histories match the first native guest. Every full
level-two verifier log and both serial attempts remain compressed. The changed
transport allowance does not alter a verifier budget, hold bound, fixture body,
acceptance rule or product runner. Completion framing, rather than an elapsed
wait or an archive-start marker, supplies the successful execution evidence.


## Compressed serial bytes need integrity checks, October15

The [erased-input differential/CSVs](../../experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md) initially completed guest observations but exported a gzip archive with a bad CRC. Reject that transport; apparent corrupted records cannot establish a source-memory bug or matching results. A subsequent output-disk attempt had no usable guest block driver. Final serial chunks carry sequence/CRC with duplicate transmission, followed by full gzip validation; damaged fragments are ignored only when an intact checked duplicate supplies the exact bytes. Both complete4,096-record streams then match. Failed attempts remain compressed under results/v-erased-object-inputs-20261015/differential/.

On 2026-10-18,[RT's TTY diagnostic](../../experiments/rt-live/tty-analysis.md) left shell xtrace enabled across serial export. The ordinary reader failed;the diagnostic's raw serial remains unchanged. Anchoring actual marker lines and excluding exactly the four retained xtrace lines recovers a base64-valid,gzip-CRC-valid tar. No final execution result relies on this recovery:all three final TTY guests decode normally. The existing exact-reconstruction rule applies;disable tracing before exporting structured data rather than broadly filtering diagnostics. Raw:`results/rt-tty-callers-20261018-01/probe/`,reader and exclusion list in its replay archives.


## Census archive export, October26

The [WK export comparison/CSV](../experiments/wk/wk-fast-export-20261026/results.csv)
measures the same 32-program archive through UART and QEMU RAM: 7,129 bytes
in 1.295 versus 0.0359 seconds. The configured image has no block/network/virtio
support; its pagemap interface permits a driver-free RAM export. Only the
archive transport changes, through the existing fresh launcher, so the census
is not restarted. Actual console output remains separate from host framing
for retained readers. The initial rollout was enabled too early: firmware
prefixes before the first control line and absent guest directories/mounts
caused failed exports. Ten failed attempts remain named in the adjacent
prototype-failures.csv; eight closed payloads still match their original hashes,
but no verdict is accepted from them here. Final controls verify the entire
archive, both frozen name lists, real completion and staging cleanup. Raw:
`results/wk-fast-export-20261026/` and `results/kvm-fast-export-20261026/`.

The [October27 V keyboard input control/CSVs](../../experiments/v-linking/keyboard-execution-20261027/analysis.md) repeats the firmware-prefix failure on a ready message. BIOS terminal-control bytes immediately precede native-keyboard-ready on its first serial line. The initial host reader requires a line-start match, sends zero QMP events, and the real native guest times out with zero keyboard bytes. Its errno2 diagnostic is stale, not an observed failed pathname lookup. The corrected callback locates that exact marker within the completed line, preserves raw serial unchanged, and sends the requested emulated-key sequence. Fresh KVM controls require the exact raw keycodes and translated bytes as well as restored keyboard modes/active console; QMP acceptance alone is not execution evidence. The failed guest and its old reader, successful input receipts, measured source/binary and complete output remain alongside the linked CSVs. No kernel body, verifier rule or broad console filtering changes.

The [October27 V recovered-run progress attribution/CSV](../../experiments/v-linking/recovered-execution-20261027/progress-attribution.csv) rejects a read-only progress sample selected by the global newest transport directory: it belongs to another lane, and its console path has already been compressed. The owned F1 process is still running under its own launcher and raw directory. Resolve progress from actual process descendants or the phase export receipt, and retain compressed-console fallback. The experiment already collects owned exports; the mistaken diagnostic causes no guest restart, output reassignment or execution credit. Final validation uses only those owned phase records.

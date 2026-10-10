# Kernel notices interrupted structured guest records

An otherwise complete guest run can emit a structured record split by asynchronous kernel console text. Dropping the damaged record loses cases; filtering all notices can erase real failures. A repaired parsing view must remain distinguishable from the untouched raw output.

## What happened

The pre-October occurrence is September 22 [1d46971e](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05): its full report states that an asynchronous PS/2 probe printed inside a guest token and made an otherwise valid run fail its token check. The complete patch reduces kernel console verbosity with `busybox dmesg -n 1` before fixture oracles and compiler base64 output; it makes the same change in the donor init constructed by the stage runner. The record reports four-vCPU KVM stage/compiler/fixture positives and channel/failure negatives, without naming a raw directory for these particular controls. This audit read the complete patch and attributes that execution to its original report; it recovered no serial bytes and ran no guest. [Patch and dated report](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05).

Inference from the patch: lowering console verbosity reduces one interfering source but does not create atomic UART records, separate channels or a general reconstruction rule. Alert-level output can still reach the console, and suppressing ordinary messages reduces what the serial alone reveals about kernel behavior. A passing token after this change does not by itself establish that all earlier warnings or failure diagnostics were retained. The later exact parsing-view repairs below solve the same shared-stream problem while preserving their original compressed output. [Historical suppression choice](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05).

On 2026-10-10 [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce) recorded printk interruptions in two futex address-reuse records. The analysis records the exact four removed notices and reconstructs only its parsing view; all 36 cases remain checked. The guest also reported unstable TSC from inter-CPU skew, and its timing outliers were retained. Raw: `results/px1-futex-address-reuse-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-address-reuse-rounds.md).

[48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e) recorded four exact printk notices splitting three records in the later unmapped-waiter run. Reconstruction again affects only the parsing view, including recording removed shutdown messages; every case and outlier stays accounted for. Raw: `results/px1-futex-unmapped-waiter-20261010a/console.log.gz`, `analysis.json`; [retained report](../history/2026-10-10-proto-futex-unmapped-waiter-rounds.md). Neither correction is an additional experiment or an admission result.

On October 4, U's `guest-8` candidate log records the same console interference inside one failed case return. The [exact fragments](../history/data/u-register-feedback-20261004.tar.gz.serial-fragments.csv) retain `F_CASE_RC 14216__unit` at line 728, the insertion `clocksource: Watchdog remote CPU 2 read timed out`, and `__closure 1` at line 729. Removing only that observed insertion in a parsing view reconstructs `F_CASE_RC 14216__unit__closure 1`; no missing return value is supplied. The [physical load-return extract](../history/data/u-register-feedback-20261004.tar.gz.load-outcomes.csv) therefore has 891 control and 890 intact candidate records, while the [eighteen guest batches](../history/data/u-register-feedback-20261004.tar.gz.guest-batches.csv) retain 891 completed cases per arm with QEMU exit zero. The repaired case is a failure, so neither arm gains an admission. Raw: `results/u-register-feedback-20261004/candidate891/guest-8/guest.log`; [recovered analysis](../history/data/u-register-feedback-20261004.tar.gz.md). The clock warning remains raw evidence; this is a reporting repair, not a clock or compiler repair.

## Root cause

The shared serial stream interleaved kernel messages with controller output. A line boundary in that stream did not reliably delimit the controller's own records. This is distinct from a malformed controller value or an incomplete guest case.

The October 4 symbol-capture failure affected compiler input before a verdict existed. [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader) reports five console-spliced records. The [complete supplemental mappings](../history/data/i-loader-20261004.tar.gz.addresses-001.csv) contain 33,252 original and 33,256 quiet-capture rows across seven shards; the quiet set restores four names with no removed name: `asm_sysvec_error_interrupt`, `branches_show.417`, `hybrid_format_is_visible` and `umask_show.767`. These table differences do not reconstruct all five raw insertions. The retry lets `apic_ack_irq` emit but still reject on missing `__fentry__` BTF; `__common_interrupt` reaches a backend failure instead. The inventory repair adds no admission. [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md) and [original interrupted bytes](../history/data/i-loader-20261004.tar.gz.diagnostics-001.csv).

## Options and trade-offs

Discarding damaged rows is easy but changes the experiment's scope. Silencing or broadly filtering kernel output can hide failures and clock warnings. Exact recorded reconstruction costs small analysis work and preserves auditable raw evidence; an ambiguous reconstruction should remain unresolved. Separating machine-readable output from the console could reduce future ambiguity at additional harness effort. These options change neither Linux behavior nor stock semantics nor measured kernel runtime; they protect the interpretation required by [Design Measurement](../design.md).

The September choice suppressed lower-priority console traffic at small harness effort, reducing the observed token interference while also narrowing the diagnostic stream. Keeping separate structured output and complete kernel diagnostics costs harness/transport work; exact reconstruction of a known insertion preserves raw evidence when the split is unambiguous. Broadly deleting notices or declaring all interrupted tokens failed loses useful evidence. These alternatives affect observation, not stock verification or a measured product speedup; the [September patch](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05) is a historical fixture change, not permission to change compiled Linux effects to pass a workload oracle.

Validating symbol/address syntax is cheap but cannot notice filtered-out names. Comparing required source symbols against the captured image inventory catches this observed input loss; a separately labelled quiet recapture costs a diagnostic boot and narrows console visibility, while preserving the original stream keeps its warnings auditable. Neither guessed replacement addresses nor broadly erased notices preserve evidence. This choice changes compiler-input observation, not Linux effects, stock acceptance or measured runtime speed, and fits [Design Measurement](../design.md). [complete Step 16](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md#step-16-dispatch-under-the-cut-with-a-frozen-integrated-loader), [recovered loader analysis](https://github.com/eunomia-bpf/ebpfos/blob/fe6cc1d5a9aa1dbb7bb0db82513355e269b6034f/docs/history/data/i-loader-20261004.tar.gz.md).

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw KVM output and honest limits. The prototype analyses retain the unchanged compressed consoles, exact notice lists and complete-case checks. The historical September token-interference repair used console suppression; its original raw stream and general atomic-record guarantee remain unestablished in the cited record. This lesson adds no broad log-suppression or admission rule.

For this U record the reconstruction is **fixed in the recovered parsing view**, while the original physical rows remain separate. The existing raw-preservation and honest-count rule in [AGENTS.md](../../AGENTS.md) applies; no broad filtering rule or compiler/kernel change follows. [Exact recovery scope](../history/data/u-register-feedback-20261004.tar.gz.serial-fragments.csv).

## Notice it early

Match every expected case before publishing totals, inspect the raw bytes around parser failures, and record every exact removed insertion. Keep clock warnings and outliers with the analysis and distinguish reconstructed parsing from original evidence.

Inspect around a missing token before inferring that the application did not run. Record any console-threshold change and retain independent kernel diagnostics when needed; require the actual guest exit channel and semantic output separately. [September choice](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05), [exit-channel lesson](qemu-exit-ignored-after-success-markers.md).

## PX3 archive recovery, 2026-10-10

PX3's [non-temporal store control](../../experiments/proto/non-temporal-completion/README.md)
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

The subsequent [per-CPU context control](../../experiments/proto/percpu-context-exclusion/README.md)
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

The [three-writer completion control](../../experiments/proto/multi-cpu-completion-order/README.md)
encountered the same transport problem after 90,000 completed trials and a
zero guest exit. The exact `[    7.924673] reboot: Power down` insertion
caused base64 decoding to fail before saving an original decoded archive.
Removing only that insertion recovered a separate archive whose full gzip
checksum passed. Raw `results/px3-multi-cpu-completion-order-20261010-01/`
retains the unchanged console, recovered logs and original error/recovery
metadata; its README and 74-row CSV retain the exact transport notice,
independent clock-watchdog notice and complete measurements. No guest rerun
occurred. This recurrence adds no broad filtering rule.

The [EDU DMA completion control](../../experiments/proto/device-doorbell-completion/README.md)
completed 64 cases / 128 transfers with guest exit zero, then encountered
`Incorrect padding` from the exact `[   15.037843] reboot: Power down`
archive insertion. Raw `results/px3-device-doorbell-completion-20261010-01/`
retains the original console/error and the separately recovered archive;
full gzip checksum validation passes. Its README and 71-row CSV record every
case and the exact removed notice. No original decoded archive existed,
no guest was rerun and no broader filtering rule was added.

The [in-flight EDU reprogramming control](../../experiments/proto/device-inflight-reprogram/README.md)
completed 48 cases / 112 joined transfers and exited zero before the exact
`[   13.218655] reboot: Power down` insertion broke archive decoding.
Raw `results/px3-device-inflight-reprogram-20261010-01/` retains the unchanged
console/error and separate recovered archive; full gzip checksum validation
passes. The README and 55-row CSV retain all cases and the exact notice.
No original decoded archive existed and no guest was rerun.

The [EDU interrupt identity control](../../experiments/proto/device-irq-completion-identity/README.md)
completed 48 cases / 144 transfers / 64 hard-IRQ entries and exited zero
before the exact `[   16.620004] reboot: Power down` insertion broke base64
decoding. Raw `results/px3-device-irq-completion-identity-20261010-01/`
retains the unchanged console/error and separate recovered archive with
full gzip checksum validation. Its README and 119-row CSV retain every
entry/case and the exact notice. No original decoded archive existed and
no guest was rerun; this recurrence adds no broader filtering rule.

The [EDU acknowledgment-register control](../../experiments/proto/device-irq-ack-bitfields/README.md)
completed 160 cases and exited zero before the exact
`[    1.917971] reboot: Power down` insertion broke base64 decoding.
Raw `results/px3-device-irq-ack-bitfields-20261010-01/` retains the unchanged
console/error and separate recovered archive with its full gzip checksum
passing. The README and 167-row CSV retain every case, expected negative
outcome and exact notice. No original decoded archive existed, no guest
was rerun and this recurrence adds no broader filtering rule.

The [direction-flag entry control](../../experiments/proto/interrupt-direction-flag/README.md)
completed three 128-case hard-interrupt runs with zero guest exits. Exact
`[    1.504325] reboot: Power down` and `[    1.794415] reboot: Power down`
insertions broke first/second archive decoding with `Incorrect padding`.
Raw `results/px3-interrupt-direction-flag-20261010-01/` and
`results/px3-interrupt-direction-flag-20261010-02/` retain unchanged consoles,
original errors and separate recovered archives with full passing gzip
checksums. The third original archive passes without recovery. Its README
and 404-row CSV retain all cases, exact notices and earlier objtool warnings;
recovery itself reran no guest, while subsequent boots tested source changes.

The [CMPXCHG16B alignment control](../../experiments/proto/cmpxchg16b-alignment-faults/README.md)
retained all 512 final cases and exited zero, but the exact
`[    8.027785] reboot: Power down` insertion corrupted its decoded archive
with `BadGzipFile:CRC check failed`. Raw
`results/px3-cmpxchg16b-alignment-faults-20261010-02/` keeps the unchanged
console, original corrupt archive/error and separate recovered archive with
its full checksum passing. The README and 971-row CSV retain all final
cases, exact notice and recovery; the earlier run's separate printk-buffer
loss is also explicit. Recovery reran no guest and adds no broader filter.

The [bit-index page-boundary control](../../experiments/proto/bit-index-page-boundary/README.md)
completed 576 cases / 288 hard timers and exited zero before the exact
`[    1.290714] reboot: Power down` insertion corrupted the decoded archive.
Raw `results/px3-bit-index-page-boundary-20261010-01/` retains unchanged
console, original corrupt archive and `EOFError`, plus a separate recovered
archive whose full gzip checksum passes. The README and 583-row CSV retain
all cases, the exact notice and recovery metadata. Recovery reran no guest
and adds no broader filtering rule.

The [divide-error register control](../../experiments/proto/divide-error-results/README.md)
completed 768 cases / 384 hard timers and exited zero before the exact
`[    2.642518] reboot: Power down` insertion broke base64 decoding. Raw
`results/px3-divide-error-results-20261010-01/` retains unchanged console,
original decoder error and a separate recovered archive whose full gzip
checksum passes. The README and 775-row CSV retain all cases, the exact
notice and recovery metadata. No original decoded archive existed; recovery
reran no guest and adds no broader filtering rule.

## Related lessons

[Guest output attribution](guest-output-attribution.md), [report field quoting](report-field-quoting.md), [late futex waker](px1-futex-address-reuse.md), [unmapped futex waiter](px1-futex-unmap-registration.md), [early clock resolution](early-boot-timing-resolution.md).

The [two sleeping copy-fault control](../history/data/px1-mapping-copy-double-fault-20261010a.md) has exact serial insertions inside a destination-word name and a fault-entry timestamp. Generic line extraction retains the interrupted observations but does not reconstruct complete cases. The published [experiment CSV](../../experiments/proto/mapping-copy-double-fault/measurements.csv) supplies the complete cases using its [explicit parsing-view joins](../../experiments/proto/mapping-copy-double-fault/extract.py); the data index now links it alongside the original observations. The unchanged compressed console retains both notices, including the clock-watchdog message. This repairs reporting completeness without another guest run or a broad message filter.

The [third sleeping copy-fault record](../history/data/px1-mapping-copy-third-fault-20261010a.md) repeats the same transport defect: kernel stack/shutdown output interrupts some destination-word fields in the serial summary. Its generic extracts retain original fragments and the reported native client/guest verdicts, but this data review reconstructs no missing field. Raw stays held for a published exact parsing view before retirement; the pass marker alone cannot supply complete machine-readable cases. No guest was rerun and no broad notice filter was introduced.

The [native division record](../history/data/px3-divide-error-results-20261010-01.md) supplies another observed shutdown-notice insertion inside base64 transport. The original decoder error remains in saved recovery metadata; only a separate recovered archive exists. Its full gzip checksum passes, and parsed case aggregates agree with the saved result. This data review checks the recovered records without rerunning the guest or describing the original failed decode as successful.

The retained [October 4 loader record](../history/data/i-loader-20261004.tar.gz.md) shows clocksource output interrupting a kernel symbol inventory. Filtering the initial console produced valid symbol/address pairs while losing source names; the later quiet no-KASLR capture recovered them. The supplemental diagnostics retain both streams at source coordinates rather than reconstructing unknown bytes. This recovered compiler inputs and exposed later failures, without adding admissions. The same archive keeps an interrupted case-return token and an explicitly repeated unchanged native-relocation object separate from complete census verdicts.

The [October 4 pinned-provider reload](../history/data/m2-u-provider-pinned-20261004.tar.gz.md) retains RCU-stall and clocksource messages inside the structured return records for `find_vmap_area`, `d_walk` and `new_inode`. Its supplemental serial-diagnostics CSV preserves the original fragments and adjacent loader/verifier failures. Intact return records agree with the selected table; damaged tokens remain explicitly interrupted. No broad notice removal or new guest was used to establish that distinction.

# Interrupted or interleaved serial output changed verdict accounting

Kernel printk and partial guest shutdown can split structured result lines. Treating missing or malformed records as function verdicts can undercount admission or invent a rejection.

## What happened

On 2026-09-22 [1d46971e](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05) records the asynchronous PS/2 probe printing inside a workload token. The compiler runner also exported its artifact as base64 over that same UART. The repair reduced kernel console output before either export; the commit reports real four-vCPU KVM controls, but does not name their raw directory. This historical observation establishes interference between two output producers, not a verifier rejection or proof that console-level suppression excludes every later emergency message. The later shutdown recurrences below show that limitation. Keeping kernel diagnostics separate from framed workload/artifact output costs orchestration work and protects measurement without changing the compiled Linux operations or stock admission.

[Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) record a split RC line undercounting `irq_fpu_usable` on 2026-10-03. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records poweroff interleaving, three bitmap loaders killed before results, `WK_COMPLETE` host shutdown and retries of only missing records. Raw controls: `results/wk-transport-state-controls-20261008/`. Original partial compressed output remains retained.

The [syscall user-memory prototype](../../experiments/proto/syscall-user-memory/README.md)
completed 48 cases in `results/px3-syscall-user-memory-20261010-02/`, but a
kernel stack-depth diagnostic split a result line and corrupted the base64
log archive. Decoding produced a gzip error, so the counter alone could not
support claims about the negative verifier diagnostics. The small control
was repeated with kernel console messages suppressed; `-03/` contains all
records and an intact archive. Its runner now validates gzip integrity and
reads the actual negative diagnostics before publishing its summary. This
check catches the observed transport bug and adds no admission condition.

The [message-publication prototype](../../experiments/proto/message-publication/README.md)
hit the same archive corruption in `results/px3-message-publication-20261010-02/`
despite `dmesg -n 1`: emergency-level `reboot: Power down` split base64 output
while serial data was still pending. Native measurement lines completed, but
the verifier archive failed gzip validation. The final `-03/` run saves the
kernel ring buffer, then sets console printk level zero after measurement
and before export; both guest archives validate. Ordinary printk suppression
alone did not exclude the shutdown message. The original corrupt output is
retained, and the execution/report distinction remains unchanged.

An independent 2026-10-03 shutdown defect in [10930374](https://github.com/eunomia-bpf/ebpfos/commit/10930374) powered off a `-no-reboot` guest while its serial tty still held the final log bytes. The dummy-network seed 1234/800 falsely failed 4/8 runs; a one-second drain produced 0/8 failures in that bounded check. The [differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) retains the three-seed rerun names. This diagnosis is transport truncation, not a verifier failure or a theorem that a fixed delay always drains serial output. Complete framed output or an acknowledged drain is stronger than assuming a short log or timing delay will suffice.

The 2026-08-17 [signed recovery review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/signed-file-recovery-20260817/result-review.md) preserves a guest that completed assertions while stack-depth printk split the retirement marker. [9337b5fa](https://github.com/eunomia-bpf/ebpfos/commit/9337b5fa) moved that marker after cleanup; the next signed/control runs retained intact evidence. On 09-20 [f828df20](https://github.com/eunomia-bpf/ebpfos/commit/f828df20) also records reboot splitting compiler_exit=0 during console drain. These were evidence-transport failures, not provider rejection or proof that a successful guest had failed semantically.

The 2026-06-13 [artifact-gate report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-validation-and-artifact-gates-implementation.md) records another false verdict: a dmesg scan counted the command-line text panic=30 oops=panic as a crash. Matching actual diagnostic lines after the timestamp fixed it. Raw `results/phase1/20260613T161016Z-0effa4f9/`. Diagnostic words in configuration are not observations that the failure occurred.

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

On October 5 [the M2 console record](../history/m2-busybox-unified-rounds.md) repaired two concatenated gzip frames whose separator was missing, recovering the separate payloads and CRCs. All 784 verdicts matched the prior report (six loads admitted); raw `results/m2-unified-console-20261005/report/` and `results/m2-unified-typed-load-20261005/guest-wire.log`. The [U field record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/u-imports/FIELD-DECLARATIONS.md) also caught case 14092’s RCU printk tearing its pass/return lines: parsing first reported 223 instead of 224. The intact LOAD_RESULT 0 and a focused guest retry confirmed the missing admission, with identical admitted IDs afterward; raw `results/u-program-fields-20261005/`. The [V form-origin record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/ABI-TYPE-PROPAGATION.md) retained six corrupt compressed transport blocks and replayed only their exact objects with printk kept separately, then obtained complete decoding. Raw `results/v-form-origin-20261005.tar.gz`. CRC-validated payload recovery can repair an unambiguous transport view without inventing verdicts; ambiguous or incomplete cases need matched replay. Neither a repaired count nor a decoder test is additional source execution or performance evidence. Keep original wire bytes beside the recovered view, check case identity and actual load results, and distinguish compression framing from compiler/stock-checker failures.

On October 1 [the whole E3 record](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/README.md) and [status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md) retain `results/e3-provider-20261001T085302Z/`: the frozen adapter loaded and the raw console recorded its successful program FD, but kernel printk split E3_PROVIDER_LOAD_PASS and the shell exited one. This was the third reported blocker, after two actual load rejections. The record explicitly leaves package admission/publication, live-object use, migration and rollback unexecuted; recovering a load observation does not supply those results.

On 2026-08-21 [6fc2bd82](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77) replaced the split-repair test's ordinary formatted print with one complete write to /dev/kmsg. It formats into a 512-byte local record, refuses overflow, requires the write to consume the whole record and reports open/write/close errors. This is the specific earlier attempt to keep one diagnostic record intact; it does not make every surrounding marker atomic or change the provider operation. The [whole August 18 result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) and [plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-plan.md) identify the marker's reader/writer frontiers, pending append and exactly-once scope. Their clean historical KVM run used modified Linux 7.1.8-g99e60ab33538 under a signed test graph, with raw on the then-host at /home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a. That earlier provider result is not a rerun of the August 21 output repair or current stock-kernel closure credit; the repair commit retains no named new KVM invocation.

## Root cause

The transport lost or interleaved evidence after or during a real load. Inference: failure to observe a complete record was confused with a semantic verdict.

## Options and trade-offs

Parsing any fragment maximizes apparent coverage but risks false outcomes. Discarding all partial batches loses complete measurements. Preserving complete records and retrying only missing loads on the same frozen inputs costs recovery effort and limits duplicate work. It keeps stock behavior unchanged and fits honest P9 measurement; successful transport says nothing about source execution or speed.

For E3, preserving the FD observation alongside the damaged marker separates admission from transport at small reporting cost. Ignoring the shell error loses an observed harness defect; interpreting it as a checker rejection invents one. Framed output or a matched replay can resolve ambiguous records without changing Linux behavior or stock checks. No runtime speed or replacement result follows. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

Formatting once and submitting one kernel-log record reduces opportunities for printk to interrupt an ordinary userspace serial record, with a fixed record-size limit and dependency on access to /dev/kmsg. It cannot prevent later console drain loss or interference during separate artifact exports. Separate framed diagnostic transport avoids that shared channel with more runner effort; parser recovery is appropriate only when retained bytes resolve the record unambiguously. None of these choices changes Linux semantics or stock admission, and the [August 21 patch](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77) contains no performance comparison. The later shutdown and base64 failures above retain those remaining limits.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires raw KVM output; [WK recovery protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) separates transport failures from verdicts.

## Notice it early

Look for complete named checks and end records. Keep timeout, loader kill, boot stall and verifier rejection as different outcomes.

Compare the program-load syscall outcome, raw console and shell marker before classifying a failed run. E3 retained all three, making the transport disagreement visible. [E3 status](https://github.com/eunomia-bpf/ebpfos/blob/2fd155b3/experiments/e3-replace/STATUS.md).

## Related lessons

[global verification attribution](global-verification-attribution.md), [test run not execution](test-run-not-execution.md), [offline cache validity](offline-cache-validity.md).

Exercise record-size overflow and output-write failure as transport failures, then check complete records after shutdown. A single kernel-log write strengthens record emission; it does not establish receipt by the host or the operation's functional correctness. [Actual August marker emitter](https://github.com/eunomia-bpf/ebpfos/commit/6fc2bd82a53097dc06aad442d4ccd422f3b01d77).

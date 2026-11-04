# A passing guest was rejected by an obsolete success record

A host wrapper can report failure when a guest's success record gains a field but the wrapper still expects the old contiguous text. That is an observation-protocol mismatch: it must remain separate from the guest's assertions, emulator exit and actual compiler or verifier failures.

## What happened

On 2026-10-02 [2b5c0bb7](https://github.com/eunomia-bpf/ebpfos/commit/2b5c0bb7cf73b815140889d1e295bee96817f565) added publication across increasing epoch gaps. The control checked replacement from epoch 2 to 7, rejection of target 7 at epoch 7, and replacement to 11. Its success record inserted `epoch_gap=1` between the stateless and partial-export fields. The first wrapper reported FAIL because its expected string omitted that field, although the guest passed. The [whole dated status](https://github.com/eunomia-bpf/ebpfos/blob/2b5c0bb7cf73b815140889d1e295bee96817f565/runtime/STATUS.md) retains the initial raw path `results/r-runtime-epoch-gap-20261002/console.log` and the corrected real four-vCPU suite's nine passes under pinned kernel `29dd1b55b` and Ubuntu Clang 18.1.3, raw `results/kvm-test-20261002T194311Z/`.

The same commit changed both the C producer's record and the shell consumer's expected text. The wrapper separately required QEMU status one, its configured guest debug-exit success. These are historical transaction-model and native-route diagnostics; they establish neither complete compiled Linux switching nor a new execution in this review. [Producer, wrapper and status patch](https://github.com/eunomia-bpf/ebpfos/commit/2b5c0bb7cf73b815140889d1e295bee96817f565).

## Root cause

The shell's fixed-string search required the old fields to remain adjacent. Inserting a field made that substring absent. The record was not described as damaged by printk or missing from the console; the status and paired producer/consumer change identify an obsolete expectation. [Actual correction](https://github.com/eunomia-bpf/ebpfos/commit/2b5c0bb7cf73b815140889d1e295bee96817f565).

## Options and trade-offs

Updating the exact expectation with the producer is cheap and was the recorded repair; it still requires coordinated future field changes. Parsing the existing record into exact named values would tolerate field order or additions at greater harness effort, while preserving checks of actual outcomes. Accepting only a generic PASS substring is simpler but can overlook failed assertions, wrong values or later failure records; changing guest behavior merely to match old reporting text would lose the new epoch check. None of these reporting choices changes Linux behavior, stock-verifier acceptance or product performance. They fit the truthful differential evidence required by [Design Measurement and testing](../../docs/design.md#measurement-and-testing); no new product admission gate is justified.

## Decision and rule location

The historical wrapper was updated and its full suite passed. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest execution claims and retained failures. The defect is **fixed in the cited harness**; general compiled replacement remains open under [the current implementation plan](../../docs/implementation.md). The retired native publication protocol is not a current runtime requirement.

## Notice it early

When a wrapper disagrees with a passing guest, compare its complete expected record against the actual producer output and check emulator status separately. Exercise the consumer with the changed field and an explicit failing record; retain the first failed wrapper output rather than turning it into a verifier rejection. [Recorded mismatch and repair](https://github.com/eunomia-bpf/ebpfos/commit/2b5c0bb7cf73b815140889d1e295bee96817f565).

## Related lessons

[Interleaved serial records](interleaved-serial-records.md), [guest output attribution](interleaved-serial-records.md), [QEMU versus guest outcomes](qemu-exit-ignored-after-success-markers.md).

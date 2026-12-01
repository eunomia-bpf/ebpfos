# A control attempt failed before constructing its guest image

A runner failure during initramfs construction supplies no compiler, stock-verifier or source-execution verdict. A successful retry does not explain the original failure’s cause.

## What happened

On October 6 V’s initial void-pointer control driver failed while constructing its initramfs. Its wrapper trace and observed error remain in `results/v-void-pointer-facts-6531-20261006.tar.gz`; the report explicitly leaves the cause undiagnosed. The retry and subsequent candidate/composition guests completed in four-vCPU KVM with guest-end markers and zero exits. Their measured admissions remained 22 and all 59 targeted objects stayed identical. The failed preparation is separate from those completed comparisons. [whole void-pointer comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-VOID-POINTER-FACTS.md).

## Root cause

Undetermined in the retained report. The evidenced stage is initramfs preparation, before the intended guest comparison. It would be inference, unsupported here, to blame shared disk, timeout, compiler output or a particular missing file. [whole void-pointer comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-VOID-POINTER-FACTS.md).

## Options and trade-offs

Retrying the same protected inputs can finish the authorized comparison with limited extra orchestration effort; preserving the failed trace prevents the retry from hiding the limitation. Investigating the preparation error could improve reliability but requires its actual trace rather than a guessed kernel fix. Counting the attempt as rejection invents verifier evidence; rebuilding a different image would change the control. None of these choices changes Linux fidelity, stock limits or measured program speed. Today’s design still requires actual KVM execution evidence. [whole void-pointer comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-VOID-POINTER-FACTS.md).

## Decision and rule location

The report retained the failure and excluded it from terminal outcomes. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures and [design measurement](../../docs/design.md) owns actual experiment scope. The subsequent comparison completed; the historical preparation cause remains open/undiagnosed, without an inferred current product blocker. [whole void-pointer comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-VOID-POINTER-FACTS.md).

## Notice it early

Keep durable preparation exit/error output separately from guest logs. Confirm whether the intended guest was constructed and started before interpreting a wrapper status as a load verdict. [whole void-pointer comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-VOID-POINTER-FACTS.md).

# Reloaded continuation needs a command-cursor domain

A small step bounds its iteration count without bounding a saved cursor reloaded at a fresh entry. The verifier still needs the address operand's valid domain, and prototype entry checks cannot stand in for a faithful Linux continuation rule.

## What happened

On 2026-10-10 [7d782f0ef](https://github.com/eunomia-bpf/ebpfos/commit/7d782f0ef28f4141ed835ee7b50aab2d9574e09e) published this LLVM 18.1.3/BPF v3 prototype, using the unchanged stock verifier/JIT and one-vCPU/4-GiB canonical guest.

The [saved record-loop prototype](../experiments/proto/archive/loops/bpf-record-loop-continuation/README.md)
loaded five entries in stock Linux 7.1.8 #10 KVM. An unchecked one-visit step
rejected after 31 processed instructions at a command-array byte load with an
unbounded cursor. Steps checking captured `cursor <= end <= 255` admitted:
1/4/16/40 visits required 3,987/4,660/10,012/17,961 processed instructions.
All 16,384 BPF and 20,480 native final comparisons, 720,464 BPF and 1,246,816
native boundaries, and 20 unchanged malformed-state returns matched.
Raw is compressed under `results/proto-bpf-record-loop-continuation-20261010/`;
the report and adjacent CSVs retain verdicts, checks and host failures.

## Root cause

A fresh map reload does not carry the previous invocation's command-cursor
range. Even one visit cannot safely index commands without that domain. The
record index already has its source mask; a fixed step quantum does not bound
the distinct cursor. Checked fields are loaded once and their captured values
are used through the step. This fixture explicitly defines invalid-state
returns; it supplies no automatic source-derived Linux precondition.

LLVM specialized every static step's constant map address, removing its
physical pointer argument while BTF retained the source parameter. The fields
remain variable loads. This is scalar continuation in known map storage,
not a demonstration of independent typed-pointer verification. Static record
dispatchers retain their physical pointer argument. Larger step frames are
16 bytes; the successful 40-visit program has 680 slots/4,013 JIT bytes.

The new single-visit countdown and saved-state contract differ from the earlier
four-visit whole-loop organization. Admission at 17,961 instructions is not an
isolated measurement of splitting that rejected object. Successful level-one
logs retain aggregates rather than detailed paths or per-function work.

## Options and trade-offs

Smaller quanta limit work but leave the saved cursor's range obligation unchanged. Capturing and checking the public fixture state establishes its explicit input domain and costs entry branches; using later uncaptured reloads would lose the tested relationship. A product compiler could instead preserve a source-established invariant in private continuation storage, but that needs a written contract and separate admission/execution evidence. Inventing a new invalid-state return for ordinary Linux or inserting a runtime fallback would violate [Design P3/P4 and Execution](../../docs/design.md). Larger checked quanta amortize returns at increasing measured verifier work; these untimed syscall controls measure no runtime benefit. Source effects, contexts and legitimate intermediate states must survive any automatic C++ lowering.

## Notice it early

Carry or establish the domain of every saved operand used to form an address;
a small quantum controls work but does not establish those operand ranges.
The source continuation rule must preserve legitimate kernel behavior and
context. A prototype's explicit input checks are not a product admission fix.
The syscall-triggered checks demonstrate saved arithmetic progress only, with
no BPF timing, direct-runtime cost, intermediate-effects/fault/concurrency
proof, lock/IRQ/RCU safety, source-function admission credit or WK gain.

## Decision and rule location

[Design Execution and Verification](../../docs/design.md) own faithful bounded steps
and unchanged stock semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence.
The [prototype entries](../experiments/proto/archive/loops/bpf-record-loop-continuation/README.md) own their explicit saved-state contract. No generic product lowering is implemented, and no source-function or whole-image gain is claimed.

## Related lessons

[Native continuation cost](px2-native-continuation-size-and-cost.md),
[syscall transport/context limits](bounded-step-context-and-cost.md),
[static specialization can retain pointer BTF](px2-static-record-specialization-retains-pointer-btf.md),
[BTF void sentinel](px2-btf-void-pointee-is-type-zero.md),
[mixed diagnostic/data streams](stderr-contaminated-data-table.md).

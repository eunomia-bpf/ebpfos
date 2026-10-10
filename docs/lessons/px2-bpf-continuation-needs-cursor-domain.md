# Reloaded continuation needs a command-cursor domain

## What happened

The [saved record-loop prototype](../../experiments/proto/bpf-record-loop-continuation/README.md)
loaded five entries in stock Linux 7.1.8 #10 KVM. An unchecked one-visit step
rejected after 31 processed instructions at a command-array byte load with an
unbounded cursor. Steps checking captured `cursor <= end <= 255` admitted:
1/4/16/40 visits required 3,987/4,660/10,012/17,961 processed instructions.
All 16,384 BPF and 20,480 native final comparisons, 720,464 BPF and 1,246,816
native boundaries, and 20 unchanged malformed-state returns matched.
Raw is compressed under `results/proto-bpf-record-loop-continuation-20261010/`;
the report and adjacent CSVs retain verdicts, checks and host failures.

## Cause and limits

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

## Trade-offs and notice it early

Carry or establish the domain of every saved operand used to form an address;
a small quantum controls work but does not establish those operand ranges.
The source continuation rule must preserve legitimate kernel behavior and
context. A prototype's explicit input checks are not a product admission fix.
The syscall-triggered checks demonstrate saved arithmetic progress only, with
no BPF timing, direct-runtime cost, intermediate-effects/fault/concurrency
proof, lock/IRQ/RCU safety, source-function admission credit or WK gain.

## Rule location and related lessons

[Design Execution and Verification](../design.md) own faithful bounded steps
and unchanged stock semantics; [AGENTS.md](../../AGENTS.md) owns evidence.
[Native continuation cost](px2-native-continuation-size-and-cost.md),
[syscall transport/context limits](bounded-step-context-and-cost.md),
[static specialization can retain pointer BTF](px2-static-record-specialization-retains-pointer-btf.md),
[BTF void sentinel](px2-btf-void-pointee-is-type-zero.md),
[mixed diagnostic/data streams](stderr-contaminated-data-table.md).

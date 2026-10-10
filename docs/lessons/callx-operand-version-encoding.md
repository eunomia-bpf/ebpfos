# Two LLVM versions encoded the indirect-call operand differently

A consumer that decodes BPF indirect calls must read the emitted operand form for the actual backend. A decoder tied to one LLVM encoding can misidentify the target register or reject another valid emitted form.

## What happened

The September 8 [backend integration record](https://github.com/eunomia-bpf/ebpfos/blob/f9d6b52c/results/successor-bpf-backend-20260908/review.md) used real Clang 18 and 19 fixtures to expose an immediate-versus-destination-register callx encoding change. Request packaging preserved both and rejected malformed mixed encodings; the original packaging failure remains /tmp/opencode/v66-request.log. This repaired emitted-object decoding only. [Indirect-call admission](indirect-callx.md) still requires a supported stock form and a closed callable set; successful packaging did not make callx stock-admissible.

## Root cause

The producer encoding changed while the consumer assumed the older operand placement; the record identifies both forms but does not claim a verifier relaxation.

## Options and trade-offs

Decoding the actual two forms costs a small version-sensitive adapter and retains their real register meaning. Pinning the older backend reduces compatibility work but excludes new target features. Treating both fields as interchangeable accepts ambiguous bytes; rewriting calls after emission would hide source structure and is excluded today. Generic IR target analysis/direct dispatch is the product route under stock rules. No performance benefit was measured by the decoder repair.

## Decision and rule location

The retired packager understood both real encodings. [Design Calls through function pointers/P3](../design.md) owns complete target sets and verified calls; [AGENTS.md Safety invariant](../../AGENTS.md) excludes bytecode repairs.

## Notice it early

Compile and disassemble one indirect-call fixture with each actual backend. Validate the target operand and malformed mixed forms separately from the stock verifier verdict.

# An opcode-only cluster hid the atomic operation it needed

A failure cluster keyed only by an instruction's opcode can merge local updates with atomic updates when LLVM MC stores the LOCK prefix separately. A candidate for the apparent XOR cluster then reaches none of its actual first failures, even if a local instruction fixture passes. [Observed diagnosis](../../experiments/p-asm-files/BATCH.md).

## What happened

On 2026-10-10, [db2806d9](https://github.com/eunomia-bpf/ebpfos/commit/db2806d9) retained MC LOCK flags in logical-memory requirement reporting. WK's nineteen XOR8mi/mr failures actually used LOCK and sign-flag outputs. An unlocked-XOR candidate addressed none of them and was removed despite 1,024 matching local native/BPF KVM pairs and two stock bounds/null rejections. Its stock family processed 464 instructions; it did not execute any original Linux body. [Analysis and CSV](../../experiments/p-asm-files/BATCH.md), raw `results/p-memory-xor-20261010.tar.gz`.

The scoped C++ inspection found matching locked sites in all 109 selected originals: 61 OR8mi, 29 AND8mi, eighteen XOR8mi and one XOR8mr. Thirty-six MC prefix controls and fifty report tests passed. LLVM was 18.1.3; the candidate image used kernel `39766d799` plus the archived local-XOR descriptor patch, with stock verifier rules and budgets unchanged. Compiler/kernel candidate changes were withdrawn; only the diagnostic distinction remained. There was no full compile/load batch, original execution or new admission. [Published scope](../../experiments/p-asm-files/BATCH.md).

The later multi-instruction diagnostic control found another LLVM 18.1.3
representation: the object disassembler can return `LOCK_PREFIX` as a
standalone MCInst (nine of twelve leading-MOV logical-update controls), while
word-sized cases carry the prefix on the update. The parser's existing
two-instruction joining rule does not cover such a larger template. Reporting
the refusal's opcode alone would therefore regress the atomic classification.
The diagnostic records a contiguous following load/store opcode with its LOCK
flag; it grants no lowering and leaves the decoded CFG unchanged. All 24
bare/leading-MOV logical-prefix controls now retain the atomic-storage
requirement, and a trailing prefix is not attributed to RET. [Report/CSV](../../experiments/p-asm-files/BATCH.md),
raw `results/p-mc-refusals-20261010.tar.gz` (`host-prefix-refusal-failure.log`,
`host-tests.log`, `tests.py`). No new instruction semantics, KVM run or image
admission is claimed.

## Root cause

The MC instruction's prefix flag is not part of its opcode name. Reporting only that name discarded the atomicity distinction before candidate applicability was assessed. The [requirement patch](https://github.com/eunomia-bpf/ebpfos/commit/db2806d9) checks the LOCK flag alongside a logical operation that both loads and stores, and names the outstanding typed-storage or instruction-result binding. Local value agreement cannot establish the missing concurrency semantics.

## Options and trade-offs

Opcode-only ranking is simple and compact but misroutes this measured cluster. Retaining prefixes, memory effects and required results costs modest compiler/reporting work and preserves the actual Linux operation; it does not itself lower that operation or grant verifier authority. Implementing unlocked XOR is valid work for an applicable source site, but this control supplied zero expected gain in the selected cluster. Treating locked XOR as ordinary load/XOR/store would lose atomicity and ordering. [Source distinction and withheld candidate](../../experiments/p-asm-files/BATCH.md), [design P2–P4](../../docs/design.md).

The actual atomic-storage/result contract requires more compiler and substrate work and remains unresolved; a matching scalar output does not close it. No original execution cost or whole-image gain was measured. A richer cluster should retain facts that determine semantics and applicability, rather than an unrelated identity checklist. [Implementation's cluster discipline](../../docs/implementation.md), [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

Prefix-aware diagnostics live in [asm_inline_requirements.h](../../tools/componentizer/plan/asm_inline_requirements.h); atomic storage/result obligations remain routed to U. The unlocked candidate is withheld. [Design faithful assembly lifting](../../docs/design.md) and [implementation expected-gain discipline](../../docs/implementation.md) own the current rule; no verifier relaxation or bytecode rewrite is authorized.

## Notice it early

Cross the selected WK rows with decoded MC flags, operands and observable outputs before choosing a family fixture. Include both prefixed and unprefixed controls and ask how many first-failure originals the proposed rule actually reaches. The scoped inspection caught the zero intersection here; a positive local fixture alone would have missed it. [Counts and controls](../../experiments/p-asm-files/BATCH.md).

## Related lessons

[Machine flags and atomicity](machine-flags-and-atomicity.md), [zero-gain probes](zero-gain-probes.md), [failure cause clustering](failure-cause-clustering.md), [barrier dependencies](barrier-dependency-closure.md).

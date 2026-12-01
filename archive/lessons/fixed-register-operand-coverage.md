# An opcode list did not cover x86 fixed-register operands

A generic register operand in an instruction table does not establish that the lifter accepts the instruction's actual encoding and implicit registers. Removing failing fixtures makes the remaining differential pass, but leaves the excluded source forms unsupported.

## What happened

On 2026-10-03 [882fe22d](https://github.com/eunomia-bpf/ebpfos/commit/882fe22d) removed four newly added register-count shift fixtures after they remained unmapped and aborted the P differential. Their `=r,0,r` constraints met a binder using r10–r15, while the actual x86 count form required CL or a fixed count of one; parsed forms did not reach the generic `SHL32rr` table entry. [1dc68857](https://github.com/eunomia-bpf/ebpfos/commit/1dc68857) documented the immediate/fixed-one scope next to the operation table. These commit bodies and diffs are host-test evidence; they identify no KVM result for the excluded forms. The current [lifter](../../tools/componentizer/plan/asm_lifter.h) retains that scope comment.

On 2026-10-10 the string-port differential initially used the LLVM tied-input positions as source C operand numbers. Its native disassembly compared RCX instead of the chosen compare value and reloaded RCX from DX before REP INS. This was caught before execution. Source operands `%9` and `%8` name the explicit compare/count inputs; implicit read/write ties do not move those source operands. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`, `operand-numbering-before.c` and `operand-numbering-before.txt`; the corrected family matched 1,024 native/BPF KVM pairs.

## Root cause

On 2026-10-10 the port family exposed the complementary immediate forms:
LLVM 18 MC gives `IN8ri`/`OUT8ir` one explicit byte immediate and implicit
accumulator registers, with no DX read. MC assembly represents `$-1` as
immediate -1 but encodes unsigned port 255; `$256` is invalid. All three
widths now use their existing IN/OUT operation with that constant operand,
preserving full source DX and flags. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cite `results/p-port-immediate-20261010.tar.gz`: port host controls and
1,024 separately executed native/BPF KVM pairs, zero differences.

The fixture's abstract operands, the binder's chosen registers and the MC instruction's real operand constraints were different descriptions. A mnemonic or constructed opcode name was insufficient evidence of a reachable lowering. The historical description that removal kept the omission from reading as a gap is not evidence that variable-count source instructions were supported.

## Options and trade-offs

Retaining the failing fixtures exposes the unsupported forms but prevents the aggregate from completing. Removing them with an explicit exclusion lets supported forms continue to be tested at little effort, with reduced coverage. Implementing the actual fixed-register binding and count semantics costs compiler work and requires native-versus-lifted controls for count masking and flags, but preserves Linux's valid inputs. Replacing variable counts with constants or omitting their effects changes source behavior. None of these host choices establishes what the stock verifier accepts or a performance gain; actual emitted objects still need separate admission and execution evidence.

## Decision and rule location

The historical suite excluded four forms and documented its scope. [Design machine lifting](../../docs/design.md) requires faithful interpretation of configured machine code; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest limitations. **Open:** complete operand-form coverage, inferred from the retained restricted table rather than a new execution result.

## Notice it early

Inspect the MC opcode and explicit/implicit operands produced from the real source constraint, then verify that the binder can reach that exact form. Keep unsupported cases visible in coverage reports when a fixture is removed; a green smaller suite does not close them.

## Related lessons

[Immediate ports without source DX](immediate-port-unused-register-input.md),
[operation discovery](mc-rule-without-image-binding.md),
[narrow register facts](narrow-asm-input-upper-register-bits.md).

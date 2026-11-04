# A named register crashed numeric assembly operand expansion

An assembly matcher supplied a named physical register to an expander that assumed a decimal register suffix. The resulting exception stopped the compiler's inventory before any stock load, leaving an incomplete output stream rather than a verifier verdict.

## What happened

The October 4 pinned-provider run's `candidate-0fe3` preparation invokes `opt` with `p-x86-inventory` over the canonical linked Linux IR. Its [retained attempt diagnostic](../history/data/m2-u-provider-pinned-20261004.tar.gz.attempts.csv) records `std::invalid_argument` from `stoul`, through `asm_lifter::expand` and `matchReadCrKoperation`. The compiler revision [0fe3d509](https://github.com/eunomia-bpf/ebpfos/commit/0fe3d509465173b96b5b64f8630f15c08a92fe7c) is dated October 4, 12:50 UTC; that is the source commit's date, not a retained attempt timestamp. Raw: `results/m2-u-provider-pinned-20261004.tar.gz`, member `m2-u-provider-pinned-20261004/candidate/preflight.log`. The [whole recovery analysis](../history/data/m2-u-provider-pinned-20261004.tar.gz.md) distinguishes this failed preparation from the completed `cd66fbfe` census and its BTF retry. Neither later completion diagnoses this earlier exception.

The [form-scope extract](../history/data/m2-u-provider-pinned-20261004.tar.gz.forms-scope.csv) retains a valid first module row and a final interrupted assembly row with missing constraints, signature and function. These are producer interruption and the separate [headerless-table reader problem](headerless-result-tables.md). The driver/splitter option failure in another attempt belongs to [interface compatibility](third-party-dependency-abi-drift.md), not this parser defect.

## Root cause

The [historical matcher](https://github.com/eunomia-bpf/ebpfos/blob/0fe3d509/tools/componentizer/plan/x86_ir_pass.cpp#L510) binds the output as `%rax`/`RAX`. The [historical expander](https://github.com/eunomia-bpf/ebpfos/blob/0fe3d509/tools/componentizer/plan/asm_lifter.h#L132) handles register width modifiers `q`/`k` with `std::stoul(operand.reg.substr(1))`, assuming a register such as `R8`. Inference from these source paths and the saved stack: applying such a modifier to `RAX` attempts to parse `AX` as a number and explains the exception. The precise assembly call and modifier are absent from the retained backtrace; it does not establish malformed Linux source or a verifier failure.

## Options and trade-offs

Resolve physical registers and their width aliases from the operand binding, returning an explicit unsupported-form result when no register is available. This costs compiler implementation and host controls while preserving Linux operands; it changes neither verifier limits nor runtime work. Merely catching the exception improves failure reporting but does not compile the source. Skipping the offending assembly could finish an inventory while losing coverage; substituting a constant or native body would lose the source semantics required by [today's design](../../docs/design.md). A later successful census is useful scoped evidence, but replaying the exact failing input is still needed to establish that particular repair; none of these preparation attempts measures performance.

## Decision and rule location

The October 8 [4e456174 repair](https://github.com/eunomia-bpf/ebpfos/commit/4e4561743d186240edfd30ab6d0d150a9f86b703) replaces the decimal-suffix conversion with a lookup of the operand's actual register spelling across register banks and widths, returning false when absent. This is a source repair to the observed assumption, not a rerun of the October 4 abort. That exception path is removed; exact failed-input replay and complete assembly/source admission remain open. [Design P4/Measurement](../../docs/design.md) and [AGENTS.md execution evidence](../../AGENTS.md) own faithful lowering and honest stage attribution; the retained archive remains historical diagnostic evidence.

## Notice it early

Exercise width modifiers on named registers as well as numbered registers, and retain the first failing assembly input when conversion fails. Inspect the failed command, exception stack and output tail before using an inventory as a denominator. The saved compiler abort, partial row and absent load census make this problem visible before interpreting any admission count.

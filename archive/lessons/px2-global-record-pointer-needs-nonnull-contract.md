# A nonnull caller did not make the ordinary global pointer nonnull

An ordinary independently verified record-pointer parameter includes null.
Stock BTF can express a nonnull argument without adding executable checks, when
that contract follows from the actual source calls.

## What happened

On 2026-10-10, [b3793d4e](https://github.com/eunomia-bpf/ebpfos/commit/b3793d4e3100c684b67973c164c2efd0484b070c)
published the [one-visit pointer prototype](../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/README.md). It
removed the caller loop that exhausted work in the bound-40 predecessor.
Canonical stock Linux 7.1.8 #10 in one-vCPU KVM reached independent global
verification and rejected the first record read with `R3 invalid mem access
'mem_or_null'`. It processed 20 aggregate instructions with two total/peak states.
The otherwise identical global carrying `arg:nonnull` admitted at 3,909
instructions, 74 total/peak states; static admitted at 3,936/77. The accepted
programs matched 64 zero/one-visit cases combined, and all three native forms matched
96; only targets 0 and 7 executed. Raw is compressed under
`results/proto-bpf-record-pointer-nonnull-20261010/`; the report and adjacent CSV
retain complete failure messages, BTF tags, code and execution extracts.

## Root cause

The caller supplies a valid map-value address, but independent global checking
starts from its own BTF contract: generic 24-byte memory which may be null.
The stock declaration tag removes nullability from that contract; the caller
must satisfy it. Both global dispatchers have equal unlinked instruction bytes
and relocations; caller bytes also match, with different target names. This
pair isolates metadata rather than a runtime null branch. Const/volatile
qualifiers alone supplied no nonnull promise. No field ownership or native
object lifetime contract was tested.

## Options and trade-offs

A source-justified nonnull contract permits this read under stock rules without
runtime cost in emitted instructions. It cannot be applied indiscriminately to
Linux functions with nullable inputs; source behavior and every call need their
actual contracts. Static compilation admits this fixture after specialization,
so it is not an identical physical-interface control. Do not confuse its
success with global pointer-contract transport. The failed and admitted work
counts are not two completed proofs, and no cycles or WK gains are measured.

## Decision and rule location

[Design compilation and verification](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md)
own source equality and unchanged stock semantics.
The fixture uses the existing stock `arg:nonnull` declaration tag only for
calls that actually supply its map-value address. It adds no general Linux
annotation rule, pointer-field authority or product binding. Retaining a
runtime null branch is another possible source implementation, but inventing
one to bypass static proof would not meet Design P3; no such variant was run.

## Notice it early

Remove caller-loop complexity to reach the independently checked callee, then
inspect its actual BTF argument contract and first memory diagnostic. Keep the
untagged and tagged executable bytes/relocations separate from BTF changes.
Verify every source call satisfies a proposed contract before transporting it;
a known nonnull caller does not silently change a global callee's interface.

## Complete-source preparation recurrence, 2026-10-12

The [scoped timer check/CSV](../archive/experiments/u-imports/cleared-bitmap-source-20261012.md)
finds both output-address formals non-null from their actual whole-image
callers. An older isolated unit lacks these facts and rejects nullable output
memory at96 processed. WK's actual prepared unit carries the checked contracts
and reaches its real loop rejection at186 instead. Different source inputs
prevent isolated-rule attribution; both loads reject and neither entry runs.
Re-preparing an extracted body cannot recover callers already removed from
that body. Use the complete-source contract boundary when identifying the
remaining compiler failure; no annotation, source guard or loop cap follows.

## Compiled runtime recurrence, 2026-10-12

The [loaded-effect test and CSVs](../archive/experiments/rt-component-runtime/loaded-effects-analysis.md)
reached independent validation of the new `ebpfos_program_remove_effects`
function. Its registration formal started as nullable 496-byte memory even
though the fixture passed a known map address. Runs 02/03 rejected the first
handle read with `R3 invalid mem access 'mem_or_null'`; verbose run 03 identifies
that callee and instruction. The new runtime API now explicitly returns EINVAL
for NULL domain, scan, registration or registry inputs. Runs 04/05 admit and
execute the complete runtime with no contract promotion, forced inlining or
verifier change. This is the authored runtime's source behavior; it supplies
no compiler rule that inserts checks into unmodified Linux. Keep the earlier
tagged controls distinct from this source API repair.

## Related lessons

[Caller work failed first at bound 40](px2-global-record-pointer-caller-exhausts-work.md),
[global scalar bounds](px2-global-loop-caller-bounds.md),
[static specialization and BTF](px2-static-record-specialization-retains-pointer-btf.md).

## C++ parameter annotation spelling, 2026-10-16

The operator-requested [explicit-check cost fixture](../experiments/proto/archive/typed-memory/sched-explicit-checks/analysis.md)
uses `p __attribute__((btf_decl_tag("arg:nonnull")))`. Clang18 warns that this
spelling is ignored in its C++ fixture: emitted metadata lacks the parameter
tag and the ordinary checker rejects the memory read as nullable. Compiling
the C fixture retains the actual tag; a caller supplying its real map address
admits, while NULL-interface controls refuse. The separate nullable worker
keeps an explicit branch, measured at2→4 loaded BPF slots and26→38 JIT bytes.
This is the explicitly requested prototype alternative, not a source-nonnull
annotation rule or a design change. Inspect emitted metadata and actual load
behavior rather than treating a source attribute or a known caller as a
retained global contract.

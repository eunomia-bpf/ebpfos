# A resolved branch erased valid register facts

An instruction descriptor may mark a branch as having unmodeled effects even when the compiler has resolved its internal direct target. Treating that flag as an unconditional general-register clobber can discard valid source facts and block configured caller ABI inference.

## What happened

On 2026-10-10 [37b6cc4d](https://github.com/eunomia-bpf/ebpfos/commit/37b6cc4d) changes `NativeCallerRegisters`: an unprefixed resolved internal direct branch follows its real CFG edges without clearing all GP-register facts. Unknown instructions still clear them. The [configured control](../../tools/componentizer/plan/test_asm_configured_cfg.py) keeps an observed zero-high input through a selected branch and refuses a variant that really writes upper bits. The commit’s eleven host controls and configured-family 1,024 native/eBPF KVM pairs are retained in `results/p-inert-ex-20261010.tar.gz`.

Those comparisons cover the combined configured-CFG repair, not an isolated speedup or per-change admission gain. All 120 image statuses remained unchanged. This workstream did not rerun the controls.

## Root cause

A conservative descriptor summary was applied after the actual internal control transfer was known, losing facts without an instruction that changed the register bits.

## Options and trade-offs

Clearing every unmodeled-effect flag is safe but imprecise for this known branch. Ignoring such flags generally would invent facts across genuinely unknown effects. Following the resolved edge and actual register definitions requires instruction/CFG analysis and retains conservative failure outside that case. It fits P1/P2/P4 with no stock-verifier change; more precise inference may expose compilation opportunities, but neither whole-image gain nor performance improvement is measured here.

## Decision and rule location

[Design Compilation/P1/P4](../../docs/design.md) owns instruction and caller semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) prevents invented context or verifier authority. The existing MC caller analysis retains only facts justified by the real edge.

## Notice it early

Pair a harmless resolved branch with a real upper-bit clobber and confirm only the latter loses the caller fact. Keep unknown/external transfers unresolved.

## Related lessons

[linked mc pcs](linked-mc-pcs.md), [inert exception records](inert-exception-records.md), [bpf call abi](bpf-call-abi.md), [machine flags and atomicity](machine-flags-and-atomicity.md).

# Frozen callable address bits

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Follow an integer address freeze only when its operand is proven defined | 0 claimed; compiler correctness repair, WK pending | Baseline compiler boundary fails; repaired static/indirect suites pass; no KVM |
| Require complete incoming storage effects before excluding core output stores | 0; no relaxation | All 41 scoped store classifications agree before/after; no execution |

`freeze(select condition, ptrtoint(F), ptrtoint(G))` can choose an arbitrary
integer when the condition is poison. The callable-value walk now retains
`F` and `G` as producers plus `unbounded_frozen_integer`; nesting the freeze
inside another selection cannot discard that uncertainty. LLVM's defined
operand proof, including a constant actual source argument, retains finite
sets. Five compiler boundary cases cover both refusals and defined choices.
This analysis repair changes no source instructions or verifier rule.
The initial contextual control lacked the caller's source-input index because
it inserted that call after constructing the analysis; the corrected control
indexes the source call before querying. Both logs are retained.

The scoped canonical query materializes three bodies and 21 recorded direct
callers. `pcpu_block_update` and `update_cfs_rq_load_avg` each retain thirteen
data spans; `lookup_address_in_pgd_attr` retains fifteen unresolved spans.
Its public primitive output pointers do not establish complete incoming
storage or exclude callback aliases. Partial data-span results do not replace
WK's saved whole-image writer effects. All three queried bodies remain
unchanged and LLVM-verified; all structured rows agree after sorting unordered
views/leaves and excluding printed leaf IR metadata numbers.

The [saved CORE/image ranking](PRIORITY.md) still leads with clock read
(1,491/14,389 roots) and APIC read (1,485/14,368). WK `145603`'s newer
compiler checkpoint ranks APIC read/write at 12,263/12,262 and
`ktime_get_with_offset` at 12,258 overlapping compiled roots.
These open sets remain the priority; checkpoint reach is not an admission
gain. Completed WK `115921` reports no SC-owned loss. WK alone measures the
next admission and closure delta; native/eBPF differential remains pending.

[Key CSV](frozen-call-values-20261011.csv). Raw frozen sources, failed baseline,
scoped queries, checks and logs: `results/sc-core-field-effects-20261011/`,
compressed after publication to `results/sc-core-field-effects-20261011.tar.gz`.
LLVM/Clang 18.1.3; baseline compiler `906fb58ef`, libbpf headers `3fde97bea`;
canonical IR/BTF read in place. The retained first diagnostic link fails for
missing `-lbpf`; the existing shared `-l:libbpf.so.1` recipe builds successfully.
No whole-image run or new closure fixture was launched.

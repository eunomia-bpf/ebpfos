# U: halving rule, core follow-up

Raw: `results/u-halving-core-followup-20261011/` (compressed, retained).
[Key data](halving-core-followup-20261011.csv): 122 rows / 21,428 bytes.
One affected original body, four-vCPU KVM, canonical-config L1 `3fde97bea`,
LLVM 18.1.3; identical 32-tool preparations except `loop-counts.so`.
The existing rule is unchanged. No whole-image round was launched.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Proved source halving bound (`83e05a85d`) | **1 additional focused own body: `btf_record_find`**, bringing focused gains to four. Baseline: 8,193-jump rejection, 51,657 processed instructions; rule: complete load and independent global admission, 12,665 processed instructions. **Containing WK run pending.** | Existing representative: **1,632/1,632** canonical `search_extable` lookups and buffers match separate stock Linux ([analysis/CSV](halving-loops-20261011.md)); no new BTF-record execution. |

The baseline's verbose log also exhausts its 8 MiB buffer (`ENOSPC`), but
retains the terminal jump rejection and processed count. The candidate loads
with the same buffer and unchanged verifier limits. Source read helpers and
all original exits remain; this adds no pointer, capacity or lifetime fact.

Regression inspection precedes this check: `init_cea_offsets` and
`nr_processes` still need a valid remote producer; an index below eight does
not prove a stock remote pointer non-null. Five current core GS bodies retain
unchecked loaded destinations or unrestricted indices. Their source units
are retained; none receives a typing relaxation or a new admission claim.

Signed midpoint searches also remain outside the rule. Their canonical LLVM
uses wrapping `sub`/`add` followed by signed division. A host arithmetic
diagnostic starts at `(left,right)=(0,INT_MAX)` and repeatedly selects the
midpoint as the new left endpoint: by step 31, `left=midpoint=-2147483647`
while `left<right` stays true. Its 32 rows are retained, not a native kernel
execution or a claim about reachable Linux states. Without a proved span
bound, a geometric exit would truncate this recurrence. Annotations **+0**
(total **1**); both remote regressions remain open.

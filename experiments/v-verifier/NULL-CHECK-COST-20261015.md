# Proof-first NULL checks and static cost

| Rule / scope | Checks before → after | Emitted cost change | Advanced / admitted / lost |
|---|---:|---:|---|
| Reuse grounded source joins and checked argument facts; 48 saved programs (41 nullable-class originals, 7 controls) | 291 → 285 | −18 BPF slots / −144 bytes | 0 / 0 / 0 |

The compiler now reports inserted checks, discharged uses, constant-NULL call conflicts and added IR operations **per function**. It checks existing whole-image argument contracts and dominating comparisons first, then the shared source proof for PHIs/selects. Discharged uses can reuse an earlier inserted guard; they are not independent whole-image facts. A BTF type or LLVM `nonnull` alone supplies no NULL proof. Checks remain wherever proof fails; source operations and ordinary verifier checks remain. Repeated application adds zero checks on all48 programs. Eleven generic host controls pass, including an unchecked join arm, nullable versus nonnullable contracts, optimizer-only attributes, literal-NULL comparison folding and a deliberately conflicting NULL actual.

One scoped KVM run checks all five changed programs as ten paired loads through WK's existing loader, with the same image, authority and limits. All retain their later pointer/ABI rejection. The other43 ELFs, including all four previous admissions, remain byte-for-byte unchanged. No entry executes. This step reduces check cost; the next admission mechanism is typed argument/pointer producers on WK's scheduler cut, not additional checks around these later scalar failures.

[Program counts](NULL-CHECK-COST-20261015.csv), [per-function checks and cost](NULL-CHECK-COST-20261015-functions.csv). The latter covers184 emitted function instances, including repeated support bodies, rather than184 distinct Linux originals. Static guard cost compares emitted function sizes against the original unguarded ELF; optimization cost compares against the previous guarded ELF. BPF slots include the second word of wide instructions. Neither metric is native/JIT cycles or dynamic branch count.

| Previously admitted original | Inserted checks | Guard cost versus unguarded body |
|---|---:|---:|
| `task_dead_fair` | 2 | +6 BPF slots /48 bytes |
| `generic_fillattr` | 2 | +7 slots /56 bytes |
| `i8042_command` | 1 | +3 slots /24 bytes |

Runtime cost is **unmeasured**: it must be measured through the common in-place framework and existing kernel callers, without a function-specific execution adapter. The terminal-effect test-run restriction remains intact. WK's scheduler module-cut acceptance and any new admission/differential remain pending.

Raw `results/v-null-check-cost-20261015/`: `kvm/1.serial.gz`, `kvm/1.tar.gz`, paired verdicts, host commands, function metrics and frozen checks archive. Inputs and unguarded/guarded ELFs come from the earlier `results/v-null-use-poc-20261015/checks.tar.gz`; all48 reconstructed previous-guard ELFs match it byte-for-byte. Both compiler arms use frozen source `8832b240a`; original lowerings remain25490598d and the borrowed matching image remainsc74a822dde65,4 CPUs/4096 MiB. Eight original representative programs precede the complete recovered-group host check. The missing runner helper stops preflight before KVM and is restored from committed source. No new whole-image preparation or batch is launched, and admission loads are not promoted to execution or timing.

# Bounded loops with multiple exits (2026-10-05)

The C++ `p-loop-iterators` pass now places destruction on every source loop
exit edge. Early returns and breaks retain their source effects and SSA
values; a predecessor that bypasses the loop does not destroy an uninitialized
iterator. The exhaustion path still joins the normal latch cleanup, with
LCSSA values supplied from the last iteration. The source predicates, first
iteration and proven maximum backedge count remain intact.

Supported loops have a conditional latch with a normal exit, branch exit
edges, affine integer induction and a constant ScalarEvolution maximum within
the stock numeric iterator's limit. Nested loops, unconditional latches,
non-branch exits and other bound forms remain unsupported. An open iterator
never spans a resumable yield. No verifier semantics or limits change.

## Measured result

The full authority-cut comparison changes only the loop plugin in the
previous independent-loop recipe. Source/BTF remain the pinned matching
`20261004-f696333e3` inputs and all 1,031 roots are rebuilt.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 13 | 13 | 0 |
| Extraction failures | 843 | 843 | 0 |
| Entry failures | 168 | 168 | 0 |
| Codegen failures | 7 | 7 | 0 |
| Stock admitted | Unmeasured | Unmeasured | Unmeasured |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

No first outcome changes. Raw evidence:
`results/p-loop-cleanup-20261005/canonical/{build.tsv,summary.json,comparison.json}`;
baseline `results/p-loop-exits-20261005/canonical/`. The matching full
direct-entry guest is not configured; fixture admissions below add **zero
BusyBox substitutions** and are not cohort admissions.

Paired native-entry builds of the six ranked roots add six iterator scopes:

| Root | Maximum backedges before / after | Compiler outcome before / after |
| --- | --- | --- |
| `choose_new_asid` | 5 / 5, 5 | Compiled / compiled |
| `exit_robust_list` | None / 2047 | Compiled / compiled |
| `folio_mark_accessed` | None / 255 | Compiled / compiled |
| `rcu_gp_cleanup` | None / 4 | Compiled / compiled |
| `load_elf_binary` | None / 65534 | Codegen / codegen (import argument count) |
| `rcu_core` | None / 3 | Codegen / codegen (asm tokens) |

Both arms use the same original native cut, ABI dictionary and frozen passes;
only the loop plugin differs. These selected builds supply no new full native
or admission count. Raw `selected-{before,after}/` and
`selected-comparison.json`; the ranking inventory is retained in
`results/p-loop-exits-20261005/inventory.tsv`.

## Verification

**11,000 native differential cases pass**, including early return, a shared
completion block, a path bypassing the loop, decreasing induction, varying
stop points and multiple iterator scopes. Every output and scope count
matches the original; oversized-bound exclusion still passes. Raw `native.log`.

Four-vCPU KVM reuses the stock-verifier Linux 7.1.8 image, SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The original million-iteration control rejects at 1,000,001 processed
instructions (limit 1,000,000). Child / early-exit parent admit at **72 / 100**.
**36 parent and 36 nested child calls** execute across four CPUs with exact
final memory/returns, one entry/call and one prelude/completion/lease/statistic
per invocation. Inputs exercise early stops at 1, 63, 64, 65, 128, 129 and
257 iterations, plus the source's million-iteration boundary and normal exit.
Raw `kvm/{console.log,qemu-exit.txt}` and `kvm-driver.log` (guest exit 0).
The previous plugin leaves the same parent untransformed (`before-compile.log`).
No new kernel build or large image/IR copy is made under results.

Next: stock admission and composed execution through R's matching entry
round; typed reconstruction of pointer loop state. Remaining x86 opcode/root
residue is in [SECTION-ORDER.md](SECTION-ORDER.md).

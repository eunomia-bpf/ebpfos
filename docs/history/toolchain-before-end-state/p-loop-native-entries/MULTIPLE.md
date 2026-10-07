# Independent bounded loops (2026-10-05)

The C++ `p-loop-iterators` pass now visits each top-level loop in the selected
root, rather than skipping functions with more than one loop. It keeps source
header identities and refreshes LoopInfo and ScalarEvolution after each CFG
change. Each eligible loop has its own iterator storage and cleanup. Nested
loops, multiple exits, nonconstant maximum bounds and oversized spans retain
their existing exclusions. A root with iterator scopes is still excluded from
resumable splitting; an open iterator cannot span a yield.

## Pinned cohort

The full authority-cut comparison uses the same 1,031 matching-source roots,
canonical `20261004-f696333e3` source/BTF, entry, authority and frozen compiler
recipe as the scalar-snapshot landing. Only the loop plugin changes.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 13 | 13 | 0 |
| Extraction failures | 843 | 843 | 0 |
| Entry failures | 168 | 168 | 0 |
| Codegen failures | 7 | 7 | 0 |
| Stock admitted | Unmeasured | Unmeasured | Unmeasured |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

No per-root outcome changes. Raw
`results/p-loop-exits-20261005/canonical/{build.tsv,summary.json,comparison.json}`;
baseline `results/p-loop-snapshots-20261005/canonical/`. No matching full
direct-entry guest is configured. The KVM fixture below adds **zero BusyBox
substitutions**, and its admissions are not cohort admissions.

An LLVM API inventory identifies 13 original native-cut roots with multiple
loops and at least one statically bounded affine loop. Of these, the actual
native-entry compiler recipe now transforms **13 loops in 10 roots**:

| Root | Iterator maximum backedges | Compiler outcome before/after |
| --- | --- | --- |
| `begin_new_exec` | 63 | Compiled / compiled |
| `choose_new_asid` | 5 | Compiled / compiled |
| `folio_add_file_rmap_ptes` | 3 | Compiled / compiled |
| `rcu_segcblist_accelerate` | 1 | Compiled / compiled |
| `rcu_segcblist_advance` | 1 | Compiled / compiled |
| `copy_process` | 3 | Codegen / codegen (`memset`) |
| `do_exit` | 3, 3 | Codegen / codegen (asm) |
| `dup_task_struct` | 3 | Codegen / codegen (`memcpy`) |
| `flush_tlb_mm_range` | 62, 62 | Codegen / codegen (AX constraint) |
| `mprotect_fixup` | 4, 2 | Codegen / codegen (entry stack arguments) |

`load_elf_binary`, `rcu_core` and `rcu_gp_cleanup` are not transformed by the
actual recipe. All 13 keep their recorded compiler classes. This is a selected
native-entry diagnostic against the recorded pre-snapshot recipe, not a new
full native-entry or admission count. The snapshot change cannot transform
these multi-loop roots. Raw `inventory.tsv`, `selected-native/{results.json,
comparison.json,*-4.log}`; two LLVM `no_cfi` inventory parse failures remain
in `inventory-errors.log`.

## Verification

**6,000 native differential cases pass**: the four existing modes plus two
independent-loop modes, including a runtime early stop and different maximum
bounds. The second loop consumes the first loop's final state. Iterator
construction/destruction counts and every memory output match the original.
Raw `native.log`. An initial fixture incorrectly expected the first loop's
maximum bound for both constructions; its failure is retained in
`native-initial.log` and the corrected expectation distinguishes the scopes.
Existing oversized-bound and multiple-exit exclusions pass.

Four-vCPU KVM reuses the stock-verifier Linux 7.1.8 image, SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The original million-iteration control rejects at 1,000,001 processed
instructions (limit 1,000,000). Child / two-loop parent admit at **72 / 127**
processed instructions. The parent executes **two million-iteration loops**
per invocation; four parent and four nested child calls finish with exact
returns and memory, one entry per call and one prelude/completion/lease/statistic
per invocation. Raw `kvm/console.log`, `kvm/qemu-exit.txt`, `kvm-driver.log`.
The previous plugin leaves the same two-loop parent untransformed
(`before-compile.log`). No verifier rules or limits change; no new kernel
build or large image/IR copy is made under results.

Next: measure these lowered roots in R's matching full-signature entry guest.
The inventory also retains six roots with bounded multiple-exit loops, and
the earlier loop-state inventory identifies pointer checkpoints as the larger
unsupported class. Remaining x86 opcode/root residue is recorded in
[SECTION-ORDER.md](SECTION-ORDER.md).

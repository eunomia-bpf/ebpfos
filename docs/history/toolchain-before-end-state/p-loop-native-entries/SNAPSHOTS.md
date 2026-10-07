# Scalar snapshots across resumable steps (2026-10-05)

`p-loop-steps` now saves integer loop invariants that cannot be recomputed
from the current typed arguments. A pre-loop load or call runs once; its
result is stored alongside the loop PHIs and restored on re-entry, including
uses in completion blocks. Pure argument-derived values are still recomputed.
Pointer snapshots remain unsupported. The existing 64-byte frame and
64-iteration step limits are unchanged; oversized frames are left untouched.
All code production is in the C++ LLVM pass.

## Pinned cohort result

The full 1,031-function authority-cut comparison changes only the loop plugin
in the frozen P section-order recipe, using the same canonical
`20261004-f696333e3` source, BTF, import authority and context entry.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 13 | 13 | 0 |
| Extraction failures | 843 | 843 | 0 |
| Entry failures | 168 | 168 | 0 |
| Codegen failures | 7 | 7 | 0 |
| Stock admitted | Unmeasured | Unmeasured | Unmeasured |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

No per-root outcome changes. Raw evidence is under
`results/p-loop-snapshots-20261005/canonical/{build.tsv,summary.json,comparison.json}`;
the baseline is `results/p-section-order-20261005/after/`. The matching full
direct-entry guest is not supplied by this recipe; the fixture below adds
**zero BusyBox substitutions**, and cannot supply its admission/running count.

An LLVM API inventory of the original native cut finds six scalar-snapshot
candidates. This inventory precedes instruction lowering and is diagnostic.
Building those six through the frozen native-entry recipe adds resumable
lowering to three already compiled roots:

| Root | Checkpoint bytes | Compiler outcome before/after |
| --- | ---: | --- |
| `call_timer_fn` | 8 | Compiled / compiled |
| `mutex_trylock` | 24 | Compiled / compiled |
| `tick_handle_periodic` | 16 | Compiled / compiled |

`__free_frozen_pages` retains its too-many-arguments codegen failure,
`inode_set_ctime_current` its aggregate-return failure, and
`sched_use_asym_prio` its parameter-type entry failure. They are not newly
checkpointed by this pipeline. Raw `source-inventory.tsv` and
`selected-native/{results.json,*-4.log}` retain these distinctions and the
inventory's two LLVM `no_cfi` parse failures. No new full native-entry count
or admission is inferred from the selected builds.

## Verification

The native differential suite passes **6,000 cases**, including 1,000 new
snapshot cases through the fixed direct entry. The invariant's source memory
changes inside the loop; restoring or recomputing the wrong value changes
both iterations and completion output. Existing multi-block, early-exit,
aggregate and memory-only cases pass. Pointer and oversized snapshot fixtures
remain untransformed. Raw `native.log`; the new fixture also emits directly
through LLVM's BPF backend. The previous plugin leaves the new KVM parent
untransformed (`before-compile.log`).

A real four-vCPU KVM run uses the existing stock-verifier Linux 7.1.8 image,
SHA-256 `20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The original control rejects at 1,000,001 processed instructions (limit
1,000,000). Child and snapshot parent admit at **723 / 813** processed
instructions. The parent's 24-byte frame retains its pre-loop entry counter
while re-entry increments that counter. **280 parent calls / 600 entries**
and **600 child calls / 1,200 entries** preserve final returns and memory on
four CPUs; preludes, completions, leases and call statistics execute once.
Raw `kvm/{console.log,qemu-exit.txt}` and `kvm-driver.log` (guest exit 0).
The kernel image remains in `.build/p-loop-kernel/`; no new kernel build or
large image/IR copy was made under results.

Next: apply the broadened loop pass in R's matching full-signature entry
round and measure stock admission and composed execution. Remaining x86
stops in this authority cut still require native stack/IRQ/FPU/TLB context;
their opcode/root table is in [SECTION-ORDER.md](SECTION-ORDER.md).

# Numeric iterator ranges (2026-10-05)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Paired replay of R's completed **dd9ff** round: **1,009 cut roots**, the
same final producer recipe, stock tracing entry, exact native addresses and
runtime image. Only the C++ loop plugin changes. LLVM/Clang **18.1.3**;
frozen compiler **eb543980**, kernel source **dd9ff6c42**. Actual guest image
SHA-256: `5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

| Metric | R baseline | P replay | Change |
| --- | ---: | ---: | ---: |
| Compiled | 761 | 761 | 0 |
| Stock admitted | 18 | 19 | +1 |
| Bound together | 18 | 19 | +1 |
| Clean running | 16 | 17 | +1 |

**`reusable_anon_vma`** changes from
`invalid unbounded variable-offset read from stack R2` to admitted and
**14 compiled calls / zero fallback** in the composed BusyBox workload.
Every previous admission remains admitted. Of 761 prior objects, 701 remain
byte-identical and 60 change. The only other recorded stock diagnostic change
is an instruction-number change in `chacha_permute`'s terminal store; it
remains rejected. There are no compiled gains or losses.

All 19 admitted objects are reloaded together, using their emitted entries.
The composed run exercises 18 roots, records 2,429 compiled calls and the
existing 17 `sigaction_compat_abi` fallbacks. That root and uncalled
`tracefs_d_revalidate` are excluded from the clean count. BusyBox output equals
native, first divergence is -1, both four-vCPU / 3 GiB KVM exits are zero,
and console recovery is empty. Aggregate call-count differences include
background/coverage variation; the new clean root has 14 actual calls.

`bpf_iter_num_next` terminates a loop in the stock verifier, but the integer
loaded through its returned pointer has no scalar range. The pass used that
integer to reconstruct affine source PHIs. In `reusable_anon_vma`, this lost
the bound on an index into a three-element stack array.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-iterator-range-20261005.tar.gz](../../results/p-iterator-range-20261005.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#loop-iterator-range).

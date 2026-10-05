# Affine pointer checkpoints (2026-10-05)

The C++ `p-loop-steps` pass can retain a pointer induction variable whose
backedge advances through constant-offset GEPs. Its checkpoint stores an
integer byte offset. Each entry reconstructs the pointer from the same
argument-derived base; pointer bits are never serialized or loaded from the
checkpoint. Positive and negative strides and multiple pointer variables
are supported. The stock verifier still checks every resulting access.

Loaded bases, list walks, conditional pointer recurrences, borrowed pointer
snapshots and live source stack storage remain unsupported. The existing
single-loop, same-argument entry, 64-iteration and 64-byte restrictions
remain. No kernel change or verifier limit change is made.

## Measured cohort

All 1,031 roots are rebuilt against pinned `20261004-f696333e3` IR/BTF and
the frozen authority-cut recipe from [CLEANUP.md](CLEANUP.md). Only the loop
plugin changes. Both sets of 13 objects are byte-identical. Their paired
stock loads run in one four-vCPU KVM guest using the matching original image,
SHA-256 `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.

| Outcome | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 13 | 13 | 0 |
| Stock admitted | 5 | 5 | 0 |
| Extraction failures | 843 | 843 | 0 |
| Entry failures | 168 | 168 | 0 |
| Codegen failures | 7 | 7 | 0 |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

The stock-load test closes objects without publishing or executing them.
Its eight first failures are one missing `jiffies` extern, one readonly
per-CPU write and six GPL-restricted access/call failures. These frozen
objects also retain BTF load errors; none is repaired or hidden by the test.
All 26 verdicts and `F_GUEST_END` completed. This image's poweroff leaves
QEMU running; the host terminated it after the completed measurement, recorded
in `stock-host-exit.txt` rather than claiming a normal host exit.

This frozen comparison is distinct from M2's newer
`results/m2-unified-iterator-timestamp-20261005/report` checkpoint, which
reports **13 compiled / 6 stock loaded**, with composition unmeasured.
Different compiler/BTF recipes must not be treated as a regression pair.
This landing demonstrates **zero new admitted BusyBox functions and zero
BusyBox substitutions**.

Raw evidence: `results/p-loop-pointers-20261005/` contains
`canonical/{build.tsv,summary.json}`, `comparison.json`,
`object-comparison.json`, and `stock/{comparison.json,guest.log,guest-wire.log}`.
Only test/report orchestration uses Python; code production is LLVM C++.

## Ranked pointer-state inventory

An LLVM API inventory of 81 original cut roots previously excluded for
pointer state finds four with wholly affine pointer PHIs and one mixed case.
Paired native-entry builds of these five roots still add no checkpoint:

| Root | Pointer PHIs / affine | Strides (bytes) | Remaining barrier |
| --- | ---: | --- | --- |
| `copy_from_kernel_nofault` | 2 / 2 | +8, +8 | U's read scratch allocas; live task-derived pointer |
| `mprotect_folio_pte_batch` | 1 / 1 | +8 | Live stack storage |
| `override_release` | 1 / 1 | +1 | Live stack storage and retained asm (`{cx}` codegen failure) |
| `proc_pident_lookup` | 1 / 1 | +40 | Pointer return and pre-loop pointer-producing call |
| `lookup_constant` | 2 / 1 | +16 | Second, non-affine pointer PHI |

Four still compile in this native-entry diagnostic and `override_release`
still fails codegen. These are not additional cohort admissions. Inventory,
post-lifter blockers and paired logs are retained as `inventory.tsv`,
`post-lifter-{inventory.tsv,blockers.txt}` and `selected-{before,after}/`.

## Verification

**9,000 native differential cases pass**, including 3,000 new forward,
reverse and two-pointer copy cases. Each compares the entire source/destination
arrays and guards, chunk-boundary continuation counts, and the once-only
prelude/postlude with the original C. LLVM verification and direct BPF
emission pass. A loaded pointer base remains excluded. Raw `native.log`.

The fixed pointer fixture uses a masked byte-array index in its original C;
the compiler does not insert that bound. Four-vCPU KVM reuses the existing
Linux 7.1.8 step-scope image, SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The scalar unbounded-loop control rejects at 1,000,001 processed instructions.
Child / pointer parent admit at **723 / 1,207**. **32 parent calls / 124
entries**, with **124 nested child calls / 248 entries**, preserve all bytes,
both guards, final returns and CPU identity. Prelude, completion, binding
lease and stock statistics occur once per logical invocation. Raw
`kvm-final/{console.log,qemu-exit.txt}` and `kvm-final-driver.log` record guest
exit 0. This fixture supplies no BusyBox execution count.

Initial failures remain under `kvm-first/`, `kvm-seal/` and `kvm/`: a
conditional pointer recurrence was not transformed, and userspace guard
initialization was forbidden. The passing fixture initializes guards in BPF
once, preserving the map's userspace write restriction. No extra kernel/image
build or large image/IR copy under results was needed.

Next: preserve live stack objects and typed borrowed state across entries;
measure through R's matching full-signature entry. Remaining native stack and
CPU-operation requirements are in [SECTION-ORDER.md](SECTION-ORDER.md).

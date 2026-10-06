# Typed-entry retry for the BusyBox function set

On the 993 BusyBox-executed functions traced from the matching image, the
generic typed-entry retry raises stock-verifier admissions from **59 to 64
(+5)**. BPF compilation remains **215 (+0)**.

| Matching-image result | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing syscall-entry control | 215/993 | 59/993 |
| Control plus typed-entry retries | 215/993 | 64/993 |
| Change from this rule | 0 | +5 |

The control is `results/s-busybox-counter-fields-20261003/candidate-full/`.
Its 69 BPF objects whose first failure was `verifier_invalid_access` were
regenerated with two entry sections in each object. The original syscall
entry is tried first. If the stock verifier rejects it, the loader retries
the same extracted source body from a `fentry/<function>` entry, where BTF
supplies the original typed arguments. The retry set is selected from the
control coverage table, not from a list of specially handled functions.
Unselected control results are retained. All 69 retries compile to BPF; five
load, and none of the 59 control admissions is replaced or lost.

New admissions: `vruntime_eligible`, `can_vma_merge_left`,
`can_vma_merge_right`, `is_mergeable_anon_vma`, and
`tracefs_d_revalidate`. The remaining 64 retries still fail admission.
The typed argument entry removes synthetic null arguments as a source of
invalid pointer access. It does not change the extracted Linux body or the
stock verifier.

Both arms use the same 993-function selection, linked IR, and Linux 7.1.8
image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The compiler is Ubuntu Clang/LLVM 18.1.3. The retry uses the control's
machine lowering and the generic F entry and prune passes in this commit.
The 69 objects were loaded in a real KVM guest with four CPUs and 3 GiB RAM.
Its log ends with all 69 `F_CASE_END` records and `F_GUEST_END`; QEMU exited
0. Raw coverage, compiler logs, frozen recipe, selected names, and guest log
are under `results/r-dual-entry-20261003/invalid-access-69/` and its
`../driver/` directory. Generated assembly and disposable guest images were
removed after verification to conserve disk.

These are standalone admission probes. Fentry programs were loaded but not
attached, so this run does not establish composed BusyBox execution or
correct replacement behavior. Arena compat isolation does not establish
verification; the count above comes from the stock verifier's load result.

# U: keep pointer address spaces, 2026-10-11

| Rule | Functions newly admitted in WK | Differential test |
| --- | --- | --- |
| Preserve user/per-CPU qualifiers through BTF walks and untrusted global calls; classify original template aliases by their actual section | Pending WK; safety repair, no gain attributed | Canonical `__acpi_release_global_lock`: 4,096 sequential pairs and 32 four-CPU rounds (8,192 concurrent calls per arm), zero return/byte differences on the repaired image versus separate original Linux |

Kernel **`9ecbe412c`** is pushed before the parent gitlink.
The complete four-vCPU KVM matrix has **5 admits / 15 rejects**;
[all messages, including intermediate counterexamples](qualified-loads-20261011-verdicts.csv).
Production-image symbol controls add one admit / one reject.
An untrusted/trusted parent walk originally erased `MEM_USER`/`MEM_PERCPU`:
eight read/global-call negatives admitted, never executed. Preserving the walk
fixed reads, but four global-call negatives still admitted: `arg:untrusted`
accepted any value and the independent callee lost its address space. The new
call check rejects that mismatch. Ordinary-address probe-read contracts remain
unchanged; untrusted destinations still reject even with field authority.

A further never-executed counterexample admitted raw `runqueues` as ordinary
storage: the containing-area DATASEC omits original aliases. Generic vmlinux
symbol classification now also uses the actual `__per_cpu_start/end` range.
Raw template-to-global rejects at two processed instructions; stock CPU
selection followed by the same global read admits at seven. No storage moves,
new binding list, trust promotion, verifier limit or annotation is added.

The two canonical task-field qualifiers are absent in the GCC-built L1 BTF.
A [metadata-only fixture](../../tests/typed-kernel-memory/l1-qualified-fields-control.patch)
applied with `git apply --unidiff-zero`, restores `task_struct.robust_list: user` and `trc_reader_scp: percpu` solely for
the paired controls. The fixture is removed before the production replay and
landing. Initial canonical-stock global controls stopped at ambiguous
`task_struct` BTF lookup, not a tested qualifier rejection. The source contract
for qualified global arguments and missing native qualifiers remains open.

[Load runner](qualified-loads-20261011.py),
[differential runner](qualified-loads-differential-20261011.py),
[effect extract](qualified-loads-20261011-differential.csv),
[all phase/execution identities](qualified-loads-20261011-identities.csv).
The differential reuses earlier pipeline-produced canonical objects; it checks
valid ordinary-memory effects, not qualified-pointer writes or fault fidelity.
The added upstream selftests are **not run by their harness**; equivalent
symbol/global-call cases are actually checked in KVM. Source/configuration,
fixture and product diffs, build logs, ELF/binaries and compressed guest outputs
are retained in `results/u-qualified-loads-20261011/`. Every load phase is identified in the adjacent CSV. No canonical IR/BTF/image was copied. Annotations +0,
total 1; phase/ownership and core dynamic-per-CPU producers remain open.

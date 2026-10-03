# BusyBox checked entry state, 2026-10-03

The matching Clang 18.1.3 LTO image is
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Both runs used the same 1,021 traced function names, pass revision `04fe5fdc`,
import pairs `results/u-imports-final-20261001/pairs.tsv`, generated machine
table (SHA-256 `fe74b70c115e2d4723378484459b2580c72bbc6f1f091320445e11a5cc330f78`),
and KOperation IDs (SHA-256 `e8ef82b157e5a2b3988f08ad0d431e78a3d2f999472cfe6598475ea85fbe3bfc`).
The preflight and selected-ID files are byte-identical. The pinned 7.1.8
kernel loaded each candidate in a real four-vCPU, 3072 MiB KVM guest using
its stock verifier; all four guest logs end with `F_GUEST_END`.

| Entry state | BPF objects | Verifier admissions | Raw output |
| --- | ---: | ---: | --- |
| Unbound (`--checked-output-root 0`) | 130/1,021 | 20/1,021 | `results/r-busybox-root-paired-20261003/control/` |
| Checked map, 16 × 4096 bytes (new default) | 130/1,021 | 31/1,021 | `results/r-busybox-root-default-20261003/candidate/` |

Eleven functions gained admission: `entity_lag`, `set_normalized_timespec64`,
`calc_wheel_index`, `shmem_file_open`, `pcpu_block_update`, `is_valid_gup_args`,
`vm_stat_account`, `init_file`, `bprm_stack_limits`, `chacha_block_generic`,
and `fast_mix`. No function lost BPF code generation or admission.

These are synthetic load probes. The map values are zero-initialized compat
state, not bound Linux objects; admission does not establish source equivalence,
composed execution, or takeover. The arena gives isolation, not verification.

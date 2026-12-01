# Bounded diagnostic entry roots on the matching BusyBox set

The M2 runner now selects the generic entry-root compiler pass with a
4,096-byte checked array-map value for each eligible argument, up to 16
values. It also states the compiler options used by the measured set. The
pass binds only arguments whose direct accesses fit the map and whose
dereference is required on a returning path; the stock verifier checks the
emitted BPF. This is a synthetic load probe, not a live Linux-object binding.

The paired complete **1,021-function** comparison used Clang/LLVM 18.1.3,
the matching Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
and real four-vCPU KVM guests. The saved F, P, U, ABI, machine, splitter,
machine-table and KOperation-generator source snapshots are byte-identical
across arms. Both arms disable dead-data pruning to isolate entry binding.
The candidate used the committed entry-root pass at `2bcaf8a6`. The P source
snapshot is retained in both raw runs; it includes the P-workstream user-access
rule tested in its control. Both candidate guests reached `F_GUEST_END` and
QEMU exited zero.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Unbound entry control | 163 | 23 |
| Bounded diagnostic roots | 163 | 38 |
| **Change** | **0** | **+15** |

All 1,021 compilation outcomes match. Exactly 15 previous
`verifier_invalid_access` rows now pass; all 23 prior admissions remain.
The new admissions are `sighand_ctor`, `entity_lag`,
`set_normalized_timespec64`, `calc_wheel_index`, `shmem_file_open`,
`shmem_init_inode`, `pcpu_block_update`, `is_valid_gup_args`,
`vm_stat_account`, `init_file`, `bprm_stack_limits`, `find_submount`,
`init_once.15434`, `chacha_block_generic`, and `fast_mix`. A focused KVM run
of all 76 prior invalid-access rows gave the same 15 new admissions.

Raw control: `results/p-uaccess-20261003/candidate/`. Raw candidate and
focused run: `results/m2-busybox-root-20261003/{full,invalid76}/`.
The map values supply diagnostic compat state; they establish no native
object identity, aliasing or lifetime. These admissions are not composed
BusyBox execution or live replacement. Arena isolation is not verification.

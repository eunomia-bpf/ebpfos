# Operations-value capture after the identified omission

Native 2542 captured 36 operations-map identities in each of live and rollback
but requested zero values. These maps occur in no program.map_ids list, the
old collector's only source of map-read requests. The retained map metadata,
same-boot BTF and operations.tsv associate 186 prepared methods with actual
loaded IDs; they do not contain the missing value bytes.

Source 1afb837ecb fixes the capture path: ordinary map dumps are preserved;
operations maps are selected from the already collected map inventory and
read once at key 0 through the normal bpftool lookup API. Index entries retain
return codes and stderr. Lookup returns kernel-selected program IDs in the
user-facing value, not native callback addresses. The ordinary temporary
map FDs acquired by reads can affect observed reference counts. No admission,
loading or publication condition is added.

Run the original Native 2528 command with a new run name and the corrected
collector. The exact command is in operations-values-plan.json. It keeps
Native 2470, release repair 2294, map_create package, 2 GiB/four CPUs,
host CPUs 0–3, eleven 30-second segments, ten updates and the same real
nginx/Redis/PostgreSQL/libbpf-build and callback workloads. Existing stock
trace/journal observations remain enabled. No compiler, kernel, image,
Native or tool rebuild is requested. This is an untimed diagnostic for the
newly collected values; previous cohorts and performance rows remain as
recorded. It does not retry an old failure to obtain a passing result.

The CLI dry run returns 0, including BusyBox syntax validation of the
13,723-byte generated launch. All 1,697 package file references are present.
The offline capture integration control verifies the missing-map case,
overlapping operations/program map IDs, ordinary map preservation and index
records with synthetic inputs; it does not supply runtime method values.

Retain all actual lookup files and index rows. Decode fields through that
boot's BTF and join by original variable, field and exact object/program
load identity. Preserve unavailable, failed or partial reads rather than
invent values from the prepared plan. In particular, determine whether the
actual ext4_sops.alloc_inode value names that boot's loaded alloc root; the
old run's map 80/program 164 IDs are not constants for the new boot. Report
both phases, errors, application status and ended worker CC/LD/AR. These
value reads do not prove the worker-entry tables pointer identity, every
object lease, per-request composition handoff or physical reclamation.

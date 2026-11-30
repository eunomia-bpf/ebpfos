# W1 partial source projection through the component producer (RQ2)

Job1411/trial1795545915562386036 returns0 at18:47:09 UTC. It runs the
existing release_units/source_proposal path with four TU workers against
c642. This is an actual component Source trial,not a patch-only preview.
The original tree,image,Native and compiler remain shared and unchanged.
Nine selected C frontend attempts run for the candidate only; image
CC/LD/AR0/0/0,guest0,publication0.

|Original image function roots|Result|
|---|---:|
|Total selected|540|
|Compiled retained unit products|328|
|Producer error in three TUs|204|
|Selected source function absent from extraction|8|

Functions.csv retains every root/status/product or exact missing path.
Source errors cover libfs88,shmem87 and overlay readdir29 original roots.
Libfs calls d_add after its declaration was removed by another projected
stage; shmem calls undeclared d_duplicate; overlay readdir calls undeclared
d_alloc_trylock. Their actual Clang errors,commands and make exits remain
in raw/. These are consequences of the incomplete patch prefix,not stock
verifier refusals and not an observed kernel bug.

The eight missing extraction names are prepend,prepend_name,__d_add,
__d_lookup_rcu_op_compare,d_add,path_check_mount,set_root.16514 and
__initstub__kmod_fsnotify__393_728_fsnotify_init1. These include removed,
inlined and renamed/generated definitions; no baseline body is silently
substituted for a missing candidate. The compiler results alone do not
establish an equivalent new root for each original name.

Job1410 applied46 of110 patches with64 exact context gaps,so this trial
explicitly uses an incomplete proposal overlay. Only its first comment
change is a complete patch prefix. The328 unit outputs are not328 verified
programs,components or successful publications. Full W1 composition,
new layout compatibility,shared-directory locking contracts and runtime
comparison remain open. Correct production needs a coherent branch/ported
proposal for the missing VFS/dcache preparation plus the recorded shared
layout/invariant obligations; suppressing these diagnostics would not do it.

Patch-projection-inputs.zip retains every patch attempt and the flat changed
file inputs. Result/selection/unit index and all frontend/make diagnostics
are retained here; regenerable compiled products remain at the actual
shared tree's raw/w1-parallel-directory-20261124/stage-110/producer paths.
No raw file is deleted. The result is a bounded Source feasibility finding,
with exact cause per missing row. Functional Native/AOT retirement runs
continue alongside1400; case3 and item26 timing remain separate and quiet.

Nested TU diagnostic files are retained using their actual per-file paths,including notification,overlay and security directories. This completes the diagnostic copy without a new compiler run or changed root verdict.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.

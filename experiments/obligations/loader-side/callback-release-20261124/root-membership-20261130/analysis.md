# Per-root stored-callback membership

RQ2/RQ4/RQ5, original todo 1. This host read joins the retained Native 2470
source-use records with per-root JIT/BTF exports from Native 2520 and AOT 2523.
The shared module has 478 definitions and serves 14 entry targets. Its module
inventory alone does not state the functions present in any one loaded root.

The reader preserves original serial metadata and physical line numbers,
including any suffix after the first JSON value. Function names use the
producer's reversible `__wk_btf_` hex spelling. Each source instruction's
containing-function name is matched against the exported names for that root;
its callback name is looked up separately. Inputs are retained and hashed.
This is a membership join, not a disassembly check or an executed-store witness.
For AOT, Native 2470 supplies the reference source edges; equal names do not
establish equal source bodies or instructions between the two packages.

The finite result retains all instruction non-callee uses in module 609,
all functions exported for the two captured roots, and their live/rollback
comparison. Other 840 roots have no per-root function export in these two runs.
An absent name join is not proof that a path or callback was eliminated.
Stored pointers through aliases, copies, native API internals and concrete
objects still require their own evidence. Existing application outcomes,
the Native 2520 OOM, and the three private release-worker observations per
image remain unchanged. Published graphs remain retained; this read measures
neither physical reclamation nor an object lease or deferred-work completion.

Run from the repository with `PYTHONPATH=. python3` followed by this directory's
`read.py`; `--dry-run` resolves the eight retained inputs. It starts no guest and
performs zero CC, LD or AR steps. Paper, design and frozen settings stay as-is.

## Retained-input result

The dry run resolves eight inputs and the host read exits 0. There are eight
root/moment snapshots and 328 function rows across the two images:

| Root | Native live / rollback rows | AOT live / rollback rows | Reference source-name joins per snapshot |
|---|---:|---:|---:|
| ext4_alloc_inode | 56 / 56 | 56 / 56 | 3 |
| ext4_destroy_inode | 26 / 26 | 26 / 26 | 0 |

For each root and image, all exported rows are identical between live and
rollback, including program/BTF/type IDs, addresses, lengths and kernel
symbols. Program 164 is alloc and 162 is destroy in each separate boot;
equal numeric IDs across boots do not identify the same object. Both roots
are published and observed present in the rollback retention inventory,
with an empty candidate userspace PID list. The metadata reports zero
errors and zero missing kernel symbols.

[archive-comparisons.csv](archive-comparisons.csv) cross-checks all eight
serial records against the original guest archive's function metadata.
Separately rebuilding the rows from raw program-info address/length arrays,
func_info type IDs and the archived BTF dump matches all eight records.
These are inventory observations, not execution witnesses.

Native IR module 609 (retained logical input `ir/647.bc`) contains 524
non-callee first uses: 46 are instructions with a containing function
(24 stores, 21 call arguments, one select); the other 478 are constants.
All 46 instruction records remain in
[module-transports.csv](module-transports.csv). Three instruction name
joins have both the containing function and callback in the alloc export:

| Source occurrence | Callback | Containing function |
|---|---|---|
| Store | ext4_end_io_rsv_work | ext4_alloc_inode |
| Store | wake_bit_function | out_of_line_wait_on_bit_lock |
| Call argument | bit_wait_io | jbd2_journal_update_sb_errno |

The same membership joins occur at both captured moments in both images,
giving 12 rows in [source-transport-name-joins.csv](source-transport-name-joins.csv).
For destroy there are zero exact joins against this reference. This does
not establish the absence of other transports, including transformations
that inline or rename a source function. Nor does the 56-row alloc export
mean all 478 shared-module definitions form its loaded graph. AOT's equal
exported names do not compare its separate IR or validate Native ABI details.

The three identities identify concrete follow-up obligations: the inode's
persistent work callback and the wait paths' callback transport. They do not
give an object acquisition/drain journal, show that a particular store
executed, or establish which deferred callback inherits which composition.
The 800 retained published programs and physical-reclamation uncertainty
from the existing runs remain as reported. No guest is replayed.

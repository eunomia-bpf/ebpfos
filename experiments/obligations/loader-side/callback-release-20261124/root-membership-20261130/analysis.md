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

The finite result will retain all instruction transport edges in module 609,
all functions exported for the two captured roots, and their live/rollback
comparison. Other 840 roots have no per-root function export in these two runs.
An absent name join is not proof that a path or callback was eliminated.
Stored pointers through aliases, copies, native API internals and concrete
objects still require their own evidence. Existing application outcomes,
the Native 2520 OOM, and the three private release-worker observations per
image remain unchanged. Published graphs remain retained; this read measures
neither physical reclamation nor an object lease or deferred-work completion.

Run from the repository with `PYTHONPATH=. python3` followed by this directory's
`read.py`; `--dry-run` resolves the six retained inputs. It starts no guest and
performs zero CC, LD or AR steps. Paper, design and frozen settings stay as-is.

# The complete modified Linux C file supplies the live replacement

Clang18.1.3 compiles the original3,353-line and revised3,365-line mm/vma.c
with the retained native build's configured headers and normal optimization
flags. Each translation unit emits50 source definitions; only
is_mergeable_anon_vma is selected. The existing generic C++ storage,
instruction, read, ABI and nullable-use passes emit both replacements.
There is no policy insertion into retained IR. [Recipe](../source_compile.py),
[preparation](source-preparation.csv), [existing agent proposal](single-user-merge.patch).

The policy still defers a populated shared merge only for mm_users==1,
map_count<128 and more than16 remaining mapping slots. This is ordinary
memory code without an extension hook; it is the previous proposal compiled
from the whole C file, not a newly invented optimization. The other271
objects remain fixed. Stable retained-record batches measure3721→1410ns / 2157→992ns
per transaction, reductions of62.1% / 54.0%. Each version has three batches per
ordinary guest. [Benefit](source-benefit.csv), [events](source-events.csv).
The same PID, arena, data and sequence survive updates, fork/COW snapshots
and native rollback. Six successful KVM guests complete192 fixed jobs,
6,979,626 transactions and714 snapshots; all arenas are released.

Closed tables retain3 original/5 revised VMAs including guards. Batch timing
includes validation and16 snapshots, excludes deliberate update waits and
allocation/teardown. This remains a synthetic table. mm_users is a snapshot,
not an ownership/lifetime proof. The earlier late-limit fragmentation/ENOMEM
failure after code rollback remains. Native changed-policy comparison, broad
application benefit and general state recovery remain open. Whole-image LTO
compilation and admission of the other49 definitions are not established.

Both full-file compiles retain43 ignored-attribute warnings from existing
lock-guard declarations. Exact headers/configuration, full IR, commands and
warnings are archived. The focused recipe emits a different code shape from
the earlier retained-IR recipe; their per-call results are not interchangeable.
Raw: `results/ev-eval-20261016-16/`. The borrowed Linux7.1.8 #6 image, four vCPUs/2GiB and actual TSC readbacks are retained. This is partial native Linux with the inherited2,048-subprogram cap, versus upstream256, and unchanged million-instruction limit.

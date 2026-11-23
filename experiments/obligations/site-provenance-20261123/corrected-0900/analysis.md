# Retained site findings and incomplete captures

Question: which legitimate-version findings reflect changed premises, which
reflect matching limits, and why did the real-fix log15 population stop?

Setup: retained phobos jobs2182--2184, frozen c6426300d8 Native/AOT images,
6144MiB,4vCPU,4 requested load workers,60CPU seconds and16MiB logs. Read-only
reporting uses the delivered objects, exact buffers, BTF, origins and logs.
No producer, compilation, image change or admission integration occurs.

The original28 reports are preserved. Corrected reports list12accepted,
11rejected and5open, from10/11/7 originally. Original self-pairs are separate
from replacements: originals10/2/2 across14 comparisons; changed2/9/3
across14. Both cap_mmap_addr replacements now accept: their emitted bodies
eliminate the sensitive operations, so unknown aliases in eliminated original
sites are irrelevant to inheritance. This is conditional on the recorded
case1 scope promise, not an independent policy-equivalence proof.

All18 originally rejected/open comparisons appear in
legitimate/finding_causes.csv, with each stock PC/source/rule or checker
contract, remaining missing evidence and the corrected verdict.

| Version/cause | Images | Result | Site and explanation |
|---|---:|---|---|
| M10 alloc_pid |2|stock rejection|PC3, pid.c177: ns is mem_or_null at ns->level; the original table already states the namespace premise. The missing original trace also leaves field-write correspondence open. |
| M10 filemap_get_entry |2|changed premise|PC39, mm/filemap.c1892: annotated xas_reload comparison precedes reference attempt45. It violates acquire-before-reload/inline-xarray-confirmation; an explicit alternative protocol contract and witness are required. |
| M10 inet_hash_connect |2|open|C/D sites10/18/24 inline the original out-of-line inet_init_ehash_secret's once/random helpers; sites30/37/44 have unresolved nested BTF arguments. Caller-only BTF omits inet_sock. Original provider bytecode/log and container-view correspondence are missing. |
| M10 loop_add |2|stock rejection|PC130, loop.c2062: gendisk is untrusted_ptr_or_null after the IS_ERR path; the original callee's valid-pointer-or-ERR_PTR domain is outside the stock result model. |
| case1 cap_mmap_addr |2|accepted|Effect-free specialization; removed original aliases were a matching limit, now fixed. |
| case1 sk_alloc Native |1|stock rejection|Prevalidation recursive-call diagnostic, __sprint_symbol to vsnprintf; this is a package call-graph refusal, not an emitted relaxation-site mismatch. |
| case1 sk_alloc AOT |1|open|Direct diagnostic absent and ordinary control budget_exceeded; the inlined/call-graph body proof is unrecorded. |
| original alloc_pid |2|open|Direct diagnostic absent; AOT ordinary control budget_exceeded. No successful original proof is inferred. |
| original map_create |2|stock rejection|PC357, cookie.h32: unbounded arithmetic with percpu_ptr_or_null. This original self-pair retains its stock failure. |
| repaired map_create |2|stock rejection|PC3, bpf.h3120: attr is mem_or_null. The source table's non-NULL attr premise does not change the frozen kernel's verdict. |

The nine stock refusals are distinct from the two source-protocol findings.
They are not evidence of nine newly discovered source bugs. A report names
the explicit contract update a changed site/write/protocol would require;
the report grants no exception. The filemap finding is a real change already
present in the retained agent base. The inet opens remain correspondence
limits; a provider record is requested instead of assigning an arbitrary
inlining grant.

Matching fixes also retain the entire normalized numeric listing pastPC99,
atomic64, signed moves, relative calls, CALLX's immediate register encoding
and explicit r11--r15 copies. Extended entry values stay unknown. The frozen
disassembler is the encoding reference. A missing original direct-write
inventory now keeps field authority open instead of inventing a new write.

The case2 regression preserves two accepted originals and ten rejected
changed comparisons, including the initialized actual stack reads in the
package named uninit-slot. Its protocol finding remains distinct from an
uninitialized-read catch. The published2188 original-self population remains
2098accepted. Its reader is unchanged; a fresh host replay on the retained
phobos ELF/BTF is requested as a further regression, with no guest replay.

## Termination evidence

The retained serial compatibility payload contains the complete gzip tar
archive. Reading that payload recovers kernel.log and partial .loads-*.csv,
which the first transport omitted as separate files. Real-fix kernel.log
records seven direct-proof Python-child OOM kills and the Python tracer's
OOM kill: eight total. Unreclaimable slab reaches1,485,919 pages, about5.67GiB
of the6144MiB guest. Exporter137 is an exit status, not a count of functions.
The legitimate Native archive independently records OOM kills too. Full
recovered logs and worker receipts are preserved under retained-termination/.

| Real-fix evidence population | Verified | Refused | Infrastructure | Incomplete/missing | Total |
|---|---:|---:|---:|---:|---:|
| Direct log15 rows |4|1|16|147|168|
| Recovered ordinary worker completion receipts |4|14|2|148|168|

The ordinary and direct populations overlap; they must not be added. Two
eventfs_create_dir ordinary loads return-22 with no direct root syscall.
Within the147 incomplete direct rows,145 objects have no ordinary load-begin
marker and those two have completed ordinary error receipts. The21 copied
buffers, seven killed direct proofs and uncompleted remainder stay explicit.
Outer queue success and a guest-completion marker do not imply completion
of the inner loader.

## Fixed-line note observations

The reader retains notes even when verification ends in a refusal. Actual
executed PCs/source positions are separate from the static listing. A
bounded prefix comparison is allowed when both halves reach corresponding
fixed lines; it reports observed_prefix and keeps unfinished coverage
separate. A's first-use emitter and bug causality remain separate limits.

Current106 TU-variant delta rows cover103 requested pairs:82 lack one or both
normalized bodies,22 lack the new-version record, and2 lack mapped projected
fixed-line reach (__sched_fork and get_data). These categories count variant
rows; all103 requested pairs remain open for fixed-line deltas. This does not
establish zero Linux bugs or zero changes in assumptions. The historical fix
and parent Git objects are now present in the existing kernel Git store;
no checkout, source copy, image or kernel version was created. Current-
admission compiled line numbers differ from those historical source lines,
and their BTF text is often empty. Actual projection.json/source revision,
direction and applied hunk offsets are requested from the retained records.

The fixed __sched_fork variant's direct store to sched_entity.rel_deadline
does expand the original field-write set. It has an explicit field-authority
contract finding, alongside the independent missing fixed-line note join.
This is a changed write premise, not a detected scheduling-logic defect.

Focused controls pass118/118 in the existing pytest item. Each reporting
worker and make-n has CC/LD/AR0/0/0. build-evidence.json identifies actual
tested commits, jobs and raw paths. The original captures and intermediate
reports stay intact. The outstanding source/provider/self records are named
in ../review-next-handoff.md. Paper counts wait for that final correspondence
step as requested by the coordinator; todo19 remains open.

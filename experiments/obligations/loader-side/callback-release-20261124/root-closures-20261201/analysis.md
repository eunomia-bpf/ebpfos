# Per-entry relocation closures from retained Native objects

RQ2/RQ4/RQ5, todo 1. A source module's function inventory and the prepared
transaction's member list are larger than an individual loaded program.
For the retained Native 2470 objects used by application run 2528, both
ext4_alloc_inode and ext4_destroy_inode have 456 prepared members and 478
ELF function symbols. Their captured program-info/BTF exports contain
56 and 26 functions respectively. The transaction lists
ext4_end_io_rsv_work under both entries; the destroy capture has no such
function. A transaction member copy is therefore not a per-program JIT
membership observation.

The local producer of that list is `runtime/link/image.py:535`, which
writes entry member names to functions.tsv. `runtime/link/image_tiers.h:113`
computes the member tier from the manifest tier. The existing 2300 verified
function labels remain retained alongside the separately recorded actual
trusted program loads. This read changes neither field nor its historical
value, and does not use those labels as actual loaded-function counts.

Read the emitted BPF ELF's local calls and function-address relocations,
starting separately at each entry. `kernel/tools/lib/bpf/libbpf.c:6887`
describes the local-call and pseudo-function relocation equations and
recursive subprogram append. The report uses those explicit references,
including references to entry functions in other code sections. External
native/helper calls and data-map references do not add a local subprogram.
Unresolved local positions, missing BTF IDs and input errors stay in the
report. No loader or admission decision calls this script.

The two-entry real-input pilot passes a CLI dry run and returns 0:

| Root / Native 2528 program | Prepared members | ELF function symbols | Relocation closure | Captured BTF functions | Stack-depth entries |
|---|---:|---:|---:|---:|---:|
| ext4_alloc_inode / 164 | 456 | 478 | 56 | 56 | 56 |
| ext4_destroy_inode / 162 | 456 | 478 | 26 | 26 | 26 |

Every predicted type-ID set equals the corresponding captured set at both
live and rollback: four snapshots, zero missing or extra type IDs. Identity
comparison uses the original ELF BTF.ext function type IDs within each
object, rather than normalized printed names. Initial name comparisons
exposed one alloc and two destroy clone-name differences; the captured
type IDs resolve them exactly. The diagnostic remains in inspection-notes.
An initial optional inspection helper also encounters an absent default
bpftool; the actual reader uses the existing direct BTF.ext parser and
invokes no bpftool or build. Both initial inspection outcomes remain noted.

The pilot retains all reachable nodes/reference edges, original object
hashes, load identity/tier/publication, source-member names and exact stack
depth strings. It has zero reference diagnostics, missing type IDs or
disagreeing duplicate load records. Original transaction and capture hashes
are in inputs.json. No guest or compiler runs; CC/LD/AR steps are zero.

The full host-only read applies the same method to all 842 retained
Native entries, after its CLI dry run, with four workers and the existing
12 GiB address-space bound. Compare each root's static count with its
retained load log's stack-depth entries. Compare type IDs only where the
original actual function capture exists. Capture coverage remains the
two selected roots, rather than becoming an 842-root runtime inventory.
The [completed job 2539 result](full-2539/analysis.md) records all 842
count comparisons matching, 15,986 predicted function occurrences and
119,411 prepared member occurrences. It separately joins the source
transport sites to local per-entry membership, preserving declarations,
null publication and all limits of static predictions.

This is explicit ELF reference reachability with selected actual metadata
comparisons. It does not establish executed calls/stores, body-byte
equivalence, indirect memory targets, API contracts, object leases, callback
composition inheritance or physical reclamation. Original retention,
application/OOM/partial-capture results, images, settings and paper remain
unchanged. The completed full result retains the original four actual
identity snapshots; it does not create additional runtime captures.

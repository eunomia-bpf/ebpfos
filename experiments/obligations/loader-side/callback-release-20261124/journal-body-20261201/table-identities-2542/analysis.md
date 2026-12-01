# Operations-map identities and the missing value reads

The retained Native 2542 data identifies the 36 operations maps and the
prepared assignments for 186 table methods. The method values themselves
were not requested by the old collector. The collector now reads those
values with one key-0 lookup per operations map; no new guest was run here.
All work in this report is host-side, with CC/LD/AR 0/0/0.

| Retained observation | Live | Rollback |
|---|---:|---:|
| Operations-map metadata records | 36 | 36 |
| IDs equal to controller's selected map set | 36 | 36 |
| Operations maps in any program's map_ids | 0 | 0 |
| Recorded operations-map value read requests | 0 | 0 |
| Captured operations-map value files | 0 | 0 |
| Reads selected by the corrected collector | 36 | 36 |

`table-identities.csv` contains 72 actual metadata records for 36 distinct
IDs. Each original_variable_btf_id resolves to the named VAR; its resolved
structure type matches operations_type_id and its size matches bytes_value.
Type, size and prepared-method join disagreements are zero. This uses the
original variable's identity rather than an ELF map marker or a truncated
map name.

The live begin/end link snapshots independently expose entry link 7 with
the same ordered 36 operations IDs and the same ordered 614 text-program
members as the controller. The matching link is absent from the rollback
begin/end lists. These are link-interface observations at their recorded
times, not a read of the later worker's tables pointer or an atomic snapshot
of all owners.

The existing operations.tsv has 186 method assignments. Joining its exact
(object, program) keys to the final actual load receipt yields 186 distinct
loaded IDs, all published. Only 130 function spellings are distinct, so a
name-only join would lose identity. Each named BTF member is a function
pointer. `prepared-methods.csv` labels these assignments as prepared and
leaves observed_lookup_program_id empty.

The concrete RSV owner route is:

| Map | Original VAR | Field | Field offset | Prepared loaded program |
|---|---|---|---:|---:|
| 80 | ext4_sops | alloc_inode | 0 bytes | ext4_alloc_inode, ID 164 |

This relates observed map identity to the prepared assignment. It does not
assert that a retained value read returned 164; that read is absent. The
worker-entry snapshot's 614 text-program array still excludes this program.
The 36-map/186-program internal reference graph and inode callback lease
remain unobserved.

The original archive also contains the running guest's raw vmlinux BTF:
`capture/.../1-1/btf/vmlinux.gz`. Its decompressed 4,778,162 bytes are identical
to the restored Native ELF's .BTF section, SHA-256
6790c287d0267768d1f4310c15542c55c0dba8d5e26bfe28e9a12f16e0d87110.
The saved Native2540 JSON supplies decoded types for that same section.
This directly corroborates the running kernel's type metadata, including
the aux/task field offsets previously sourced from frozen-image BTF. It
does not establish whole running-ELF identity, function-body identity or a
complete recursive ABI proof. The original BTF bytes and input hashes are
retained alongside the metadata.

The source explains the old coverage gap: it selected map reads solely from
program.map_ids, whereas these operations maps hold methods without appearing
in those program map lists. Kernel operations update retains each selected
program and writes its program ID into the user-facing value at the method
offset. Lookup key 0 returns that representation. The corrected
loader_map_capture_jobs preserves ordinary map dumps, selects operations
maps from the existing map inventory, and records one single-key lookup in
operations/ID.json. It does not enumerate operations keys, load or publish
anything, change map contents or change acceptance conditions. Like the
existing reads, bpftool acquires temporary map FDs while observing them;
those references can affect an observed reference count. Errors remain
ordinary capture-index records.

A synthetic integration control runs the actual guest capture function with
mocked proc/bpftool observations. It preserves the ordinary map read, captures
an operations map absent from program.map_ids, reads an overlapping operations
map once, and records both lookup results in capture-index.csv. No external
command or guest runs in that control. Empty input and command-planning
controls also pass. Synthetic values are not substituted for the missing
Native 2542 values.

`processing.json` records the dry run and host read. The link supplement was
derived from already saved JSON after the first archive pass; the reader now
includes it for reproduction. The new collector was not used by job 2542.
No old archive, measurement, image, kernel, compiler, verifier, JIT, policy,
paper or design file changed. Existing source evidence and actual observations
remain separate; per-request origin capture, callback context handoff and
final object release remain unimplemented.

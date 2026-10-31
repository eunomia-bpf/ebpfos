# Original ext4 Source through its real file-operations holder

Question: can the unchanged Linux ext4 seek body run through its existing
operations-table field in a selected container, while a Native peer shares the
same open file and rollback restores the original method?

Setup: Linux 7.1.8, the retained LINK configuration and Clang/LLVM 18.1.3.
The saved Kbuild command emits `fs/ext4/file.c` as LLVM IR. The existing reader
finds `ext4_file_operations` as the per-view holder of `ext4_llseek`. The shared
component extractor, x86 lowering, Native storage binder, compiler driver and
packager emit the Source object. No Linux body is edited. The normal seek,
iomap and locking helpers remain declared Native boundaries.

The existing L9 fixture gains diagnostic observations of the real file's seek
method and the Native text mapping. It neither adopts the file nor changes its
owner's dispatch. The controller opens a regular file on real ext4 before
publication. Selected and Native contexts use the same inherited handle with
separate cgroups and mount, UTS and network namespaces. They use ordinary Linux
seek syscalls, including data/hole, relative/end and invalid-offset cases.

The selected handle's method address matches the loaded JIT export in Linux's
symbol table. Its Native peer sees the original `ext4_llseek` address. The file,
inode and operations-table virtual identities stay the same; the Native seek
function's physical text page also stays shared. No fentry observer, call counter,
callback wrapper, source capture or owner handoff is inserted. This is a focused
execution/dispatch control, not a whole-kernel instruction-parity proof.

| Focused control | Result | Raw evidence |
|---|---|---|
| Saved frontend, holder discovery and shared Source compiler | Prepared through the existing pipeline | `results/autobind-l9/linux-ext4-intake` |
| BTF fields, private caller paths and table-only image packaging | Pass | `results/autobind-l9/linux-ext4-intake/passed-unit.log` |
| Ordinary verifier | Rejects missing Native memory contracts; raw failure retained | `results/autobind-l9/linux-ext4-passed-kvm/source_seek/seek-image.json.gz` |
| Actual regular-file seek through the selected holder | Trusted eBPF method selected; syscall results agree with Native | `results/autobind-l9/linux-ext4-passed-kvm/source_seek` |
| Independent Native namespace/cgroup peer | Same file and inode; original Native method | Same guest |
| Native text mapping and stored table identity | Stay shared and stable respectively | Same guest |
| Rule removal and re-entry into the selected group | Original Native method and results restored | Same guest |
| Existing Native object, socket, scheduler and work/timer controls | Regression passes | `results/autobind-l9/linux-ext4-passed-kvm/native` |

The verifier requests complete memory contracts for the real Native seek and
locking helpers. The existing image loader records that rejection, then loads
the emitted Source in the trusted tier. It does not keep this body Native or
claim static verification. The selected pointer identifies the compiled Source
export itself, rather than the load-only ABI root. Ordinary VFS dispatch still
uses the existing indirect method call. Publication changes readonly table data;
there is no Native text replacement or entry reservation.

The first passing guest is retained separately under
`results/autobind-l9/linux-ext4-first-kvm`. The final guest adds independent
namespaces and the Native-text mapping observation. The Native control also
exercises the fixture's existing deferred-work behavior with its updated shared
header. The build retains the existing missing-prototype warnings separately;
strict userspace controller compilation passes.

Limits: this is the regular-file holder from the supplied `file.c` input.
`ext4_dir_llseek` in `fs/ext4/dir.c` also calls this helper; that source unit is
not in this control. This is not complete cross-unit holder republication or a
whole-image replacement claim. Directory paths, actual Source socket/scheduler
acceptance, mutable fields, preinitialized deferred origin, complete graph
reclamation and existing paging limits remain open. No coverage, census,
performance, full-suite or backend instruction-parity measurement was run.

Conclusion: original Linux ext4 Source executes through the automatically
discovered real regular-file holder under a per-view rule, with a Native peer,
shared handle, shared Native text and rollback. L9 remains in progress before L5;
complete caller inclusion remains a generic intake task.

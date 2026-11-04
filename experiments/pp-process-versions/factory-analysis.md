# Bind mapping policies when their file is constructed, 2026-10-16

The diagnostic regular-file constructor now captures the selected immutable
RT view once. Linux's original mmap preparation still runs; the file supplies
its own mapping operations before the VMA is published. Applications using this
file need no post-mmap binding ioctl. The ordinary `__split_vma` caller reaches
the bound verified function directly through its existing operations slot.

Separate four-vCPU/2 GiB native and compiled KVM guests pass at
`results/pp-factory-20261016-03/`. Two UID/GID-1000 BusyBox process groups,
without capabilities, use memory-policy versions 1/2, then select 2/1.
Every file and mapping has the same backing inode/page cache; only its policy
operations differ. [Identities](../../archive/experiments/pp-process-versions/factory-data/factory-identities.csv),
[objects](../../archive/experiments/pp-process-versions/factory-data/factory-objects.csv), [barriers](../../archive/experiments/pp-process-versions/factory-data/factory-coexistence.csv).

| Mapping family, in each group | Version used |
|---|---|
| Initial file, initial mappings | Original selection |
| Same file, mapped after process selection changes | File's original selection |
| New file created after selection changes | New selection |
| New file copied from the other process group by pidfd | Sender file's selection |

All 32 ranges created by mmap acquire their operations during mmap, without application
attachment. Across four observation phases, all 96 real split requests, 48
shared-alias checks and 48 private-COW checks pass per guest. The last phase
runs only in fork children after their parents unmap every VMA and every
selector and policy-file descriptor has closed. Linux's existing `vm_file`
references keep both operation tables and entire verified graphs alive.
The three compiled policy/shared program IDs remain present at the file-and-VMA,
VMA-only and forked-VMA barriers, then all retire after child exit.
[Decisions](../../archive/experiments/pp-process-versions/factory-data/factory-checks.csv), [children](../../archive/experiments/pp-process-versions/factory-data/factory-children.csv),
[leases](../../archive/experiments/pp-process-versions/factory-data/factory-lifetimes.csv), [totals](../../archive/experiments/pp-process-versions/factory-data/factory-outcomes.csv).

The constructor preserves the actual inode, path, page cache, access flags and
original non-mmap file operations. Each worker refuses missing/unrelated views,
an invalid source descriptor and an unsupported file class without leaking a
descriptor. A read-only source produces a read-only file: writes fail EBADF and
shared writable mmap fails EACCES, while read-only mmap reads the original data.
Each group's unmodified BusyBox `dd` also reads 4096 matching bytes through an
inherited peer file. [Permissions](../../archive/experiments/pp-process-versions/factory-data/factory-controls.csv),
[BusyBox](../../archive/experiments/pp-process-versions/factory-data/factory-busybox.csv).

Callback-plus-loop cell medians span 2.139–3.789 ns compiled versus 3.057–5.391 ns
native. One of 96 compiled medians exceeds its native counterpart; these
shared-host observations establish no general speedup. Each cell retains its
loaded program ID and has 16 windows of 1024 calls; 1,572,864 timed calls per guest.
Maximum window averages are 89.904 ns compiled/521.150 ns native. Construction,
lookup, locks and descriptor transfer are outside the timer. These are neither
syscall costs nor individual-call tails. Fresh split boundaries have the same
shared flag/address residue as the timed input.
[Costs](../../archive/experiments/pp-process-versions/factory-data/factory-costs.csv), [samples](../../archive/experiments/pp-process-versions/factory-data/factory-samples.csv).

Allowance and field-policy graphs verify at 8/18 processed instructions; the
unchanged private scheduler graph at 14, all with two functions. The scheduler
export is retained, not called through these private views. All 272 shared RT
bindings (230 scheduler) restore; 2,062 entry-byte checks pass and 41 complete
compiled BusyBox blocks match native. The earlier field/fork workloads pass too.
The 60-byte ordinary caller prefix is unchanged: zero added per-call selection
instructions. [Graphs](../../archive/experiments/pp-process-versions/factory-data/factory-programs.csv),
[shared runtime](../../archive/experiments/pp-process-versions/factory-data/shared-runtime.csv), [caller](../../archive/experiments/pp-process-versions/factory-data/call-path.csv).

The focused image at `results/pp-factory-image-20261016-04/` appends the new
diagnostic owner to the retained native aggregate. All 74,648 original BTF records
survive in the seed; final linking changes four DATASEC locations and no original
non-DATASEC record. All 272 shared BPF objects and write tables remain identical;
11 bitcode files and every native entry address change during rebasing. This
re-emits the prepared ready set while reusing the retained Linux aggregate;
there is no whole-image batch. No kernel-submodule, verifier, JIT or budget change. Tools:
Clang/LLVM 18.1.3 (native owner/BPF), GCC 13.3 (worker), QEMU 8.2.2 and retained
Linux 7.1.8 #6. Raw output keeps sources, commands, binaries and verifier logs.
`factory_report.py` reproduces 18 tables.
[Image types](../../archive/experiments/pp-process-versions/factory-data/image-types.csv), [rebase](../../archive/experiments/pp-process-versions/factory-data/rebase.csv),
[reuse](../../archive/experiments/pp-process-versions/factory-data/reuse.csv), [attempts](../../archive/experiments/pp-process-versions/factory-data/attempts.csv).

The first image/pair (`results/pp-factory-image-20261016-01/`,
`results/pp-factory-20261016-01/`) also passes. Review removes an unused reserved-field
refusal before the final build. Refresh02 stops at a pre-existing linker-output
directory, before producing an image or running KVM. Refresh03 links but reuses
an old initcall selector: line486 instead of the rebuilt object's line485. Its
native guest (`results/pp-factory-20261016-02/`) stops at preparation return4,
before any PP workload; its compiled arm is unexecuted. ELF extraction places
the PP initcall outside the initialization range. The final refresh regenerates
Linux's selector from the rebuilt archive; the identical owner object then has
its initcall inside that range and both guests pass. Old copied outputs in the
stopped refresh remain labelled as base inputs, not new images.
[Initialization repair](../../archive/experiments/pp-process-versions/factory-data/initcall-binding.csv), [all attempts](../../archive/experiments/pp-process-versions/factory-data/attempts.csv).

This removes per-mapping attachment for files created by the diagnostic factory.
The factory remains an explicit native constructor, restricted to ramfs methods
without private open/release state. Its file-operations table has static storage
because `__fput` reads it after release; per-file mapping tables and view leases
end with the last file reference. Generic compiler attachment for arbitrary
file classes, general task-entry routing, larger components, layout migration
and arbitrary-object rollback remain open.

After evidence commit `6cd5d9fea` was pushed, all four owned build trees
were removed with no live process references: 2,588,778,496 allocated regular-file
bytes (2468.9 MiB), counted by unique inode rather than net filesystem
reclamation. All 18 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/factory-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.

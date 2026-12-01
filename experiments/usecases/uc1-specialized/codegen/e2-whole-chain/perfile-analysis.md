# Per file: the assumption's scope, measured

## Question and the answer

The maintainer's use case is a kernel function per file and process
combination. The previous report measured per process with both handles on one
tmpfs, so the recorded file-operations assumption held for both and per file
was not separated. This puts a second handle in the same process on an ext4
file, whose operations table the assumption does not name.

**The specialized path serves that file wrongly, and only when the
substitution is present.** Inside the selected cgroup, the ext4 handle
returns zero bytes for all 1,048,576 reads; the tmpfs handle in the same
process stays exact, and both are normal before publication, after
restoration, and for a peer outside the cgroup. The generic arm, which is the
identical private chain without the constant-field substitution, reads the
ext4 handle correctly. So the wrong data comes from the assumption, not from
compiled code as such.

The timing below that correction is therefore not a speedup. A zero-byte read
does no copy, which is why the ext4 cell is fast in exactly the cells where it
is wrong.

## Classification (CORE, 2026-11-11)

The historical `after` cells need a timing-of-observation correction
(USECASE, 2026-11-12). The launch script executed both `before` and `after`
before its first publication. Those old cells therefore show two
pre-publication reads, not an observed read after restoration. The loader's
separate restoration receipts and the selected/peer results are unchanged.
The shared launch generator now places `after` after every loader has
returned and every peer has finished. No historical timing or cell is
relabelled as a new execution; a new KVM run is still required to establish
post-restoration data correctness. The retired process-wide assumption
remains invalid for ext4, and is not a source for the new per-object version.

The earlier per-process pread result (about 1.048 against matched stock for the
chain, 0.95 for the transform alone) came from treating `file->f_op` as the tmpfs
operations table for every file the process reads. That is a per-object fact bound
once per process. It is a correctness defect of the specialization (the same
process reading an ext4 file gets zero bytes for all 1,048,576 reads), not a
result about the scope. No per-process timing from that substitution is a speedup.
Whether any specialization can win in this configuration at all is asked
against the one Native base (no second stock kernel): the share of the pread path
that a specialization could remove, from instruction-pointer samples of the Native guest.

## Setup

Nine boots, three cycles, three arms, order rotated: matched stock (no
loader), the generic compiled image published for the cgroup, and the
specialized image published for the cgroup. Each boot runs the unchanged
pair workload three ways: before publication, concurrently as a peer outside
the cgroup plus a selected child inside it, and after restoration. Every
execution reads two handles with the same 64-byte `pread` loop: one
`mkstemp` file on a tmpfs mounted by the boot, and `/payload` on a read-only
ext4 image at `/dev/vda`.

The tmpfs loop is byte-checked and must be exact. The ext4 loop counts short
reads instead of failing, because the count is the evidence. All nine
controller scripts returned 0; all six published boots carry two receipts with
`attempted`, `published`, `restored`, tier `trusted`.

## Results

Cells report both handles in the same run; `short` is the ext4 read count out
of 1,048,576.

| Arm | Stage | tmpfs | ext4 | ext4 short reads |
|---|---|---:|---:|---:|
| stock | before | 167.4 ms | 148.0 ms | 0 |
| stock | selected (no loader) | 165.1 ms | 245.9 ms | 0 |
| specialized | before publication | 185.3 ms | 152.8 ms | 0 |
| specialized | peer outside the cgroup | 175.4 ms | 148.7 ms | 0 |
| specialized | **selected, rule published** | 181.1 ms | **101.1 ms** | **1,048,576** |
| specialized | after restoration | 165.3 ms | 148.9 ms | 0 |
| generic | peer outside the cgroup | 179.3 ms | 148.6 ms | 0 |
| generic | **selected, rule published** | 189.4 ms | 171.8 ms | **0** |
| generic | after restoration | 165.2 ms | 148.5 ms | 0 |

Paired ratios, per-cycle median then median over three pairs. The ext4 ratios
in the specialized row are lower bounds of nothing: they compare a
zero-length read against a real one.

| Comparison | tmpfs | ext4 |
|---|---:|---:|
| Specialized selected / specialized peer, same boot | 1.0368 [1.0322, 1.0723] | 0.6798 [0.6629, 0.6798] |
| Generic selected / generic peer, same boot | 1.0564 [1.0131, 1.1636] | 1.1578 [1.1556, 1.1722] |
| Specialized selected / stock selected | 1.0930 [0.9715, 1.1452] | 0.4109 [0.3832, 0.4140] |
| Specialized peer / stock peer | 1.0586 [1.0212, 1.0968] | 0.6043 [0.5646, 0.6251] |

## What this fixes in the earlier reading

`runtime/link/kernel_rule.md` says a file open caches its choice in
`file->f_op`, separately from the shared inode, and that passing or
duplicating a descriptor shares the handle and its choice. Both statements
hold for choosing which *binding* a handle gets. What this boot shows is that
the chosen binding is then applied to every reached `vfs_read` call inside the
selected cgroup: the substitution is keyed by the process, so a handle whose
`f_op` differs still executes the body written for `shmem_file_operations`.
There is no per-call or per-handle recheck, by design: the transform adds no
guard. That is exactly why the recorded assumption has to name the whole set
of files the selected process can reach, and why a process that reads a second
file system needs either a narrower scope or a second assumption.

The generic arm is the control that makes the attribution: same chain, same
loading, same publication, correct data. Only the substituted body is wrong.

## Why the foreign handle reads zero, from the kernel source

The substituted path calls `shmem_file_read_iter`. Its first act on any file
is `shmem_get_folio(inode, index, 0, &folio, SGP_READ)`, and that function
opens with two tests:

```c
if (WARN_ON_ONCE(!shmem_mapping(inode->i_mapping)))
    return -EINVAL;
...
if (sgp <= SGP_CACHE &&
    ((loff_t)index << PAGE_SHIFT) >= i_size_read(inode))
    return -EINVAL;
```

`shmem_mapping` is `mapping->a_ops == &shmem_aops`, and an ext4 inode's
`i_mapping->a_ops` is `ext4_aops`, so the first test fails and the function
returns `-EINVAL` before touching the folio.

The caller then does exactly what it is written to do with that error:

```c
error = shmem_get_folio(inode, index, 0, &folio, SGP_READ);
if (error) {
    if (error == -EINVAL)
        error = 0;
    break;
}
...
return retval ? retval : error;
```

`-EINVAL` means "the file ended inside the page" to this function, so it
becomes a successful zero-length read: `retval` is still 0, `error` is
cleared, and 0 is returned. That is the measured zero, for every one of
1,048,576 calls, at offset 0 of a 256 MiB file.

Nor is the kernel faulted into saying so. That first check is a
`WARN_ON_ONCE`, and this configuration has `# CONFIG_BUG is not set`, so the
macro expands to a no-op: the guest's retained `dmesg` for these boots carries
no warning, which was checked in all three specialized boots. A zero-length
`pread` is also a legal result for the workload to accept, so neither side
reports anything; only the recorded assumption says the answer is wrong.

## Limits

- Three cycles, two repetitions per cell per boot. The tmpfs ratios carry the
  usual shared-host spread; the short-read counts do not vary at all.
- The ext4 file is a fixed 256 MiB payload created by the existing `e4-assets`
  fixture; the read is at offset 0, so it is one hot page and a page-cache
  hit, not a disk measurement.
- The zero-byte result is explained at source level above, not disassembled at
  instruction level: the chain reaches `shmem_file_read_iter`, whose behaviour
  on a foreign inode the kernel source in `TREE/kernel/mm/shmem.c` gives
  exactly.

## Evidence

`TREE/raw/specialization/perfile/pf-20261110/`: `perfile.csv` (108 rows),
`perfile-summary.csv` with the per-cell `short_reads` column,
`perfile-pairs.csv`, and nine boot directories holding `rows.json`,
`instructions.txt`, `launch.sh`, `publication.json` and the guest outputs.
Workload case `file-read-pair` in `runtime/measure/low_level_workload.c`;
harness `measure3.py`; tree targets `special-perfile` and
`special-perfile-summary`. Queue jobs 285 (blocked by an unrelated broken
literal, fixed in 7b1b866fdd) and 287 (this cohort).

## Large-application scope boundary, November 15

The next body must remain correct for every other file the process touches.
Source inspection of the current Redis 7.2.5 bundle and kernel d594dde63a
rules out an unconditional process-wide `tcp_recvmsg_locked` flags constant:
`connSocketRead` uses `read`, but the same application exposes `connBlock`,
`connNonBlock` and a blocking-connect path. TCP connection state also changes
under peer traffic and cannot be frozen merely because it was established
at publication time. None of these observations is an executed speedup.

The existing file-operation entry `sock_read_iter` provides a narrower source
boundary. For a file that stays nonblocking, it passes `MSG_DONTWAIT` to
`sock_recvmsg` regardless of the request's `IOCB_NOWAIT`; the latter reaches
`inet_recvmsg`, `tcp_recvmsg` and the locked receive body. A usable version
therefore needs a binding to that particular socket's file-operation table,
with the nonblocking property retained for its whole active interval. A
different file, blocking connection, receive API or mutable socket state must
keep its corresponding ordinary behavior. Payload lengths, EOF, errors,
locking and TCP state remain dynamic. No fast-path guard is added.

The current publisher exposes function plans and cgroup task views; distinct
target BTF IDs name different functions, not different file instances.
Kernel `ebpfos_file_view_open` has an object-keyed file-operation path under
`CONFIG_EBPFOS_AUTOBIND=n`; CORE's build 974 is exercising that existing path.
Its live binding to an already open selected file is the implementation
boundary before any such assumption may be published. The present scalar
argument and pointer-field substitutions alone do not establish that binding
or the lifetime of scalar file flags. Keep Native-first: execution of an
ordinary body and a correct selected/unselected-file control come before a
specialized Native measurement; only a positive Native result can justify
testing the compiled image. This source review introduces no policy version,
benchmark change or performance claim.

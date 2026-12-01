# Upstream change evidence before live replacement

Coordinator09:00Z assigns revieweritem1: reuse existing candidates, no rebuild; virtio first under continuous nginx static GET and Redis GET/SET, then ext4/pgbench. No guest has been run for this continuation. This record follows the retained source selection, not a guessed newest-kernel optimization.

Virtio2198 release-selection selects drivers/net/virtio_net.c from v7.2-rc1. The retained source.diff has one change: it removes the budget-guarded virtqueue_disable_cb call at virtnet_poll entry. [Official7.2-rc1 tag metadata](https://api.github.com/repos/torvalds/linux/git/tags/728e68a889bcf257b1e67298b12c360e5c3a13e0) dates the selected release2026-06-28, commit dc59e4fea9d83f03bad6bddf3fa2e52491777482. [The stable7.1.8 path history](https://api.github.com/repos/gregkh/linux/commits?sha=v7.1.8&path=drivers/net/virtio_net.c&per_page=5) identifies stable13741bad74d452d21ac6bdcca39804405581f03a, upstream1eb8fc67ca41db71c90866ff76c990d85247daef. The upstream change was committed June30 after the selected rc1. Thus the selected candidate removes a later stable fix relative to the frozen baseline; it is not a stated throughput optimization.

| Selected difference | Author-stated effect and workload | Discussion | Measurement implication |
|---|---|---|---|
| virtnet_poll callback suppression absent in candidate | The later baseline fix prevents repeated device interrupts while NAPI busy-polling consumes its full receive budget. No HTTP/Redis numerical improvement is stated. | [upstream commit](https://kernel.googlesource.com/pub/scm/linux/kernel/git/netdev/net/+/1eb8fc67ca41db71c90866ff76c990d85247daef), [author v5](https://lists.openwall.net/netdev/2026/06/29/7) | Use the maintainer's continuous network applications to observe application p99, req/s and switch availability; do not predict a general speedup. |
| budget==0 guard in baseline fix | v4 review describes the netpoll case leaving callbacks disabled when no completion occurs. v5 explicitly adds the budget guard. | [v4 discussion](https://www.mail-archive.com/netdev%40vger.kernel.org/msg408978.html), [v5 revision record](https://lists.openwall.net/netdev/2026/06/29/7) | Preserve the candidate exactly; no busy-poll, queue, offload or netpoll tuning and no new malformed-backend test. State whether this app workload enters busy-poll; absence limits the claimed mechanism effect. |

The retained ordinary TCP applications do not request SO_BUSY_POLL. Existing real-NIC traffic, packet/error counters and request response intervals are reused. A lower or higher p99 is a workload observation; it does not independently prove the interrupt mechanism or a kernel-wide pause. The actual selected hunk is the inverse of the cited addition, which matters to interpretation.

Input availability was read without compilation: tree/raw/virtio-net-retained-runtime-20261124 has101 manifest entries and205 mapped files, all present. This is the retained runtime transport of the same selected upstream source; old final-real-components/candidate paths are absent. Known prior runtime surface is96 bound entries/6operations with5 init/hotplug targets absent; report actual receipts rather than claiming101 live bindings.

Ext4 is a separate later phase. The2241 retained release-selection is a per-file mixture, including mm/filemap.c=v7.0.9, extents.c/page-io.c/namei.c=v7.2-rc1, fast_commit.c=v7.1.4 and other v6.16/v7.0.9 selections. It must not be described as an entire7.2-rc1 ext4 version. The actual Native transport tree/raw/ext4-native-runtime-inputs-2470 and AOT transport ext4-aot-runtime-inputs-2395 have842 entries/1687 mapped files each, all present. Before its first guest, review the selected ext4/page-cache commit/list evidence and record which pgbench buffered/WAL paths can exercise it; no ext4 cohort is admitted from a generic mmap benchmark. VERIFY owns retirement behind2472; residency is recorded beside application numbers and is not a new workstream gate.

Sources were opened2026-11-28 via official GitHub commit/tag APIs and the primary authored netdev postings. Gitiles log endpoints returned401 in the Workspace; no repository clone, history fetch, second kernel checkout, whole-image build or candidate rebuild was used.

## Ext4/page-cache source evidence for the following phase

Read the upstream7.2-rc1 histories and the stable7.1.8 backport messages before selecting the application interpretation. The actual2241 package uses the following per-file release choices; the readable scope is file-wise upstream composition. The runtime2470 transport includes the already-retained Source/Native argument projection repair and is reused without production.

| Source file | Retained release | Different from baseline source |
|---|---|---|
| mm/filemap.c | v7.0.9 | True |
| fs/ext4/balloc.c | v7.0.9 | False |
| fs/ext4/bitmap.c | v6.16 | False |
| fs/ext4/block_validity.c | v6.16 | True |
| fs/ext4/dir.c | v6.16 | True |
| fs/ext4/ext4_jbd2.c | v7.2-rc1 | False |
| fs/ext4/extents.c | v7.2-rc1 | True |
| fs/ext4/extents_status.c | v7.0.9 | True |
| fs/ext4/file.c | v7.0.9 | True |
| fs/ext4/fsmap.c | v6.16 | True |
| fs/ext4/fsync.c | v7.2-rc1 | False |
| fs/ext4/hash.c | v6.16 | True |
| fs/ext4/ialloc.c | v7.0.9 | True |
| fs/ext4/indirect.c | v6.16 | True |
| fs/ext4/inline.c | v7.0.9 | True |
| fs/ext4/inode.c | v7.2-rc1 | False |
| fs/ext4/ioctl.c | v7.0.9 | True |
| fs/ext4/mballoc.c | v7.2-rc1 | False |
| fs/ext4/migrate.c | v6.16 | True |
| fs/ext4/mmp.c | v6.16 | True |
| fs/ext4/move_extent.c | v7.0.9 | True |
| fs/ext4/namei.c | v7.2-rc1 | True |
| fs/ext4/page-io.c | v7.2-rc1 | True |
| fs/ext4/readpage.c | v7.0.9 | True |
| fs/ext4/resize.c | v6.16 | True |
| fs/ext4/super.c | v7.1.4 | False |
| fs/ext4/symlink.c | v6.16 | True |
| fs/ext4/sysfs.c | v6.16 | True |
| fs/ext4/xattr.c | v7.0.9 | True |
| fs/ext4/xattr_hurd.c | v6.16 | False |
| fs/ext4/xattr_trusted.c | v6.16 | False |
| fs/ext4/xattr_user.c | v6.16 | False |
| fs/ext4/fast_commit.c | v7.1.4 | True |
| fs/ext4/orphan.c | v7.0.9 | True |

| Upstream change/discussion read | Stated effect and tested workload | Relationship to retained candidate/pgbench |
|---|---|---|
| [3ca1d19c directory hash](https://github.com/torvalds/linux/commit/3ca1d19c1971ac4f25478eafb741e726bf2d5954), [author series/revision discussion](https://lists.openwall.net/linux-ext4/2026/05/31/2) | Four-byte string processing and direct dispatch reduce hash computation cost, measured in an x86 kernel-module microbenchmark over varied name lengths. | Actual hash.c is v6.16; that new optimization is not the selected implementation. Do not turn the published microbenchmark into an expected pgbench gain. |
| [e9c6e0b8 inode snapshots](https://github.com/torvalds/linux/commit/e9c6e0b8e096255feb71ec996c77bdfbe9c36e91), [22d887e0 extent-status snapshots](https://github.com/torvalds/linux/commit/22d887e06a57261df58404c8dce50c4ef37549ed), [author cover/review rationale](https://lwn.net/Articles/1072933/) | Avoid a lock inversion by logging stable snapshots and treating extent-status information as a cache, with fallback to full commit. Validation used DAX/fast_commit write+fsync, allocation and directory-fsync operations. | Selected fast_commit.c is v7.1.4; the new snapshot series needs state outside this selected file. It is not adopted or backported in this task. |
| [b3060e96 wait/requeue change](https://github.com/torvalds/linux/commit/b3060e96533dc3157fc6d3d45dc19927c566977b), [author RFC v8](https://lists.openwall.net/linux-kernel/2026/05/15/707) | Removes an ABBA wait in inode tracking and limits a second fsync to newly modified inodes; author reports journal-block counts for two fsyncs, not application TPS. | Existing canonical disk lacks fast_commit; do not enable it, add fields or claim that mechanism was measured. |
| [2f5e0477 exec readahead](https://github.com/torvalds/linux/commit/2f5e0477276bb87a407edc75f3d65012e6f63c68), [8732e14b folio-order change](https://github.com/torvalds/linux/commit/8732e14b719129b77e24d9003a506ec949d9427c), [author/reviewer thread](https://www.spinics.net/lists/linux-fsdevel/msg340381.html) | Improves VM_EXEC/VM_HUGEPAGE readahead, tested with a mapped executable on arm64/64KiB pages, and caps the requested order. Review preserves the full cover rationale across revisions. | Selected filemap.c is v7.0.9. Standard pgbench buffered relation/WAL I/O does not reproduce that mapped-executable benchmark. No THP/page-size or workload substitution. |
| [stable7.1.8 ext4 history](https://api.github.com/repos/gregkh/linux/commits?sha=v7.1.8&path=fs/ext4&since=2026-06-28T00:00:00Z&per_page=100) and [filemap history](https://api.github.com/repos/gregkh/linux/commits?sha=v7.1.8&path=mm/filemap.c&since=2026-06-28T00:00:00Z&per_page=100) | Read the later move-extent donor-superblock, journalled inline-data, mkdir return, fast-commit64-bit wait-key, shutdown/writeback ordering and mount-idmap correctness fixes. These discuss specific ioctls/mount modes/identities rather than a general PostgreSQL acceleration. | Preserve the candidate. Record actual default mount/features and application integrity; no new ioctl/fault stress or manufactured repair gain. |

Measurement follows the maintainer's actual PostgreSQL request: standard pgbench read/write TPS and transaction p99 on ext4, plus uninterrupted transactions at each selection switch. Buffered relation and WAL I/O exercise the retained filemap/ext4 data path and give a real application replacement observation. The research above supplies no numeric pgbench speedup to predict for this mixed candidate. Describe any measured effect at that scope and keep residency/lifetime evidence distinct.

The older userland-data and e4 disk paths in historical configs are absent here. The existing4GiB compilation workload-data.ext4 is present and is an ext4 filesystem with945059 free4KiB blocks. Superblock features were read: journal,extents,64bit,metadata_csum and standard features; no fast_commit feature. The next phase can reuse it through QEMU snapshot writes for /data/pg, preserving the original input. No disk is created, formatted, copied or retuned. No compiler workload is added to a pgbench-only request.

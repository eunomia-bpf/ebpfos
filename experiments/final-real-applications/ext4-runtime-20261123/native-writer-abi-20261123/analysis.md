# Native metadata-write ABI fault

Question: why did Native global window 2410 fault after the first live
marker although the compilation/service cohorts had completed?

The same retained 842-object Native package ran on frozen c6426300d8,
2 GiB/four vCPUs. Its serial records a page fault in the BPF version of
ext4_group_desc_csum+0x2f from Redis bio_aof PID102, along the
ext4_group_desc_csum → ext4_map_blocks → ext4_do_writepages →
filemap_writeback → ext4_sync_file → fdatasync path. The bogus loaded
pointer is 0x0000000a000000c8 and CR2 is 0x0000000a000002f8. The host's
subsequent “write to closed file” is secondary. The guest died without a
completed inner transaction or rollback receipt.

Job 2419 compares the actual loaded Source IR against the retained Native
post-LTO IR and disassembly. Native's first formal %.856.val already holds
super_block.s_fs_info. Its first record access is ext4_sb_info+0x230;
the candidate instead loads super_block+0x358 from this value again.
This is a Source producer ABI defect, not evidence that the upstream ext4
implementation itself has the metadata-write bug. Earlier successful
workloads did not establish correctness of this path.

The observational Native reader covered all 786 distinct retained target
names. Job 2438 retains actual operands, typed GEPs, offsets and visibility.
All 13 calls to ext4_group_desc_csum load a pointer at byte 856 from a
typed super_block GEP; the function is local-to-unit after Native LTO and
has zero non-call users. The ordinary Source TU retains its externally
visible C prototype, so ordinary argument promotion did not reproduce the
Native LTO projection.

The generic adapter repair consumes these Native observations. It projects
Source formals whose executable uses are exclusively loads of that exact
pointer cell, updates direct Source callers together, and preserves the
logical C prototype separately. Other body shapes are recorded; the loader
receives no new admission rule. Job 2440 ran on the retained original
super.c TU and LLVM verify passed:

| Source definition | Argument | Field offset | Replaced loads | Adapted Source calls | Actual Native calls |
|---|---:|---:|---:|---:|---:|
| ext4_group_desc_csum | 0 | 856 | 2 | 6 | 13 |
| ext4_set_resv_clusters | 0 | 856 | 1 | 1 | 1 |
| save_error_info | 0 | 856 | 1 | 2 | 2 |

These IR observations precede the focused runtime result below;
the original failing package is not rerun as a performance comparison.
The image, Native code, backend, verifier, JIT and loader remain frozen.
Only the existing host Source adapter was rebuilt. Its preliminary reader
job 2428 missed a refreshed header and failed C++; 2429 repaired that source
snapshot. Operand reader 2433 was stopped because it rebuilt full LLVM
metadata numbering for every value; 2435/2438 use per-thread trackers and
retain the actual complete observations. Raw job records remain.

Qualification attempt 2441 accidentally selected the default component
preparation because the existing CLI only dispatched --qualify-register-abi
when --diagnose-register-abi was also supplied. It ended with a host compose
failure before any guest. The CLI now dispatches either qualification flag
directly; the focused retry uses the retained projected TU and no C frontend.
No whole-image or Native build occurred. This attempt supplies no execution
qualification.

Focused retry2442 completed successfully: one real ext4_group_desc_csum component, LLVM/producer return0, zero C frontend and backend builds. Actual additional disk use was45,817,856 bytes against the96 MiB estimate. The normal Source producer and image packager emitted it; this is still host evidence. The focused Native AOF guest is prepared after AOT2444 to keep extra guests out of the segment timing. The shared Source proposal path now accepts the same observations for every TU, covering definitions and external direct-call declarations together.

Native2445 completed the focused real AOF window with rc0: one trusted
program and one entry published/restored, all publication/restoration/
pipeline errors zero,4,000 keys matching, no HTTP/Redis errors, and no
kernel Oops, OOM or ext4 error. [Full guest and receipt](native-2445/) retain
the outcome. This is a one-entry functional qualification, not a full842-
object replacement or an exhaustive proof of the metadata-write surface.
Host export2455 initially failed on its legitimately empty unpublished
table; the existing report now emits that table's header, and2456 exported
the same retained KVM run with no missing files. No guest was repeated.

The qualified BPF disassembly now starts its incoming-pointer accesses at +0x230, matching the frozen Native body, rather than loading +0x358 directly from that input. This is code evidence, not a guest execution claim. The direct-call projection was also exercised on the original xattr.c TU: preliminary2449/2450 exposed missing forwarded-input handling, which is retained. The repair reuses the reader's exact incoming-field observations and iterates definitions/callers to a fixed point. Forward/reverse Native observation orders2452/2453 both project ext4_xattr_block_csum and ext4_xattr_block_csum_set at inode.i_sb+24 (two loads each, two/five Source calls respectively), with zero unrepresented entries. LLVM verify and llvm-diff both return0. No additional compiler/loader refusal was introduced. Native2445 remains queued after AOT2444. Lossless retention2446 (only5,686 closed logs,1,527,695,183 B) then2447 (level19 recompression) is queued after that timing run; JSON producer inputs and actual runtime packages stay in place. The full692-component command is dry-run0 with the previous7 GiB estimate, and awaits real qualification plus actual measured disk room before submission.

Storage preparation retained the closed Nov14–16 and Nov22 failed launch payloads plus six closed driver diagnostics with the existing lossless codec; current runtime packages and measurement results were unchanged. [Per-job counts and before/after sizes](retention-results.csv) distinguish logical file totals from volume observations, which overlap other activity. The um760 SSH transport timed out after5s, so no remote move is claimed. At submission, used478,149,566,464 of539,980,652,544 bytes left316,828,057 bytes below90% after the existing7 GiB estimate. Full Native preparation2470/trial1795475504914754853 is queued after2447, because they operate on the same compiler-candidate tree. It reuses34 captured frontend TUs, the692 catalog and baseline, applying the generic field and existing unused-formal/native-entry adaptations; no new C frontend or image is built. Actual entries, failures and unrepresented shapes remain pending.

Full Native preparation2470 completed: all692 components emitted842 objects and842 entries, with zero candidate producer failures and zero native backend exceptions. Baseline840 objects/two historical producer failures is unchanged. Eight definitions across six TUs and23 Source calls were projected; no unrepresented shape was recorded. This also includes ext4_fc_record_modified_inode, found by the all-target observation rather than a named-function repair. Exact rows are in [producer-2470](../producer-2470/). The producer reused captured frontend units. Disk grew6,447,431,680 bytes against the7 GiB estimate; the frozen image/kernel/backend were not built. This establishes production, not whole-component execution.

Native full segmented run2472 was released after this review and started23:34:43Z; AOT2471 started23:33:23Z. Their results and exposed before/live/rollback inventories remain pending. Retention2474 preserves1,687 actual runtime inputs and692 retained IR files (IR via inode links, runtime files independently copied); its166,275,260-byte estimate used176,787,456 additional volume bytes. The transport archive2475 excludes the large IR set, which remains on phobos, and contains runtime ELF/BTF and actual/original maps. It is regenerable node scratch until Git transport.

Closed-record recompression2447 completed28,272 paths,41,590,393,410→40,188,804,027 logical bytes. Many were already compressed at the requested level; outside-root hard links and simultaneous closed-cache retention mean the volume delta cannot be attributed solely to this pass. All decoded data remains retained. See the separate per-job logical and volume columns.

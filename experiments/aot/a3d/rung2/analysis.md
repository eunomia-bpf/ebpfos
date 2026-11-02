# Network rung Source recovery and AOT acceptance

## Question

The complete repaired network Source pipeline passes KVM export (5398.179153 seconds), and canonical A passes by resuming those exact successful receipts. Canonical B links the full AOT image successfully (170.055797 seconds), but AOT43 faults during early boot in queued_spin_lock_slowpath and later panics. Native42 completes its workloads. RUNG2 is diagnosing this real B failure; no matched AOT boot is claimed.

## Setup

The supplied network image boots in KVM with virtio-net and TCP available,
but its saved config disables `CONFIG_UNIX` and `/proc/net/unix` is absent.
The shared `tools/aot/rung.py` composes tinyconfig, the existing BusyBox and
AOT fragments, and `configs/aot-network.config`. The network fragment requests
NET, INET, UNIX, NETDEVICES, NET_CORE and VIRTIO_NET explicitly. The focused
unit uses real kernel Kconfig for both minimal and network variants.

The normal `tools/aot/build.py` reuses IMAGE's sole build directory and captures
the corrected native image, native object, optimized IR and configured non-LTO
modules together under `/workspaces/IMAGE-inputs/02-network`. It uses the same
retained Linux 7.1.8 source and pahole tool as rung1; this is not a clean pinned
source snapshot. An initial build launch was stopped to select that retained
pahole explicitly, before the completed capture. Both logs remain.

The shared guest and workload-script helpers run the static host BusyBox in
KVM with virtio console, block and network devices. BusyBox and block-device
stdout and stderr are compared with the saved rung1 native baseline. The
network workload checks the driver, serves an HTTP request over loopback TCP,
and delivers a logger message through syslogd's Unix socket. The refreshed
control also configures the virtio interface and exchanges an ICMP echo with
QEMU's user-network gateway, exercising device traffic rather than only binding
the driver. Config, exact
workloads, raw paths and capture inputs are in `config.json`.

The earlier reusable capture is `/workspaces/IMAGE-inputs/02-network-dynamic-matched`.
It includes the published dynamic native-callee storage fix needed by the
configured syscall dispatcher. The existing builder captures its image, object,
optimized IR and non-LTO modules together. The earlier corrected native inputs
remain unchanged under `/workspaces/IMAGE-inputs/02-network` as the comparison
reference. The native KVM control labels the second native image as the common
runner's `aot` arm, with `native-reference-control` explicitly recorded in its
configuration; neither arm in this test is an AOT image.

The supplied ladder recipe now includes this matching source capture after the
minimal capture, with its own census and stage paths and the shared tested
compiler snapshot. That earlier source route is historical. Rung 1 has since passed its complete matching Native49/AOT51 load/export and boot comparison. The current rung-2 candidate is `/workspaces/IMAGE-inputs/02-network-current-v6`: the existing production builder captured the current network native image, object, optimized IR, non-LTO modules and config together in 598.474 seconds. Its kernel source is `34d129c5dd1d9c740591bdea02a535227ba6aa82` with the recorded shared drafts, not a clean-source snapshot. Native build number 42 is this network build directory's counter, separate from the minimal build's Native49.

The existing rung-2 A then B function checks now use the ready UNITS composite profile `/workspaces/asm-inputs/build/rung2-compiler-global-types`, its tested constant-user packager, and qualified v6 codegen for both preparation and binding. The compiler's [frame](../../../p-compiler/native-transfer-frame/analysis.md) and [line-info](../../../p-compiler/native-line-info/analysis.md) PoCs retain focused units and actual Native49 KVM qualification; they do not establish a full network-rung pass. Source compilation consumes the capture's actual `source-modules.json` and the shared `/var/tmp/ebpfos-source-cache`. Durable final compiler and prepared image inputs remain below IMAGE's sole build; extraction scratch and the regenerable cache remain on the node. The A export and B link share exactly `aot-inputs/full-export/manifest.json`.

The current production exporter built successfully with Clang. Its original GCC build failure and the separately published generic allocation repair `73541e8b34` remain recorded; the active run keeps its existing exporter without replay. The exact sole continuation is `results/rung2-network/current-v6/all-aot-input-command.json`, with statuses and output under the same raw root. The focused recipe integration unit passes. The first full Source attempt ended with extractor SIGKILL9 and an OOM-kill counter increase; no preparation, KVM export or B ran. The [checkpoint recovery](checkpoint-recovery/analysis.md) preserves that attempt and qualifies retained-work retry with focused host and actual KVM load/export controls. After the catalog ended, a same-profile/cache/output recovery was started and then intentionally stopped for the qualified [global-type extractor repair](../../../p-compiler/global-type-sharing/analysis.md). Its actual cancellation and partial products are retained. The sole new recovery uses that extractor with unchanged lowering tools, packager, v6 backend, native/source inputs, output and shared cache. Controlled unit bytes/manifests and the focused compiler KVM control pass. RUNG2 recovered the archived full Source receipt on November 2: step 0 exited 0 in 3073.164321 seconds, and compilation-metrics.json records complete=true with sampled peak job RSS 4448985088 bytes. This completes Source recovery, without attributing a causal memory reduction to the extractor. The prior owner no longer exists, preparation has no terminal receipt, and its interruption cause is unknown. The explicit retry preserves the completed Source and resumes preparation/export with the same compiler and inputs. The sole build now lives at /workspaces/rung2-inputs/build; its former path is a symlink preserving retained commands. The existing focused checkpoint-resume tests pass. The resumed complete preparation also exits 0 in 779.791033 seconds, followed by successful target-ID extraction in 0.074648 seconds. Constant/target binding is the next active stage; these host completions do not establish KVM loading or boot. Full rung-2 A/B remains incomplete; the table below distinguishes Source completion from the earlier native controls.

The cumulative native BPF control later exposed varying BusyBox `Terminated` diagnostics while waiting for deliberately stopped HTTP/syslog servers. All network workload configurations now redirect those expected `wait` diagnostics at their source; server output and all other workload errors remain compared. The earlier corrected and current matching network images pass both-stream KVM comparison with this cleanup (`results/rung5-bpf/network-cleanup-paired-kvm`). The failed cumulative raw attempts remain in the BPF report.

The resumed constant/target binding exits 0 in 602.839317 seconds. The retained export command first rejects its unsupported --cache argument before KVM; the retry uses the current CLI and its existing default shared cache. The first complete KVM export then exits 1 because image_export segfaults in btf__type_cnt while resolving a table entry. The exporter included the shared loader but had not initialized its native source_types. It now calls the existing source_btf initialization once and releases that BTF after export. The actual failing Source object, prepared/0_11838/program.o, loads and exports successfully in Native42 KVM at results/rung2-network/current-v6/table-btf-real/. Existing exporter host controls and the original cold/warm verdict-cache KVM control pass. Synthetic component fixtures tried during diagnosis lacked production entry metadata and remain failed diagnostics; no such fixture or new test was added. The complete repaired export is a separate pending run.

The complete Source bytes are archived at /workspaces/rung2-inputs/source-complete.tar.gz after successful tar/gzip exit. Only the superseded expanded per-unit compiled directories were retired; their top-level manifests/metrics/logs remain, and preparation retained its required Source bytes by hard link. The reusable build, including Kbuild and the repaired exporter, occupies about 29 GiB after retirement. No cited result file was deleted.

The repaired full export exposes a retained private-callee import in bpf_prog_test_run_skb: trusted loading cannot resolve convert___skb_to_skb___ebpfos_compiler. The existing generic source-import composition (b080b29af7) packages the private ABI callee from the retained provider modules. The actual failed caller then passes Native42 KVM load/export at results/rung2-network/current-v6/private-imports/. This is a focused control, not a full rung verdict. Preparing the complete import refresh exposed a stale compiled.o retained by binding after re-emission. census.py now discards that superseded binding input whenever it emits a new body; the existing in-place refresh test fails before this repair and passes afterward, together with retained-provider controls. Archived backend-refusal diagnostics were restored for complete census validation.

The complete generic private-import refresh exits 0 in 2408.109397 seconds, using the existing census path across the retained compilation. Its receipt is results/rung2-network/current-v6/function-check/compile-02-network/1-previous-001/1-status.json; the earlier preparation receipt is preserved under 1-previous-000/. Binding and fresh KVM export continue under owner354106. Expanded Source copies are retired after their packaging finishes, with exact restoration members recorded in private-imports/source-retention.json and the complete Source archive retained. Rebinding briefly grows the build beyond the approximate 40 GiB budget; completed unbound objects are archived before retirement, with private-imports/binding-retention.json recording the required restoration before a binding retry. Active inputs and cited results remain intact.

The refreshed binding exits 0 in 1300.409057 seconds. Fresh KVM export then exposes two separate failures. In batch-000, do_copy composes xwrite, whose own retained package correctly imports wfile_pos from native storage. An unused weak initializer in the caller wins LLVM linking and recreates mutable .init.data, causing libbpf relocation failure before admission. The existing source composer now preserves each provider native-storage declaration and its metadata when replacing such a witness. The focused regression fails before this repair and passes afterward, including native-global read/write execution; the actual do_copy package also passes Native42 KVM load/export at results/rung2-network/current-v6/native-storage/. Batch-001 separately records guest OOM killing image_export. The inherited 2048 MiB export override is removed for the next run, restoring the existing 4096 MiB default. The old continuation is intentionally cancelled with its diagnostics retained; no complete A/B verdict is claimed. Original Source inputs are being restored from the complete archive through a temporary input cache for a full repaired refresh.

The same failed batch reaches a later packaging defect at the census default of 4096 MiB, with no OOM in that control: a copied init_mm initializer retains init_top_pgt. Its provider already declares init_mm as native storage, so the same composer repair removes this unwanted initializer and dependency. The actual vmemmap_p4d_populate package passes Native42 KVM load/export with that repair. The direct exporter defaults to 2048 MiB, unlike the census entrypoint; an initial direct diagnostic with the mistaken default assumption was explicitly cancelled and retained before the 4096 MiB control. Source restoration completes in 696.370499 seconds through an ephemeral input cache, preserving the single build. Full repaired preparation and re-emission now runs as owner596168; it then binds and exports before B and A.

Full native-storage refresh and re-emission exit 0 in 6724.478833 seconds. The retained Source compiler receipt is reused unchanged. Binding is now active; this preparation success alone is not a KVM load or boot verdict. The exact receipt is results/rung2-network/current-v6/native-storage/preparation-status.json.

The first binding after this refresh exits 1 in 264.138419 seconds: LLVM explicitly reports No space left on device, and a simultaneous Git index write fails for the same reason. This is an infrastructure interruption, not a backend or verifier decision. RUNG2 retires only its own archived Source copies and completed binding duplicates, and temporarily relocates the prior binding archive to /var/tmp while preserving its original path by symlink. Source preparation is retained; binding resumes from original compiler objects restored from the new archive. Raw native-storage/binding-disk-full.json retains the incident and relocation/restore boundary.

Binding retry exits 0 in 1487.101863 seconds. The failed disk-full binding receipt remains under function-check/compile-02-network/3-previous-000/. Fresh export now runs through the existing census entrypoint at its default 4096 MiB; the actual guest command confirms that memory. Original objects for a binding retry are retained in /workspaces/rung2-inputs/native-storage-unbound.tar.gz with tar --ignore-zeros restoration recorded in native-storage/binding-retention.json. The older binding archive is restored to its original PVC path and the temporary relocation is closed. Build directory remains about 38 GiB. Full export and A/B are still pending.

The fresh export passes batch-000, then batch-001 exposes a transitive retained-provider defect: mm_core_init_early imports an older free_area_init package containing a copied contig_page_data initializer. The leaf provider now has the correct native declaration, but a caller can consume its older composite before refresh. Source composition now reuses the existing native-symbol relocation implementation after closing the complete body, while preserving LLVM-permitted constant-pool copies. The retained-definition regression fails before and passes after; existing constant-copy, private-call, native-name and default relocation controls pass. The actual failed mm_core_init_early body passes Native42 KVM load/export in 9.946224 seconds at native-storage/transitive/. The ongoing full export is retained for other diagnostics; this focused result is not full A/B acceptance.

Later export diagnostics separate another storage case from resource exhaustion. Batch-008 loads arch_prepare_bpf_trampoline but emit_align AOT export returns ENOENT because the composed module retained an address-significant x86nops copy without a legal image binding. The same generic storage repair passes that actual Native42 KVM load/export in 9.130255 seconds; the regression now covers mutable and address-significant readonly storage while existing permitted constant copies remain covered. Batch-007 separately records an actual guest OOM at the census default 4096 MiB. Repeating exactly those batch inputs at 8192 MiB succeeds in 476.279361 seconds. This bounds the next rung-specific diagnostic export setting; no global default, batch limit or persistent service changes. Both focused guests have ended. Raw native-storage/transitive/readonly/ and native-storage/transitive/memory-8g/ retain the evidence.

The complete default-memory export exits 1 in 5175.245481 seconds. Its remaining diagnostics include another guest OOM and readonly table-copy ENOENT in check_helper_call/do_check_insn; both actual composite bodies pass Native42 KVM after the same generic storage repair, at native-storage/transitive/verifier/. Original Source restoration exits 0 in 220.578912 seconds. Owner1310061 now refreshes the complete preparation with the qualified packager, retaining unchanged codegen outputs. Before binding, archived unbound originals must be restored only where the current object was not re-emitted; the final export uses a fresh run directory and the demonstrated 8192 MiB setting.

The complete transitive-storage preparation exits0 in 2461.610443 seconds. An attempted restoration of historical unbound copies finds a missing archive member (0_1310/compiled.o). Inspection of the current binding implementation and its recorded backend command establishes that this path always re-emits retained load.bc with target bindings and pool namespace; it does not consume compiled.o bytes, and the caller recreates that path when absent. The earlier restore prerequisite was unnecessary for this implementation. The diagnostic remains in native-storage/transitive/binding-restore-status.json. Owner1358256 continues the existing full binding and fresh8GiB export. Superseded binding copies can be retired after their bound object is complete while retaining source IR and the qualified compiler.

Full repaired binding exits0 in1792.361025 seconds, using retained LLVM with the qualified backend. Its stable receipt is native-storage/transitive/binding-status.json. The fresh verification-kvm-transitive-storage export is now active at8192MiB; full A/B remains pending.

The complete repaired export exits0 in5398.179153 seconds and publishes its final manifest. B then exits1 in177.656136 seconds after successful full production link; the AOT43 early spinlock fault precedes guest completion. A subsequently exits0 in2.905983 seconds by reusing the successful Source/preparation/binding/KVM export commands. The first failed image is retained under results/rung2-network/current-v6/first-full-boot-inputs/. During receipt collection, two focused export receipts were accidentally overwritten; their exact original values and command were restored from the recorded session, independently checked against the retained readonly command, and the full receipts now use complete-export-* names. Raw native-storage/transitive/receipt-restoration.json records that correction.

The AOT43 fault is traced to a wrong callback, not the spinlock implementation: create_worker passes idle_worker_timeout where native Linux passes worker_thread. The exported relocation is already wrong. Independently packaged providers used the same external __ebpfos_native_address spelling for different targets, and LLVM composition merged them. The existing native-function-address producer now uses an injective encoding of the actual target in its compiler symbol. The execution regression fails before and passes after; same-target identity and existing source-import controls also pass. This is host qualification only. Original Source inputs are restored before regenerating standalone providers and the complete closure, because old merged composites have lost the distinction. Raw function-address/diagnosis.json and before/after logs retain the evidence.

## Results

| Control | Result |
| --- | --- |
| Rung2 A: complete compiled bodies load in KVM | Pass; function-check/A-status.json resumes the complete successful export |
| Rung2 B: complete AOT boots and matches native | Fail; full link passes, AOT43 early boot faults; function-check/B-status.json and boot-02-network/00-aot-serial.log.gz |
| Qualified global-type Source recovery | Complete: exit 0; exact receipt at results/rung2-network/current-v6/function-check/compile-02-network/0-status.json |
| Existing retained-work recovery tests | Pass; results/rung2-network/current-v6/rung2-resume-unit.log |
| Earlier supplied network native boot | BusyBox and virtio-net/TCP work; Unix sockets missing |
| Real Kconfig unit | Minimal stays without networking; network fragment enables requested features |
| Corrected native capture | Matching image, object and source inputs retained |
| Corrected native KVM BusyBox and virtio | Both output streams match saved native baseline |
| Corrected native KVM network | Virtio-net binds; TCP request and Unix socket log delivery succeed |
| Refreshed native/source capture with callee-storage repair | Native image, object and configured IR/modules captured together |
| Refreshed native versus earlier corrected native in KVM | BusyBox, virtio and network stdout/stderr match; actual virtio-net packet exchange, TCP and Unix socket delivery succeed |

## Limits

A establishes complete production compilation-to-load/export acceptance for the retained Native42 cohort. It does not assert every body was verifier-admitted or invoked. B currently fails: successful linking and the completed native workloads do not establish an AOT boot. TEST still owns the suite and MEASURE owns measurement; neither is run here. The source capture retains its recorded shared drafts and is not a clean source snapshot.

## Conclusion

Source recovery and A are complete. Repairing the diagnosed AOT43 startup fault and completing the matching B workload comparison remain.

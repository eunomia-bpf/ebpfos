# VKERNEL: one retained kernel version

Operator direction, 2026-11-05: act directly; preserve kept results and anything they cite; archive removed copies under `/workspaces/.agent-state/claude/version-removed-20261105/`; history is forward-only. The repository rule already prohibits private kernel versions.

## Observed versions

| Cohort | Kernel actually built | Execution evidence |
|---|---|---|
| Rung1 Native49/AOT51 | 2145f9d7f175faab45921609747a2d2a9bf5f246 plus ref.rodata wildcard and task-entry-size drafts | results/rung1-minimal.tar.gz, native49-frame-memory/v6-completed-{export,aot}-status.json; results/verifier-rung1-current.tar.gz/kernel-shared-drafts.patch |
| Rung2 Native42/AOT45 | 34d129c5dd1d9c740591bdea02a535227ba6aa82 plus ref.rodata and indexed libbpf lookup drafts | results/rung2-network.tar.gz/current-v6/{capture-command.json,kernel.patch,function-check-function-address} |
| Rung3 Native36/AOT50 | frozen modified oracle; exporter equivalent 2262783ff5dfdb879a693d5788655119f97ee1af, parent ea90a38f04a0c4ba64b53e93e6501d4cf06a4474 | results/rung3-filesystems/full-source/{review-081.json,rung3-acceptance.json} |
| Rung4/5 Native37/AOT46 | frozen source plus adapted native-entry/singleton changes and global-VAR encoder; full commit unknown | results/rung4-isolation/full-source/rung4-acceptance.json; results/rung5-bpf/full-source/rung5-acceptance.json |
| Rung6 Native50/AOT51 | frozen source plus nine-file native-entry VFS overlay, d8428df7919f symbol retention and qualified encoder; full commit unknown | results/rung6-full/full-source/{A-native50-resumed-junit.xml,B-native50-complete-junit.xml}, both tests=1/failures=0/errors=0 |
| Main | clean 81cbe1a0f17b0f99d658a25dc9a7abd9e1d3f38b | current source, historical rung receipts are not acceptance of this source |
| callx-81cbe1a0 engine | 030a7f91280f4a84b939afebc90ba79ac5095e0f plus 1199-byte callx.patch | store/engines/callx-81cbe1a0/{build-command.json,snapshot/source-state.json}; REPRO A failed, no accepted campaign |

Rung6 is the behavioral baseline. Its missing `/workspaces/aotinit-inputs/source` cannot be retroactively assigned a Git identity. The retained overlay is `/workspaces/rung1-inputs/build/rung4-export-source/native-entry-source`; eight of its nine blobs are absent from current-ref history. Preserve this evidence. The full saved configuration is not the networking/filesystem/namespace feature union.

## Execution plan and scope

1. Preserve main/kernel branch and unrelated work. Compare rung6 retained effective files and receipts against the canonical kernel, retaining the design-needed behavior and operator-required check deletions. A forward integration commit must preserve history; do not re-pin to an older commit or call an inferred source identity exact.
2. Integrate only missing production behavior. Required donors already identified: cd88892a5 (flexible callee descriptors); 49ad935fc/2145f9d7f (singleton fixups, frozen adaptation 2262783ff); adapted953da4cd2 (native entries); d8428df79/48d5ee7c7 (device/ref-rodata symbols); af64aef84/ba2b57cb0 (symbol index and entry size); be7e48341/edebd4e75/f71bc1cf9 (BTF generation); non-checking call identity from c690843ec/8b0fcfaa6 and81cbe1a0f; 2427bfb11/e78ef91c9/9fd47abf4 (export generation, request transfer and shared entry table); eb0ffa4a6 (scalar reads). Preserve the net deletion and generation repairs in db3e61836^..9db3bf5fd; add no verifier/runtime/compiler check.
3. Verify focused existing behavior through the queue for heavy work. Push the kernel branch before committing the parent gitlink, using owned_rows.commit_selected for both. No historical passing receipt qualifies the new version.
4. Check current processes and kept-result citations before archival/removal of private source trees. Preserve active snapshot752954ec, provisional campaign31, pinned task32, old producer/native images and diagnostic engines still in use. Archive eligible inactive uncited copies before removing their operational paths. Keep unknown or cited inputs intact.
5. Obtain VTOOLS exact parent/toolchain key and flags. Publish `/workspaces/.agent-state/claude/version-ready.md` only with all three exact identities. REPRO owns queued rung1 A/B followed by rungs2-6. Repair regressions forward; do not claim success from build or submission alone.

Scope: kernel integration, its gitlink, this record, and eligible private kernel-source cleanup; compiler/toolchain convergence belongs to VTOOLS.

## State

Initial audit and plan committed before implementation. No new kernel or campaign acceptance yet. Exact integration changes, validation, archival decisions and handoff will be recorded below as completed.


## Landed selection

Canonical kernel: `8c4e45075c52f4533980ffc1257f278d74049dd6`, pushed on `ebpfos/v7.1.8`. This forward integration record is a child of81cbe1a0f1; production sources are identical. No rung6-required implementation is missing from81, so no old overlay or forbidden check was copied back. The only kernel diff is its README provenance paragraph.

Verified donor ancestry: cd88892a5,2145f9d7f,953da4cd2,d8428df79,e78ef91c9,9fd47abf4,eb0ffa4a6. Effective code retains flexible descs[] with per-call krealloc, ref.rodata wildcard, native NOP size, native entries, request transfer, missing-callable-BTF handling and removed project checks. Current exception encoding and variadic ABI remain paired with current tools. The old callx-only engine lacks e78ef91c9 and remains historical.

Validation: correct branches and clean starting trees; donor ancestry and whitespace checks pass; production-source diff from81 is empty. No redundant build was started for this documentation-only integration record. Fresh A/B acceptance belongs to the exact REPRO campaign.

## Kernel-tree disposition

| Root under /workspaces unless absolute | Identity and disposition |
|---|---|
| repository/kernel | Sole development tree, canonical pushed commit above |
| store/snapshots/752954ecf8a83234e6d032f9af152084efbbed39faecbfb2b7098b157e6dc6fc/source/kernel | Clean81; preserve active31 and pinned32 |
| store/snapshots/ea568bb826991d85fe51093870f932c8df0521dd455db5370f1f99c40d426297/source/kernel | Manifest cac0f6b114976b2f9f204e91ceb560261b8229de; retained task3 lineage |
| store/engines/callx-81cbe1a0/snapshot/source/kernel | 030a plus callx patch; diagnostic/failed-run requests cite it; keep |
| nums-inputs/build/runtime-source-ftrace | Kept retained-components/config.json:306 cites it; archived, original citation alias preserved |
| uc1-inputs/stock-source | Kept uc1-specialized/config.json:74,stock-build.json:5 cite it; archived, original citation alias preserved |
| uc1-inputs/codegen/kernel-source | Declared af64aef8427a36e96eb2b1fa9ee3165cfee23129; e2-whole-chain/config.json:31 cites it; archived, original citation alias preserved |
| uc2-inputs/validator-current/kernel-source | Kept real-bug CSVs cite it; archived, original citation alias preserved |
| .agent-state/dedup2-check-tests/62b8d1623c25c36b8670d27ba4101ec254fb699c/kernel | Partial snapshot, parent gitlink cac0f6b114; archived, unreferenced original path removed |
| .agent-state/dedup2-check-settings/293f124c1f4eb6ec6555ee68a1fad85649237d6a/kernel | Partial snapshot, parent gitlink9fd47abf4; archived, original citation alias preserved |
| rung1-inputs/build/rung4-export-source/native-entry-source | Cited nine-file rung4/6 overlay; keep |
| ptview-inputs/overlay | Preserve kept view-image lineage |
| .agent-state/assistant/dirty-deleted-20261105/kernel-initial | Saved original changes; keep |
| /var/tmp/bis-234cd85765/kernel | Empty partial directories |
| /tmp/ebpfos-dirty-kernel | Output points canonical source; historical9fd47abf4-dirty release, exact patch unknown |
| /tmp/ebpfos-dirty-kernel-scalar-test | Test fixtures |
| /var/tmp/live-request-link,/var/tmp/uc1-e2-objects | Output links to canonical/UC1 sources |
| /var/tmp/LIVE-ctl-20261105/{build-oct30,oct30build},/var/tmp/r6fix | Partial outputs/external fixture |

AOTDEMO/build/source,LIVEAOT/build/source,nums/build/kbuild/source,repro/build/source are canonical aliases, not other versions. SDK/output links resolve to frozen roots above. IMAGE-inputs resolves to rung1-inputs. No private Git repository/commit was found in these roots; eight unique uncommitted overlay contents survive. Remote branch ebpfos/rung3-frozen-singleton preserves2262783ff outside main ancestry; retain historical evidence.

## Retained native images

Expand each suffix as /workspaces/GROUP-inputs/SUFFIX/native.bzImage; dot means root. These40 products are historical results. Exact built commit/patch remains unknown except receipt-mapped cohorts above; today's source symlink does not identify an old image.

| Group | Every suffix |
|---|---|
| AOTDEMO | . |
| LIVEAOT | .;scoped-rung1;coherent-abi/request-native;coherent-abi/native |
| TEST | rungs/01-minimal;rungs/02-network;rung1-native49-aot-pass |
| measure | staged-rungs/03-filesystems;staged-rungs/04-isolation;staged-rungs/05-bpf;staged-rungs/06-full |
| nums | build/live-inputs;build/repaired-native;build/runtime-native;build/runtime-native-ftrace;build/runtime-ftrace |
| perf | 2026-11-02-rung1;2026-11-03-rung2 |
| repro | .;features-extable-before |
| rung1 | 01-minimal-dynamic-control;02-network-dynamic-matched;02-network-current-v6;03-filesystems-dynamic-matched;06-full/native-symbols;06-full;06-full/current;06-full/export-kernel-native-entry;export-guest;02-network;01-minimal-empty-control;04-isolation-dynamic-matched;04-isolation-dynamic-matched/export-kernel-native-entry;04-isolation-dynamic-matched/export-kernel-matched;contract-guest;dynamic-callee-guest |
| uc1 | e4-policy/stock;e4-policy/support |
| uc2 | validator-current |

Also preserve rung1/06-full/native-symbols/native49-no-btf.bzImage (failed qualification), ptview-inputs/bzImage (marker765d0570f91dbc992406fa83b8534f383e6f3583), ptview-pcid-inputs/bzImage and perf-inputs/2026-11-02-rung1/view/bzImage (markerf49e4002861a9e364005abf5bbb3a8ec94350035; local patches unresolved).


## Completed archival and REPRO handoff

At2026-11-06T01:07:31Z, the six source trees marked archived above moved into `/workspaces/.agent-state/claude/version-removed-20261105/VKERNEL/` followed by their original absolute paths. Five original paths resolve to those archived trees; the unreferenced dedup2-check-tests kernel path was removed. These are historical receipt inputs, not additional development sources. No source bytes were deleted.

Before moving: live process cwd/fd/command paths and all queue request metadata had no consumers of the six roots. A targeted scan of125268 metadata/result files found three external settings references, whose absolute paths remain valid through its archive alias. Four full-source roots also retain the tracked citations listed above. No running or stashed job was stopped or changed.

After moving: all six entry/file/byte counts, symbolic-link spellings and resolution states, root mode/uid/gid/mtime match their recorded before state. Both partial snapshots retain their33 preexisting broken links unchanged. All four full sources retain readable Makefiles and JIT sources. Exact roots, evidence and before/after summaries are in `VKERNEL/{cleanup-manifest.md,source-before.jsonl,source-after.jsonl}` under the removal directory. Initial partial-tree tar backups have readable Makefiles. The bis wrapper is a canonical source alias and remains unchanged.

Canonical source, active/protected store snapshots, callx diagnostic engine, rung6 overlay and all kept results/images are preserved. VTOOLS owns compiler/toolchain cleanup; its files and other lanes' source edits were not included in these commits.

Published `/workspaces/.agent-state/claude/version-ready.md` selects exactly:

- Repository: `627c951ba5f3e6159ef3bab6f787e7bd8eb69d10`.
- Kernel: `8c4e45075c52f4533980ffc1257f278d74049dd6`.
- Toolchain campaign key: `8f095c155286eaee1c805e769cd431a5a5b4ae4cc84851cea6461ebcee8ea650`.
- Flags: `{}`; `LLVM_BPF_SOURCE=auto`; LLVM18.1.3. No CPU-v3 diagnostic override or private exporter/compiler.

The key was recomputed after the pin landed. The pushed parent tree names the pushed kernel. The ready record instructs REPRO to capture that Git commit without dirty patches, use the matching pipeline, and run queued rung1 A/B then rungs2-6. Later documentation-only archival records do not retarget this selected execution version. A/B acceptance remains pending, and any regression is fixed forward. No passing outcome is inferred from this handoff.


## Retained verifier-state growth investigation

Question: why do the same stored mapping_try_invalidate inputs OOM on both original030a and the030a-plus-callx-repair diagnostic, and what does the selected8c code imply? This is a retained-evidence diagnosis, not a selected-version A/B verdict. Campaign50-55 is unchanged.

| Evidence | Observation |
|---|---|
| Original engine diagnostic45 | `/workspaces/store/replays/rung1-stalled-entry-original-engine/current/run/run/kernel.log.gz`: image_export invokes OOM; copy_array -> bpf_copy_verifier_state -> push_stack -> do_check_insn; unreclaimable slab244049 pages, about953MiB; exporter anonymous RSS7020KiB |
| Actual diagnostic size | `current/run/run-command.json.gz` requests `-m 1024`; this is a1GiB guest. Original input window1571:1574 is7MiB. `objects/loads.csv` records mapping_evict_folio verified first, but no completed mapping_try_invalidate verdict; exporter ends137 |
| Allocation identity | Original producer `native.vmlinux` disassembly: bpf_copy_verifier_state starts0xffffffff81325af0; returnPC+0x1ae is0xffffffff81325c9e, immediately after copy_array for frame->stack, with128-byte abstract stack slots. The failing call is stack copying, not the earlier jump-history copy |
| Program structure | Prepared `0_11411/program.o` has343 entry instruction slots, four compiled callees with205 slots, and a576-byte entry frame. Entry backedges130->92,164->81,323->309,340->81; a31-way stack-index selection occupies143-302. __wake_up_common also has a list-loop callx; the entry itself has none |
| Selected-version comparison | `states.c`, push_stack and do_check_insn are unchanged between030a7f912 and selected8c4e45075. Scalar-read and callx changes do not replace these state-management paths |

Generic mechanism: each unresolved conditional saves a complete alternate verifier state (`verifier.c` check_cond_jmp_op/push_stack/bpf_copy_verifier_state/copy_stack_state). These ordinary native loops repeatedly receive opaque native-call results and mutable batch contents, while scalar counters and stack contents change. Before an equivalent state or terminal path is established, both pending branches and their referenced ancestor snapshots can remain live. The exact input has no loop: BTF tags or may-goto instructions, so its ordinary backedges do not use the existing protocol-loop/iterator/callback widening routes. The source loop exits through find_lock_entries; the current protocol source inference deliberately treats an opaque call result as insufficient to infer a progress contract.

For scale, a full576-byte BPF stack means72 abstract slots of128 bytes:9216 bytes, rounded to a16KiB allocation. The disassembled per-frame structure is1976 bytes in addition. The existing65536 pending-branch budget permits1GiB of16KiB stack arrays alone before frame structures, history and ancestor states. This explains why the1GiB diagnostic can run out of kernel memory before reaching the existing budget. It is an allocation-scale calculation, not a measured runtime state count or an exact allocated_stack measurement at the crash. The budget increase32768->65536 is483063ed65f681e848a073c83378ddec6c31eb41 (Oct30), predating the callx repair.

The loop-contract reader remains integrated: check_btf.c parses loop:kernel_protocol and sets protocol_bounded; states.c consumes it. It is inactive for this object, not globally disconnected. The design records those rules as pending; this diagnosis does not reconnect or synthesize a contract, and does not change the design documents.

Limits: verifier log level0 leaves the active BPF PC, pending-state count and first failed convergence point unknown. BTF-hot RIPs show additional cost, not the demonstrated allocation cause. No leak, corrupt state, selected-version failure, or safe one-line pruning repair is established. Blanket state pruning would change acceptance; changing budgets or adding rejection checks is prohibited. A generic shared/COW snapshot representation could reduce duplicate storage, but mutation handling and real qualification are required before proposing it as a fix. No speculative kernel/compiler change is justified by these receipts alone.

Outcome: the failure class is ordinary-loop branch-state multiplication with deep stack snapshots in the small diagnostic guest; it is independently reproduced before the callx change. Selected-version applicability remains with coherent campaign50 and its actual export receipts. If that campaign reproduces the failure, the next useful evidence is its matched failing program plus per-instruction/state-counter observation using existing diagnostic paths; keep input, engine and driver coherent, and leave existing checks/limits unchanged. No jobs, builds, campaign changes, or production-code edits were made for this investigation.

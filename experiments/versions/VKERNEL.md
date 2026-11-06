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

# eBPFOS dedicated Coder Workspace and supervisor

- Date: 2026-09-02
- Scope: `will`, Coder `systems-dev`, `services/platform`, and `services/agent-duties`
- Status: approved

## User request and approval

> “创建 `yunwei356/ebpfos-dev` 独立 Coder Workspace，使用 `systems-dev/kernel-build`：8 CPU、32 GiB、128 GiB、KVM，放在非 Spark 外部节点。  放在 will 上面, 然后还是用 will 上面的 assistant 凭据, 去做在现有 [agent-duties](C:\Users\10678\OneDrive\文档\spark-manage\services\agent-duties\README.md) 增加 `ebpfos-supervisor`：
>
> - 每 10 分钟检查；
> - 超过 1 小时无实际进展才启动一个 ultra assistant；
> - `concurrencyPolicy: Forbid`；
> - 复用现有 `coder-duty-token`，不增加认证实体；
> - CronJob 只负责触发 Coder，源码、认证、编译和 KVM 都留在专属 Workspace。
>
> 1. 端到端验证成功后，停止 Will 旧 watchdog，避免双重调度。”

> “每 10 分钟检查；”

> “`yunwei356@gmail.com` assistant/assistant 账户  应该是另外一个 secret 了吧, 要创建一个新的”

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| EBPFOS-01 | Workspace boundary | eBPFOS currently runs from a Will-hosted development container rather than its own owner-visible Coder Workspace | Create only `yunwei356/ebpfos-dev` from the generic `systems-dev` template and the eBPFOS repository | Gives the project one retained, visible source and Agent-state boundary | Migration can lose dirty work if source, Git state, and Agent state are not checked before and after transfer | Approved |
| EBPFOS-02 | Resources | `systems-dev` defaults to its small profile | Use `kernel-build`: 8 CPU, 32 GiB memory, 128 GiB retained storage, and one `devic.es/kvm` device | Matches the explicitly requested kernel build and KVM workload | The Workspace remains Pending if the node does not advertise KVM or lacks capacity | Approved |
| EBPFOS-03 | Placement | Systems Workspaces select architecture and KVM but do not tolerate the external-node taint | Add one generic external-KVM placement option that selects protected external trust and KVM capability labels and tolerates only `fleet.yunwei37.com/trust=external:NoSchedule`; label Will with the generic KVM capability after verifying `/dev/kvm` | Places this Workspace on Will without a project-name or hostname conditional in the shared template | An external host administrator can inspect Workspace memory and storage; loss of Will interrupts the Workspace | Approved |
| EBPFOS-04 | KVM advertisement | The generic device plugin runs on existing GPU-capability nodes only | Also run it on nodes carrying `fleet.yunwei37.com.node-restriction.kubernetes.io/kvm=true`, with the exact external taint toleration | Makes an already present `/dev/kvm` allocatable without making the Workspace privileged | A wrong capability label could schedule the privileged plugin where `/dev/kvm` is absent | Approved, gated by live device verification |
| EBPFOS-05 | assistant credential | Generic templates contain no project credentials; the prior Will credential must not be copied into Git, a new Secret, the Workspace PVC, or Terraform state | Extend only `systems-dev` with a generic, fail-closed read-only host assistant-auth file mount available on the external-KVM pool; select Will's existing `/home/will/.codex/auth.json` only in the external eBPFOS binding | Preserves the explicitly requested Will identity without a new authentication entity or template project conditional | The Workspace cannot start if the selected external host or exact file is absent; a stale credential causes a visible assistant authentication failure | Approved |
| EBPFOS-06 | Supervisor schedule | No Flux-managed eBPFOS duty exists | Add `ebpfos-supervisor` under existing `agent-duties`, schedule `*/10 * * * *`, and use `concurrencyPolicy: Forbid` | Makes missed or exited assistant work recover without overlapping scheduler runs | A trigger can duplicate implementation if it does not prove one-hour staleness and active-task absence | Approved |
| EBPFOS-07 | Trigger authentication | Existing duties use `coder-duty-token` | Reuse Secret `coder-duty-token`; create no new Coder token or authentication entity | Reuses the existing owner-scoped trigger boundary | Token expiry stops triggers and must remain visible as a failed Job | Approved |
| EBPFOS-08 | Execution boundary | A CronJob could technically contain project logic | CronJob only executes Coder lifecycle/SSH invocation; source, assistant authentication, progress detection, compilation, and KVM remain in `yunwei356/ebpfos-dev` | Keeps the scheduler stateless and the retained work inside its owning Workspace | Workspace unavailability causes a visible Job failure rather than a fallback elsewhere | Approved |
| EBPFOS-09 | Old watchdog | The Will-local watchdog currently owns recovery | Keep it unchanged until the new Workspace and one real supervisor execution pass end to end, then stop it and verify only the Flux scheduler remains | Avoids a monitoring gap while preventing permanent double scheduling | Enabling both schedulers at once can launch duplicate work | Approved |
| EBPFOS-10 | assistant Secret key | EBPFOS-05 mounted Will's file directly while `coder-owner-workspace-auth/codex-auth.json` already held a different login | Preserve the existing key and add Will as `codex-auth-will.json` in the same Secret; project only the Will key into eBPFOS and remove the generic host-file capability | The operator subsequently required all credentials in Kubernetes Secret and explicitly prohibited overwriting an existing key | A wrong key selection gives the Workspace the wrong account; the external binding selects the exact key and no value enters Git, ConfigMap or Terraform | Approved by “Will 的只读 assistant 登录 Git/assistant/API 绑定 是不是都放在 k8s secret 里面 要放进去” and “不应该覆盖现有的, k8s 里面保持几个不同的 key” |
| EBPFOS-11 | Account-named assistant Secret | The eBPFOS binding currently selects host-named key `coder-owner-workspace-auth/codex-auth-will.json`; no Secret named for `yunwei356@gmail.com` exists | Create `coder/codex-auth-yunwei356-gmail-com` containing only `auth.json`, annotate it with the exact assistant account identity, and bind only this Secret to eBPFOS assistant | The credential identity is an account, not a host or project; this preserves all existing keys and makes selection unambiguous | Kubernetes Secret readers and processes in the explicitly bound Workspace can use the login; an expired login still fails and must be validated with a real model call | Approved by the quoted request |

The generic template must not contain `ebpfos`, `will`, repository URL, owner
email, or Secret-name conditionals. Only the external-KVM capability and the
already approved generic secret-binding interface may affect placement and
credential mounting.

The generic host-file contract accepts at most one read-only
`/home/<user>/.codex/auth.json`, only for an external-KVM Workspace, and mounts
it directly at the Workspace assistant auth path. The eBPFOS binding supplies the
Will path; the template never selects a hostname, user, repository, or project.

EBPFOS-10 superseded the host-file contract. EBPFOS-11 now supersedes the
host-named assistant key for eBPFOS: the current generic template still accepts
only projected Secret sources, while the eBPFOS binding selects
`codex-auth-yunwei356-gmail-com/auth.json`. All keys in
`coder-owner-workspace-auth`, including `codex-auth.json` and
`codex-auth-will.json`, remain distinct and unchanged.

## Evidence and implementation

Pre-change evidence on 2026-09-02:

- Will is a Ready external K3s node with
  `fleet.yunwei37.com/trust=external:NoSchedule` and the protected trust label.
- `systems-dev/kernel-build` declares 8 CPU, 32 GiB memory, 128 GiB retained
  storage, and requests `devic.es/kvm=1`.
- The generic device plugin currently advertises `/dev/kvm` only on nodes with
  the existing GPU capability label, so Will does not yet advertise the KVM
  resource.
- `services/agent-duties` is Flux-managed and already references
  `coder-duty-token`; no eBPFOS CronJob exists.
- No `yunwei356/ebpfos-dev` Workspace exists at the time of this record.

Implementation is intentionally ordered: declare and validate the generic KVM
capability; publish the generic template placement option; create the dedicated
Workspace; attach the existing authorized credential through the generic
binding; migrate and verify source/dirty/Agent state; add and exercise the
supervisor; finally stop the old watchdog.

Platform deployment evidence at 2026-09-02T23:58:11Z:

- Commit `284319a6` was pushed to `origin/main`. Flux Kustomization `platform`
  reported `Ready=True`, `Healthy=True`, and applied exactly
  `main@sha1:284319a619b12dc96336c58e79736d4cd49a178a`.
- A bounded `busybox:1.36.1` audit Pod, pinned to Will with host root mounted
  read-only, verified `/dev/kvm` is a character device with mode `0660` and CPU
  virtualization flags including `svm` and `npt`. The Pod completed and was
  deleted; a follow-up lookup returned no object.
- The administrator applied the approved protected label
  `fleet.yunwei37.com.node-restriction.kubernetes.io/kvm=true` to Will. The
  Flux-managed generic-device-plugin Pod became `Ready 1/1` on Will, and the
  Ready node then reported both capacity and allocatable `devic.es/kvm=1`.
- No Workspace or supervisor was created by this platform step, and the old
  watchdog remained unchanged.

Supervisor desired-state evidence at 2026-09-03T00:08:26Z:

- Commit `8fe14fe5` added `ebpfos-supervisor` to the existing
  `agent-duties` Kustomization. The rendered CronJob uses schedule
  `*/10 * * * *`, `concurrencyPolicy: Forbid`, the existing
  `coder-duty-token`, an anti-Spark trigger placement, and only `coder ssh` to
  the dedicated Workspace runner path.
- Flux Kustomization `agent-duties` reported `Ready=True` and `Healthy=True` at
  the newer main revision `52b3bc864f6e9cdbabf03564a045ed3791327ba1`, which
  contains `8fe14fe5`. The live CronJob matches the declared schedule,
  concurrency policy, and Secret reference.
- The live CronJob remains `suspend=true`; it has not triggered a Workspace or
  assistant task. The old Will watchdog remains the only active scheduler until the
  dedicated Workspace and repository runner pass the two-path validation.

Workspace migration checkpoint at 2026-09-03T00:35Z:

- The retained 128 GiB PVC contains parent `main` at
  `6931b01becb88bdf3a40f5e5b07eff304365298e`, tracking `origin/main`, plus
  exactly the four preserved compiler/provenance dirty paths from the
  authoritative Will container. The bounded migration Pod was deleted.
- A first start proved the Deployment selected Will and declared limits of
  8 CPU, 32 GiB memory, and one KVM device. Envbuilder then failed closed
  because the repository's devcontainer is Compose-only. Commit `01d0c8a7`
  added the existing `.devcontainer/Dockerfile` selection to the external
  binding; Flux applied it. The failed Workspace was stopped normally through
  Coder, leaving the PVC retained.
- A container-local comparison that emitted only booleans established that
  `coder-owner-workspace-auth` is neither byte-identical nor the same assistant
  account as Will's auth file. The eBPFOS binding therefore keeps that Secret
  only for Git and other owner credentials; assistant uses the direct read-only
  Will host file. No credential is copied or a new authentication entity made.

Credential convergence checkpoint at 2026-09-03 UTC:

- The first operator write incorrectly replaced the existing
  `codex-auth.json` key. No Workspace was rebuilt after that write and no value
  was printed. The incident and exact correction are recorded in
  `incident-logs/2026-09-02-coder-owner-auth-key-overwrite.md`.
- Four pre-update Workspace seed files were byte-identical. The correction
  restored `codex-auth.json` from that value and added the current Will bytes
  only as `codex-auth-will.json`. Both comparisons passed without printing
  credential content.
- The current desired state removes the `host_files` contract and all
  credential `hostPath` resources from `systems-dev`; eBPFOS selects the Will
  key through the same projected-Secret mechanism as every other binding.
- A real `assistant exec` from build 17 subsequently returned HTTP 401 with
  `token_expired` and `refresh_token_reused`; `assistant login status` alone was a
  false-positive file-presence check. A bounded read-only comparison then
  proved that Will's current host `auth.json` differs from both the stale
  `codex-auth-will.json` value and the separately retained
  `codex-auth-wlandrynola-gmail-com/auth.json`, while those two stale copies
  still match each other. Refresh only the already dedicated
  `codex-auth-will.json` key from Will's current file, preserve every other key
  byte-for-byte, rebuild eBPFOS on the same PVC, and accept the refresh only
  after a minimal real `assistant exec` succeeds. If either byte equality or the
  real call fails, restore only the prior Will-key bytes and leave all other
  credentials and Workspaces unchanged.
- Correction to the immediately preceding comparison: its diagnostic container
  had dropped all Linux capabilities and could not read Will's mode-`0600`
  source file, while `cmp -s` converted that permission error into a false
  non-match. The attempted refresh then failed at the source read before any
  Secret write. A replacement read-only comparison that explicitly required
  readability proved the host file, `codex-auth-will.json`, and
  `codex-auth-wlandrynola-gmail-com/auth.json` are byte-identical. Therefore the
  authoritative Will login itself is expired; no valid value exists to sync
  automatically. Preserve all three copies unchanged and require a fresh,
  interactive login for Will's account before updating only the dedicated key
  and accepting it with a real `assistant exec`. `assistant login status` remains
  insufficient evidence.

Account-named credential correction approved at 2026-09-02T19:50:20-07:00:

- Live metadata lookup returned NotFound for
  `coder/codex-auth-yunwei356-gmail-com`; the new Secret name is therefore not
  replacing an existing object.
- The eBPFOS binding is changed to project only the new account-named Secret's
  `auth.json`. Existing `coder-owner-workspace-auth` data is not edited by this
  binding change.
- The Secret value will be created only from a successful interactive
  `yunwei356@gmail.com` assistant login and accepted only after a real model call;
  no credential value is stored in Git or emitted by validation.

Deployment evidence at 2026-09-03T03:06Z:

- Commit `a65738e7` declared the account-named binding and was pushed to
  `origin/main`. Flux `coder` applied a later `main` revision containing that
  commit, and the live binding selects
  `codex-auth-yunwei356-gmail-com/auth.json` with no reference to
  `codex-auth-will.json`.
- Interactive device authorization completed in the user-selected
  `yunwei356@gmail.com` assistant account. Before Secret creation, a real
  `gpt-5.6-sol` call at `ultra` reasoning succeeded from the Workspace's
  persistent assistant state.
- The acting agent streamed that file inside the cluster into the new Opaque
  Secret `coder/codex-auth-yunwei356-gmail-com`. Metadata validation showed
  exactly the key `auth.json`, account annotation `yunwei356@gmail.com`, source
  host `will`, and no `last-applied-configuration` annotation. No Secret value
  entered local files, Git, or validation output.
- The first `coder update` stopped the existing Deployment, then its import
  dry-run failed before creating a replacement. One ordinary `coder start -y`
  immediately succeeded as build 19
  (`6f9a0c31-78a9-4628-9948-62794240b633`) on the same retained PVC. The new
  Pod is Ready on Will with 8 CPU, 32 GiB, and one KVM device.
- Pod evidence proved the new account Secret is projected read-only, the
  mode-0600 persistent assistant file is byte-identical to the projected source,
  and a post-restart real `gpt-5.6-sol` `ultra` call returned `pong`.
- Repository validation after restart showed branch `main`, HEAD `9c3f5da`,
  and exactly the four preserved compiler/provenance dirty paths; no source
  change was made by the credential migration.
- An isolated audit of the committed `main` tree reported `iac_audit=ok`, and
  the Coder Kustomize tree rendered successfully. The shared checkout's
  unrelated in-progress files were not staged or modified.

Kimi credential convergence at 2026-09-03T03:15Z:

- Before the operation, build 19 had no active assistant, Kimi, build, or QEMU/KVM
  process. Its projected `kimi-code-lab.json` and
  `kimi-code-lab-config.toml` sources were present, while the persistent Kimi
  credential was absent and the persistent config differed from the declared
  source.
- The acting agent copied only those two already mounted sources into
  `/workspaces/.agent-state/kimi-code` with mode `0600`. No Kubernetes Secret,
  assistant credential, assistant credential, repository source, or Workspace
  lifecycle object changed.
- Exact byte comparisons passed for both source/target pairs. `kimi provider
  list` reported `managed:kimi-code`, source `oauth`, and default model
  `kimi-code/k3`.
- Workspace build 19 remained running on Will, and retained PVC UID
  `47d400e8-b7ad-4e04-b65b-693dd5440e35` remained Bound at 128 GiB.

## Validation and rollback

Before each commit, verify `main`, `origin/main`, the explicit staged path set,
`python scripts/audit-iac.py`, rendered Kustomize output, and
`git diff --check`. After Flux reconciliation, require all of the following:

1. Will still reports Ready and live `/dev/kvm` is a character device.
2. The generic device-plugin Pod is Ready on Will and the node advertises one
   allocatable `devic.es/kvm`.
3. `yunwei356/ebpfos-dev` runs on Will with the requested CPU, memory, retained
   storage, and KVM allocation; its repository and owner are exact.
4. The mounted assistant credential is read-only and a bounded authentication probe
   succeeds without printing credential content.
5. Source, Git HEAD/upstream, dirty paths, and retained Agent state match the
   pre-migration evidence; build and KVM commands execute only in the Workspace.
6. A real `ebpfos-supervisor` trigger proves that recent progress causes no new
   task, while progress older than one hour creates exactly one ultra assistant task.
7. Only after that proof, the Will-local watchdog is stopped and verified absent.

## Trigger compatibility correction at 2026-09-03

The first suspended CronJob manifest appended `--run` to the repository-owned
runner. The current runner has no `--run` option: production execution is its
default, while only `--dry-run` enables the non-launching test mode. A real Job
created from the original manifest would therefore exit during argument
validation without inspecting progress or launching assistant.

The approved correction removes only that unsupported argument. The current
value is `run.sh --run`; the proposed and applied value is plain `run.sh`. The
reason is exact CLI compatibility with the committed runner. The risk is that a
future runner could change its default mode, so validation must continue to
check the runner usage and one real Job before the CronJob is unsuspended. The
smallest rollback is to suspend the CronJob and make a forward corrective
commit; do not restore an argument the runner does not accept.

The Coder CLI update failure was separately fixed in the dedicated
`yunwei356/coder-fork-dev` Workspace. The patched client preserves existing
immutable rich parameters only for the template-version dry-run while leaving
the actual Workspace build request unchanged. The production coderd remains on
its existing version; the client-side fix does not require a server rollout.

Flux applied the corrected trigger at
`main@sha1:e75f13e295c6c662d1186aeb5ebb1ee1de120bb1`. The live suspended CronJob
then contained exactly `coder ssh yunwei356/ebpfos-dev -- <runner>` with no
unsupported argument. An approval-annotated bounded validation Job completed
and reported `event=first-observation`, `age=0`, `active=none`, `launch=0`; the
Job was deleted and verified absent. This proves the live trigger, Coder token,
Workspace SSH path, repository identity, and recent-progress no-launch path.
It does not yet prove the over-one-hour launch path, so `suspend=true` remains
the correct desired state and the old Will heartbeat remains active until that
second gate passes.

A second approval-annotated live Job observed the active repository changes as
`event=progress-changed`, reset the age to zero, launched nothing, and was
deleted. Separately, the committed runner's non-launching deterministic mode
proved the same-progress state transitions at synthetic ages 3,601 and 3,602
seconds: `would-launch` followed by `deduplicated`; an active-work case at age
3,601 reported `active` and launched nothing. These checks validate staleness,
deduplication, and active-work suppression without starting a competing Agent.
They still do not replace the approved one-real-launch acceptance gate.

Smallest rollback before Workspace creation is to remove the generic KVM
capability label and revert the desired-state additions with a forward-only
corrective commit. After Workspace creation, suspend only
`ebpfos-supervisor`, leave the Retain PVC and Workspace stopped for inspection,
and restore the old watchdog only if the new path has not assumed ownership.
Never delete the Workspace/PVC or rewrite Git history as rollback.

## Continuous scheduling authorization at 2026-09-03

The operator explicitly replaced the remaining suspended-validation state:

> “一定要确保继续干啊, assistant 计划, opencode 至少 2-3 个并行, 分别是不同的 model 作为 subagent”
>
> “禁止 `suspend=true`, 要确保继续调度, 如果掉线了的话”

The current value before this change is `spec.suspend: true`, which prevents
ordinary ten-minute schedules. The approved value is `spec.suspend: false`;
the schedule remains `*/10 * * * *`, `concurrencyPolicy` remains `Forbid`, and
the trigger continues to reuse `coder-duty-token`. No new Secret, scheduler,
Workspace, service account, or other authentication entity is introduced.

The reason is to keep the repository-owned supervisor checking and recovering
the eBPFOS Agent after a disconnect or exit. The primary assistant owns planning,
integration, Git and KVM serialization and may coordinate two or three OpenCode
coding Agents on different configured models. The runner's active-process,
one-hour progress, deduplication and backoff checks remain responsible for not
starting overlapping primary sessions.

The risk is that an unavailable Workspace, invalid runner, or authentication
failure will produce recurring failed Jobs every ten minutes. Those failures
remain visible and bounded by `Forbid`, the Job deadline and history limits;
they are repaired at the Workspace or runner rather than hidden by leaving the
schedule suspended. The smallest emergency rollback is a forward-only commit
that restores `spec.suspend: true`; it must not delete the retained Workspace,
PVC, repository state, or credential Secret.

Deployment evidence at 2026-09-03T13:00Z:

- Commit `dc0907695a4ef522cac180f80b56f80714de40c2` was pushed to
  `origin/main`. Flux reported `agent-duties` Ready with that exact
  `main@sha1` revision.
- The live CronJob reported `suspend=false`, schedule `*/10 * * * *`,
  `concurrencyPolicy=Forbid`, and the existing `coder-duty-token` reference.
- Its first ordinary scheduled Job, `ebpfos-supervisor-29807340`, completed
  successfully at 13:00:07Z. The runner reported `event=progress-changed`,
  `age=0`, and `launch=0`, so the schedule observed current work without
  starting a duplicate primary.
- Independent read-only process evidence in `yunwei356/ebpfos-dev` showed one
  active primary assistant and exactly three child OpenCode processes using the
  configured GLM 5.3 Flash, Qwen 3.8 27B, and Qwen 3.8 Flash Next models. No
  QEMU/KVM process was active during this scheduling check.

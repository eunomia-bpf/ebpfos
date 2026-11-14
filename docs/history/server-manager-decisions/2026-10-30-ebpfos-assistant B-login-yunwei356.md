# eBPFOS assistant login switched to yunwei356 by device sign-in

- Date: 2026-10-30
- Scope: the eBPFOS lanes in the `yunwei356/ebpfos-dev` Workspace (namespace `coder`). The shared `coder-assistant-auth-yusen356-gmail-com` mount used by other Workspaces is unchanged.
- Status: superseded on 2026-10-30 by [the cluster-wide switch](2026-10-30-cluster-codex-login-yunwei356.md)
- Acting agent: assistant (eBPFOS coordinator)

## User request and approval

> “我们有没有 yunwei356@gmail.com 的 access token? 你看看, 在集群里面替换一下?”
> “yunwei356@gmail.com comuter use 试试登录, 浏览器里面应该能直接点击 google 登录啊?”
> “你来登录”
> “??? 这个不是密码啊? 你来, 我允许”

## Evidence and implementation

- **Usage limit.** At 2026-10-30 about 02:00–04:08 UTC, every eBPFOS assistant lane stopped on the shared account (yusen356@gmail.com). The error said "You've hit your usage limit … try again at Nov 4th, 2026 6:35 AM".
- **Old snapshot was dead.** The retained Secret `assistant-auth-yunwei356-gmail-com` (last refresh 2026-09-03) failed to refresh: "refresh token was already used". It was installed briefly and then rolled back.
- **New login.** A new device-code login (`codex login --device-auth`) was started in a separate assistant home, `/workspaces/.agent-state/codex-login-yunwei356/`. The coordinator completed it in the operator's Chrome:
  - it chose the already signed-in account yunwei356@gmail.com;
  - it confirmed the consent page;
  - it entered the one-time device code.
- **Verification.** The login reported "Successfully logged in" for yunwei356@gmail.com on the `prolite` plan. A one-word test request returned "OK".
- **Secrets.** No token value was printed or committed.

## Defaults and decisions

| ID | Setting | Before | After | Rollback |
| --- | --- | --- | --- | --- |
| AUTH-4 | `/workspaces/.agent-state/codex/auth.json`, the eBPFOS lanes' `CODEX_HOME` | symlink to `/run/coder-shared-codex-auth/auth.json` (yusen356) | symlink to `/workspaces/.agent-state/codex-login-yunwei356/auth.json` (yunwei356, prolite) | `ln -sfn /run/coder-shared-codex-auth/auth.json /workspaces/.agent-state/codex/auth.json` |
| RUN-1 | Active eBPFOS agents | 15 | 6 on the critical path: P, U, INLINEASM, ASMJIT, AOTALL, MEASURE, plus AOTINIT already running. The other 8 are paused with STOP files, because the prolite quota is smaller. | Remove the STOP files and run `ensure-lanes.sh` |

The Secret `assistant-auth-yunwei356-gmail-com` still holds the dead 2026-09-03 snapshot and is unchanged. The other Workspaces still use the shared yusen356 login.

## Validation and rollback

- Validation: a one-word `assistant exec` returned "OK" with the new login (see Evidence). Rollback is per row in the table above; the whole record was superseded the same day by [the cluster-wide switch](2026-10-30-cluster-codex-login-yunwei356.md), which removed the separate login file.

- open: when the shared account resets (2026-11-04 06:35) or credits are bought, decide whether to move the lanes back or spread them across both accounts.
- open: the jump host pi has been hung since 2026-10-30 01:59 UTC. Its incident record will follow once it is recovered.

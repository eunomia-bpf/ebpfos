# The guest PATH selected a wrapper instead of the tested executable

A command name or linked fixture wrapper can select a different implementation inside the guest. A host check of a command name does not establish the path the guest will execute.

## What happened

The [2026-07-28 FxMark preflight](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-fxmark-fast-path-preflight-v1-failure.md) failed at its first BPF inventory: the host selected /usr/local/sbin/bpftool, but the guest selected a distribution /usr/sbin wrapper that required an absent 7.1.0-rc7 package. It produced an empty inventory after the affinity barrier. The repair passed an explicit copied runtime binary. Raw `results/experiments/fxmark-fast-path-preflight/20260728T-fxmark-fast-path-preflight-v1/`; no patched condition or mechanism result was obtained.

The [October 21 sealed-alias exec control](../../experiments/rt-live/exec-sealed-views-20261021/analysis.md) initially called the fixture’s wrapped `execv`, which reran earlier state-changing controls under `RT_PAGE_READER` before executing its new child. Native parents could not drain successful children; the intended child records were empty. The corrected child calls `SYS_execve` directly, preserving the selected process version across a real exec without re-entering fixture setup. Failed and corrected KVM outputs remain in `results/rt-exec-sealed-views-20261021-01/`; this is test transport repair, not a verifier or runtime change.

## Root cause

The older runner depended on environment-specific command resolution. The newer child transition called a public fixture wrapper and re-entered stateful setup instead of directly executing the child image.

## Options and trade-offs

Relying on PATH is convenient but may choose wrappers or incompatible installations. Passing the intended executable costs small packaging effort; its real dependencies still need to exist. Inventing an empty inventory masks failure. This is setup, independent of Linux behavior, stock verifier admission and runtime speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual tested scope. The old path-view implementation was retired; this is historical evidence rather than present compiler completion.

## Notice it early

Inspect the executable actually invoked inside the guest and its first stderr. Test launch with the guest environment, rather than only the host shell.

The [October24 native-record comparison/CSV](../../experiments/v-linking/native-record-data-20261024/analysis.md) finds glibc adjtimex issuing clock_adjtime(0), while the pinned kernel lacks CONFIG_POSIX_TIMERS and that syscall. Two original-baseline attempts stop before any generation switch. The workload uses SYS_adjtimex directly; retained wrapper disassembly and successful KVM show the configured real syscall and original native reset sharing the same NTP record. This is a workload route repair, with no kernel configuration or verifier change.

The 2026-10-24 scheduled WK census failed before compiler construction because a directly launched experiment script could not import `tools`. The shared supervisor now supplies the repository on `PYTHONPATH`; a real script outside the checkout reproduces and checks this case. The [launch analysis/CSV](../../experiments/wk-whole-kernel/link-census/20261024T195946Z/analysis.md) retains the failed launch and active retry without counting pending links.

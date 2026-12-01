PCTX's loader fix preserves libbpf's builtin program type, attach context and
sleepability. Its new per-program callback adds component metadata after normal
section preparation. The legacy `component/` section retains native BTF target
arguments. AOT export now uses that same path, without forcing syscall contexts.
No guest verifier change is needed.

MEASURE owns the completion comparison: use the same current compiler inputs and
contracts for individual and component loads. Compare the individual accepted
set against every resident component copy, retaining real rejected contexts.
Do not reuse the incompatible historical populations as an acceptance oracle.
This workstream has run only focused unit and KVM controls and has no coverage result.

The current AOT fixture `native_result_control.bpf.c` now declares `syscall`
explicitly. `native_result_control.c` and the shared pending `run_control.c`
no longer assign a loader-wide type. Other purpose-built test entries also
need to declare their real section instead of depending on a type override.

The loader changes landed as kernel `86dd851f57` (published) and parent
`4a9e00eb85` (local main). The parent pull cannot rebase the shared dirty
checkout; its direct push fails because HTTPS credentials are unavailable.
Raw `parent-pull.log` and `parent-push.log` are retained in
`results/pctx-program-context/`. No foreign work is stashed or reset.

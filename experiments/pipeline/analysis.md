# Pueue 4.0.4 behaviour probe

Question: which recovery, scheduling and notification behaviours can the thin
queue wrapper use directly? This is the real installed Pueue daemon and client,
not a mock scheduler. It does not establish rung acceptance.

The committed `pueue_probe.py` provides probe, task and callback modes. Its first
execution used commit `440985165f5f8a84b17162e361fdf4bb055e121d`; the completed
recovery probe used `c3ac9a3691dc469f1920145f09a79bd48287c03e`. The binaries are
`pueue 4.0.4` and `pueued 4.0.4`, installed through the existing Dockerfile pin.
Config, socket and state were isolated under `/workspaces/store/pueue-probe`;
no production daemon or rung process was signalled. FIFO events and gates
established task/callback order. The probe daemon was stopped at the end.

## Observed behaviour

| Operation | Actual result | Wrapper implication |
|---|---|---|
| SIGKILL daemon with one running and one queued task | On restart the former running task was `Done/Killed`; queued task remained `Queued`; heavy group was `Paused` | Recovery must explicitly restart interrupted work and resume its group |
| Original process after daemon loss | Same original task PID remained present and emitted its completion only after the probe released its gate | Requeuing alone can duplicate surviving work; the production worker's per-key lock must cover the complete job |
| Restore notification | No callback event for the automatically restored `Killed` task appeared before the first probe ended | Do not treat daemon recovery as guaranteed delivery of that task's completion callback |
| Explicit recovery | After original task completion, `restart --in-place 0` followed by `start --group heavy` completed both restored tasks and delivered their success callbacks | These native operations supply recovery; this probe deliberately settled its original task before restarting |
| Native priorities | Submitted low=0, high=20, middle=10 while group paused; actual start order was high, middle, low | Native priority scheduling supplies the required order |
| Callback after restart | New task 2 completed and its actual callback process wrote `Success`, exit code `0` | Callback executable dispatch works after restart; lane wake integration remains separate |

Raw results are `results/pipeline-pueue/` for the first observation and
`results/pipeline-pueue/recovered/` for the completed probe. They retain command
transcripts, before/after JSON state, daemon logs, and event timestamps/PIDs.
Task environments are omitted from exported state and transcripts. A first
raw read accidentally included inherited credentials in local operator output;
that reporting defect was corrected before any report was committed. There is
no evidence of external disclosure, and no credential or availability change
was made.

The first probe started at 03:49:01 UTC and ended after its diagnostic wait
reached 30 seconds because the restored group was paused. That was an observed
native restore state, not a production job timeout. The next committed probe
explicitly recovered the group and ran from 03:52:24.853 to 03:52:40.922 UTC.
The requested one-hour window from 01:41 to 02:41 UTC was missed; no within-hour
completion is claimed.

## Limits

This establishes actual isolated daemon SIGKILL/restart behaviour, native
priority order and callback execution. It does not establish container restart
behaviour, callback delivery through the assistant adapter, production per-key lock
recovery, source snapshot integration, or any rung A/B verdict. The running old
rung was untouched; its numbers are not accepted as the new pipeline's result.

## Generic commands and unattended recovery, 2026-11-05

Implementation `4be3b5b1a5` adds `tools.jobs submit --heavy|--light --lane NAME -- COMMAND...`,
with `--cwd` selecting the caller's current tree or an existing snapshot. Pueue
continues to own groups, priorities, scheduling and completion. Every newly
submitted wrapper runs under `prlimit --as=21474836480:21474836480`, inherited by
the command and its children; the heavy group still has one slot.

The reported Rust backtrace was reproduced by the expected pre-start client
status probe when no configuration/socket existed. The client printed
?Backtrace omitted? and startup then succeeded; no daemon panic was reproduced.
Only these availability probes are now quiet. Actual daemon launch and recovery
errors still fail, and daemon output remains in `pueued.log`.

The committed adapter probe `8d4af9566e` ran real light and heavy commands with
Pueue 4.0.4. It verified both soft/hard limits and inheritance into a child,
mapped 16 GiB successfully, and observed an attempted 21 GiB mapping fail
without consuming that amount of physical memory. It refused a duplicate
pending key. After killing only its isolated daemon and task process group,
the probe invoked the same `tools.jobs start` used by the coordinator's
restart hook: the same task ID ran again and the normal callback published its
successful receipt. Both cold and stale-socket starts completed without stderr.
Raw receipts and command output are under
`results/pipeline-pueue/command-recovery-20261105/`. The isolated daemon was
stopped afterward; production jobs were untouched.

This is automated daemon/worker-loss recovery, not another container restart or
a complete rung acceptance. Task 3 did resume after the actual container loss,
but that startup was manual; it later failed at export A. The coordinator's
existing restart hook now starts the daemon, and a full unattended container
restart plus rung A/B acceptance remains unproven.

## Export failure differential, 2026-11-05

The same real task-3 batch-000, driver, prepared objects, pools and original
kernel image were replayed with guest package `a5a0a0b9bdae39145e06a4df1be154fc229badf6`
(the parent of `a7dc517ece`), then guest package `ce64deeabc`. Both launched,
returned an output archive, and exited with `run kernel fault`. Both kernel
transcripts identify a NULL read at address `0xa8` in
`do_check_insn+0x811/0x2b70`. The saved Native image maps that site through
`btf_type_by_id` and `native_callable_proto` to `check_callx`.

This establishes an older kernel cause for task 3's reported transport failure,
independent of the guest deduplication. It does not establish that the repaired
engine passes: task 5 instead timed out without guest completion. Task 5 was
stopped after its first observed failed batches; subsequent export scheduling
now stops at the first failed batch. No Source, preparation or pools were
recompiled. Raw comparison and serial/kernel transcripts remain under
`/workspaces/store/replays/rung1-guest-before-after/`. A follow-up uses the older
guest with the repaired engine and samples its existing exporter progress and
kernel stack to serial, preserving the exporter's exit status and inputs.

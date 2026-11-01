# Retained production-transaction recovery

## Question

Can an explicit retry reopen retained work after an external interruption, preserve the failed attempt, reuse successful phases and continue through actual production KVM load/export?

## Setup

The initial matching network Source command failed after its `units` child received SIGKILL9. Its producer exit is 1; A also exited 1 and B never ran. The cgroup OOM-kill counter increased from 0 to 1 while memory was low and a separate component catalog held memory. These observations establish a resource interruption, not a backend emission refusal or a proven compiler-code regression. The original command, stdout/stderr, status, partial Source receipts and metrics are retained under `results/rung2-network/current-v6/source-oom-failure/`. Original inputs and completed unit/cache products remain intact.

The existing A function could not reopen its retained build directory. The existing shared `run_step` helper also treated a failed same-command receipt as terminal on explicit resume, even after its external blocker disappeared. The fix stays in these existing functions: reopen the retained directory, skip matching successful steps, and archive then execute a failed step when explicitly invoked again. Each new failure still stops its caller. No retry loop, function-selection rule, kernel change or Linux call-path check was added.

The existing orchestration unit now covers a pre-existing work directory, a failed step, removal of its external blocker, preservation of that failure, and reuse of its completed predecessor. The existing shared-helper unit covers the same command after an external repair. No new unit item was added.

The real KVM control uses the same A function and an actual retained network Source input, `trace_raw_output_initcall_level`, from the interrupted corpus. The qualified v6 profile packages and binds that input through the existing production tools. A controlled unavailable host step then exits 7 before export. An explicit retry reuses the successful preparation/binding receipts, archives that failure and runs the current production exporter against matching Linux 7.1.8 network Native42. The VM uses KVM, host CPU and 2048 MiB RAM. Its raw output is `results/rung2-network/current-v6/recovery-kvm/verification-kvm/`.

## Results

| Check | Result |
|---|---|
| Existing recovery units before the fix | Fail: retained-directory error and failed-command resume refusal |
| Existing focused orchestration units after the fix | Pass |
| Existing shared measure-helper unit module | Pass |
| Controlled host-step failure | Exit 7, preserved in `3-previous-000/3-status.json` |
| Successful preparation and binding after explicit retry | Original successful receipts unchanged |
| Actual KVM guest and production export | Both exit 0 |
| Actual Source program load | Trusted load 0 after ordinary verifier -13 |
| Actual JIT/export result | Both error fields 0 |
| Focused KVM control | Pass, 6.159903 seconds |

## Limits

The focused body is loaded and exported, not invoked. No partial-rung image was built. This control qualifies transaction recovery; it does not establish a full network-rung A/B pass, fix extractor memory use or attribute the resource interruption to a compiler commit.

After the catalog ended and available memory recovered, IMAGE started one explicit full recovery with the same Source command, profile, output and shared cache. That recovery uses the retained products and existing A/B pipeline. Its result remains separate from this focused control; full rung-2 A/B is incomplete.

## Conclusion

The existing production runner now resumes retained transactions without discarding successful preparation or hiding an earlier failure. Focused host controls and actual KVM load/export pass. The full network Source recovery continues separately.

# Corrective profile dependency: retain the shared sampler diagnostics

Named defect: profile2049 sampler ended at114.330880845s before the
429.990082876s host BUILD window and reported incomplete_qmp_stream. The
shared sample_rips already captures OSError/RuntimeError into its optional
diagnostics mapping,but profile_application did not pass that mapping,so the
actual transport error was discarded. The run remains invalid; no timeout
cause is asserted from its missing diagnostic.

Repair is only to pass the existing diagnostics parameter and retain the
mapping under sampler_diagnostics in kernel-profile.json. No new observer,
retry,timeout,budget,interval,validity rule,grant,verifier or image change.
Existing RIPs/status/sampler cost fields and original failure classification
remain. No extra test suite or image compilation. Python syntax parsed.

One corrective diagnostic profile uses the original command/settings from
plan.md with a new raw name,20261127-verify-linux-kernel-agent-profile-qmp-diagnostics.
This is necessary dependency work for the requested full-build hotspot
profile,not a new timed effect cohort or an independent scientific result.
If the same early exit recurs,the retained actual error guides repair; do not
label an invalid prefix complete. If it covers the build,report the full
profile and its all-vCPU mixed-attribution limit. Retain2049 and both completed
negative timing cohorts unchanged. No retiming/no quiet-host selection.
First-profile elapsed anchor stays2026-11-27T12:52:56.768135562Z.

Command: sh experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/run-profile-qmp-diagnostics.sh
Queue VERIFY/kvm8GiB reference/12GiB AS. Same Native2GiB4vCPUhost0-3,
linux7.1.8 tinyconfig+make-j4vmlinux,original disk and matched build cgroup,
original3peer services and switch diagnostic,0.1s interval/3600s observer ceiling.

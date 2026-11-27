# Agent-led full Linux kernel build optimization (VERIFY, 2026-11-27)

Coordinator12:41Z assigns this continuation to VERIFY as the coding agent.
RQ7 asks whether scoped kernel versions meet a real application's need; RQ5
asks what admits or refuses the versions. The tested question is whether
profile-guided, behaviour-preserving C versions of the build's actual kernel
hot paths reduce full Linux build time while preserving integrity and normal
publication/restoration. Positive results demonstrate a scoped agent change
on this workload; rejected/negative/inconclusive versions bound that attempt,
not the overall thesis. Role: supporting application evidence, with the first
kept real build improvement the target. Earlier1448 profiles were Linux tools/
lib/api, not the requested full kernel; coordinator1875 cohorts2011/2026/2048
already cover their version and are not repeated.

## Profile first

Reuse application_cases.py --profile-kernel, which delegates to the shared
profile_application and tools/kvm_guest/rip_sampler.py. One real guest profile
uses the existing Native image,2048MiB/fourvCPU, host CPUs0-3, and the official
linux-7.1.8 workload disk:
/workspaces/store/linux-build-workload-20261127/workload-data.ext4.
The installed guest toolchain runs the existing tinyconfig then make -j4
vmlinux recipe in the same writable overlay. No eBPFOS kernel, image, Native
or toolchain build occurs. The guest kernel build is the measured application.
The existing nginx/Redis/PostgreSQL peers keep their normal settings.

Sampling interval0.1s, all four vCPUs; start on BUILD_START, stop on BUILD_END
or the existing sampler's3600s observation budget. The budget is an observer
ceiling, not a benchmark duration. Preserve raw RIPs, runtime kallsyms,
image-based symbolization, observer timestamps/status/cost, build returncode/
ELF validation, guest output and host contention. Report each function's
samples/all-vCPU samples and samples/resolved kernel samples, with user/unknown
and idle samples explicit. This is a co-run guest profile, not PID-filtered
build attribution, and instrumented build time is not an effect estimate.
Select candidate functions using the observed ranking and their actual source
paths/semantics; do not presume service-dominated samples belong to the build.

Profile command from repository root:
python3 experiments/usecases/uc1-specialized/application_cases.py
 --tree /workspaces/store/trees/edit-loop-native --image native
 --run 20261127-verify-linux-kernel-agent-profile
 --switch-application build --scope-from-start --load-verified-tiers
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build
 --build-workload linux-kernel
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4
 --profile-kernel --duration 3600 --switch-diagnostic switch-run
Use tools.jobs --kvm --lane VERIFY,8GiB memory reference,12GiB inherited AS.
Raw: tree/raw/usecase-applications/20261127-verify-linux-kernel-agent-profile.

## Versions and decision rule before any candidate timing

For profile-selected top candidates, preserve C behaviour on all inputs.
Document the exact semantic argument, workload rationale and source delta.
Use the existing prepare.py single-component producer, keeping the frozen
image/kernel/toolchain and original source identity. Run the existing item19
ordinary/site provenance path on every proposed version. Record its real
verdict, open premises and refusal; no grant, contract or check is added.
Publish only admitted versions to the build's own matched cgroup, using the
1875 command form above with its package, no profiler/debugger in timing.

Each admitted version has one five-pair cohort, alternating control/candidate
order through the existing --switch-pairs5 implementation. The unchanged image
function is the control. Both variants use the same full guest build cgroup,
workload disk, guest memory/vCPUs, service peers and frozen benchmark settings.
Primary metric: build wall seconds. Keep when the median of five paired
candidate-minus-control build times is below0 and existing integrity and
publication/restoration checks pass. Preserve service p99/errors, all actual
integrity phases, host load/runqueue and failed/partial rows. No all-pairs,
percentage, quiet-host or zero-request-error condition is added. An incomplete
cohort stays incomplete; a rerun needs a named bug. A failed cell does not
justify dropping it. No repeat of coordinator1875/LLVM/npm cohorts.

Track each proposed version through source/producer/ordinary/site verdict,
published/refused status, five paired differences/decision, service tails and
integrity. Use the native queue's first profile job start as the elapsed-time
anchor to the first kept cohort completion (setup included); if there is no
kept gain, report the observed elapsed boundary rather than a fabricated time.
Commit/push each actual step. The existing experiment analysis/versions CSV
carry the results; paper draft, design and published coverage numbers stay.

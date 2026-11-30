# LTP AOT execution observation, job 2526

RQ1. The retained 214-case LTP suite completes and supplies 2,260 sampled
RIPs in 565 rounds over 57.597261 seconds. Exactly 160 census definition
names are observed. This is an instrumented AOT-only execution population;
the original Native/AOT 214/214 differential result remains separate.

| Observation | Result |
|---|---:|
| Cases with an AOT exit result | 214 / 214 |
| Exit codes matching their original AOT case | 214 / 214 |
| Samples / rounds / samples per vCPU | 2,260 / 565 / 565 |
| Observed census definition names | 160 |
| Samples in definitions / other image text / without a text symbol | 1,483 / 391 / 386 |
| bpf_stats enable / collector return | 0 / 0 |
| Counter snapshots / observation errors / positive registered names | 58 / 0 / 0 |
| Frozen-build CC / LD / AR | 0 / 0 / 0 |

The suite has 200 exit-0, one exit-1, one exit-139, five exit-2 and seven
exit-32 outcomes, all retained. Matching exit codes do not establish that
every case passes or that every verdict line is identical. No new Native
arm or differential comparison is claimed. The complete test output,
per-case exits and counter snapshots accompany this record.

The existing QMP sampler reads all four vCPUs every requested 0.1 seconds.
Both suite markers are observed, and no sampler error is recorded. Host
receipt of those console markers bounds the window, retaining UART and
scheduling uncertainty. Each vCPU has 565 observations. Idle and telemetry
threads are included: default_idle accounts for 1,006 samples, so the counts
are neither a per-case coverage result nor a frequency profile. This path
does not explicitly stop all vCPUs for a coherent snapshot.

A host reread places all 1,874 symbol-mapped RIPs within executable sections
of the frozen AOT image. The remaining 386 addresses lie between 0x401fde
and 0x48561a, outside those sections. No sample or reported count is changed
by this check. The observed 160 names are a finite lower bound in the
31,692-name definition census, not a complete execution total.

The registered-program counter interface has zero positive names and leaves
the complete static-AOT total null throughout. That does not contradict the
160 definition names observed through RIP sampling. Raw per-vCPU registers,
timestamps, addresses, sampler diagnostics, guest archive and serial remain
available for independent reduction. No kernel, image, Native, component,
tool or test binary was compiled. Original parameters and differential
numbers remain unchanged.

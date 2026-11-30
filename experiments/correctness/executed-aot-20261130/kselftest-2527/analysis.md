# kselftest AOT execution observation, job 2527

RQ1. All 125 retained tests leave AOT exit results. Sampling retains 20,424
RIPs and observes 132 census definition names. The sampler also records one
terminal Broken pipe error. That error remains part of the observation; this
run is not replayed to obtain an error-free sample window.

| Observation | Result |
|---|---:|
| Cases with AOT exit results / matching their original AOT exit | 125 / 125 |
| Attempted sampling rounds / complete four-vCPU rounds | 5,107 / 5,106 |
| Samples / samples per vCPU | 20,424 / 5,106 |
| Sampling wall seconds / requested interval | 522.449656 / 0.1 s |
| Observed census definition names | 132 |
| Samples in definitions / other image text / without a text symbol | 18,673 / 1,045 / 706 |
| bpf_stats enable / collector return | 0 / 0 |
| Counter snapshots / counter observation errors / positive registered names | 508 / 0 / 0 |
| Frozen-build CC / LD / AR | 0 / 0 / 0 |

Both suite markers are observed. The 5,106 returned timestamps each contain
all four vCPUs; one subsequent attempted round has no returned observation.
The retained marker booleans do not establish where that terminal error lies
relative to the guest's end marker. It is not silently classified as a benign
shutdown or counted as a complete round. The returned 132 names remain a
valid finite observation, with the error and unknown sampling boundary kept
beside them.

The exit distribution is 70 exit-0, 36 exit-1, six exit-4, one exit-134,
nine exit-143 and three exit-139. Every per-test exit matches the original
AOT record; these are not 125 passing tests or a new Native/AOT equivalence
comparison. Full verdict output, failures, skips and signal exits remain in
the guest archive. The original 125/125 differential result is unchanged.

A host reread places the 19,718 symbol-mapped RIPs within executable sections
of the frozen AOT image. The 706 remaining addresses lie between 0x401970
and 0x7fbacddfea04, outside those sections. No sample or reported definition
count changes in this check. default_idle contributes 17,959 samples: idle
vCPUs and guest telemetry are included, so these counts do not describe
per-test coverage or a frequency profile. The plain QMP path does not
explicitly stop all vCPUs for a coherent snapshot; host-received console
markers also carry UART and scheduling uncertainty.

The registered-program counter interface has zero positive names and leaves
the complete executed static-AOT total null. That interface limitation does
not turn the 132 observed names into zero executed definitions. Raw per-vCPU
registers, timestamps, addresses, sampler diagnostics, counter snapshots,
guest archive and serial accompany the result. No image, kernel, Native,
component, tool or test binary was compiled. Original test commands, the
40-second per-case timeout and two-GiB/four-vCPU guest remain unchanged.

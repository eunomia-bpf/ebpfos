# Upstream component preparation

Question: does the widened upstream pool produce a complete different implementation on the frozen isolation image?

The existing producer discovers59 component roots/holders and115 source functions in drivers/net/virtio_net.c. It emits101 baseline entries with an empty compiler-native exception list. The selected v7.2-rc1 source passes the image-header syntax probe and changes `virtnet_poll` on the application RX path. Image data, headers, configuration and compiled tools stay in place. [results.csv](results.csv) preserves actual producer attempts and their raw trials.

|Job|Candidate source units|Outcome|
|---|---:|---|
|1949|114/115|The shorter upstream body moves an initstub's generated line identity; composition reports its missing unit.|
|2022|115/115|Preserved source line identities recover the initstub; composition reports a `mutex_lock` source-type mismatch in `virtnet_free_queues`.|
|2027|115/115|Default declaration-witness frontend capture still encounters the same source-type mismatch.|

The candidate declaration loses source-prototype information in its per-function lowered unit, while the retained provider has the C `struct mutex *` prototype. The frontend capture repair keeps genuine declarations; it does not relax or bypass the frozen linker. The mismatch remains an observed compiler boundary. All discovered candidate members remain included; a partial subset or unchanged-body unroll control is not called a whole driver replacement. There is no completed candidate package, live replacement or application-performance result yet.

The1949 catalog scan takes41432.59s (41709.84s wall for the discovery stage, observed busy cores1.008 despite a24-worker pool). Completed catalog and baseline data are reused by2022/2027. Source-splice line restoration is covered by the existing focused node in2017; declaration command construction is covered in2026; both pass. Compiler tools and image products are kept unchanged. The result concerns the experiment adapter and current frozen tool capability, not a new verifier refusal. Worker CC/LD/AR labels are0/0/0; these labels coexist with the explicitly authorized candidate-component C compilation.

Ext42025 was replaced after the parallel root-reader qualification;2051 completed the858-root/692-component discovery in142.62s, then aborted in super.c on a function typedef witness. [The extractor report](../../usecases/component-composition/extractor-20261123/analysis.md) identifies fs_param_is_gid and six related declarations, corrects typedef handling, qualifies618/618 prior outputs and resumes2075. The scheduler/timer scope control2077 uses its own source roots; the ext4 root catalog is not a whole-image catalog. Native/AOT application pairs already published remain their original cohorts. Missing coding-agent/build payloads remain a separate limit.

## Corrected cross-subsystem outcome, November23

The earlier frozen-boundary attribution above is historical and withdrawn.
The exact candidate-path image control2163 reproduced259 failures. The units
extractor had dropped genuine extern C prototypes; fixing that tool fault
and two promoted ext4 names gives618/692 composed components and74 failures
in2166, and actual upstream2173 gives660 entries/74 failed components.

| Subsystem | Job | Source functions emitted | Baseline entries | Candidate entries | Candidate producer-failed components |
|---|---:|---:|---:|---:|---:|
| ext4/page-cache | 2075 | 841/843 | 840 | 447 | 257 |
| ext4/page-cache, prototype/name repair | 2173 | 843/843 | 840 | 660 | 74 |
| virtio-net, same prototype repair | 2198 | 115/115 | 101 | 101 | 0 |

Virtio-net's old mutex refusal disappears through the repaired producer.
The old2027 abort left its candidate aggregate unrecorded; it was never zero.
Further ext4 same-image control2202 composes640/692, with52 failures after
private-literal and bound-kernel-storage fixes;48 retained source-prototype
failures still use a stale copied host header, three ABI failures and one
private string failure remain. Job2218 refreshes the edited header in the one
existing host linker build, then representative components are diagnosed.
None of these identity failures is called a real release difference.
The kernel/Native/AOT and application binaries remain frozen.

Real virtio network controls2203/2205 complete through actual device RX/TX.
Whole-candidate global arms2204/2206 reach live1 then time out; hardware
diagnostic2217 is queued. ext4 partial-package application2185/2186 attempts
fail at loading/publication and provide no successful throughput figure.
See ext4-2173, ext4-identity-20261123 and virtio-2198 reports for exact limits.

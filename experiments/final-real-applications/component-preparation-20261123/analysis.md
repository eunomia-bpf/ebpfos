# Upstream virtio-net component preparation

Question: does the widened upstream pool produce a complete different implementation on the frozen isolation image?

The existing producer discovers59 component roots/holders and115 source functions in drivers/net/virtio_net.c. It emits101 baseline entries with an empty compiler-native exception list. The selected v7.2-rc1 source passes the image-header syntax probe and changes `virtnet_poll` on the application RX path. Image data, headers, configuration and compiled tools stay in place. [results.csv](results.csv) preserves actual producer attempts and their raw trials.

|Job|Candidate source units|Outcome|
|---|---:|---|
|1949|114/115|The shorter upstream body moves an initstub's generated line identity; composition reports its missing unit.|
|2022|115/115|Preserved source line identities recover the initstub; composition reports a `mutex_lock` source-type mismatch in `virtnet_free_queues`.|
|2027|115/115|Default declaration-witness frontend capture still encounters the same source-type mismatch.|

The candidate declaration loses source-prototype information in its per-function lowered unit, while the retained provider has the C `struct mutex *` prototype. The frontend capture repair keeps genuine declarations; it does not relax or bypass the frozen linker. The mismatch remains an observed compiler boundary. All discovered candidate members remain included; a partial subset or unchanged-body unroll control is not called a whole driver replacement. There is no completed candidate package, live replacement or application-performance result yet.

The1949 catalog scan takes41432.59s (41709.84s wall for the discovery stage, observed busy cores1.008 despite a24-worker pool). Completed catalog and baseline data are reused by2022/2027. Source-splice line restoration is covered by the existing focused node in2017; declaration command construction is covered in2026; both pass. Compiler tools and image products are kept unchanged. The result concerns the experiment adapter and current frozen tool capability, not a new verifier refusal. Worker CC/LD/AR labels are0/0/0; these labels coexist with the explicitly authorized candidate-component C compilation.

Ext42025 remains in its independent full catalog discovery. Its full output is retained for the later scheduling/timer same-source scope control; repeating the catalog is unnecessary. Native/AOT application pairs already published remain their original cohorts. Missing coding-agent/build payloads remain a separate limit.

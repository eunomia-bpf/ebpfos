# Process-scoped block index lookup

Question: can a version of the retained guest's block completion function finish
a five-level lookup for one process, without sending intermediate nodes back
through that process, while other processes keep the image function?

The coordinator's November 27 05:42 task refers to the operator's application
question recorded in 7b18ac8363 and approved case study 1. This experiment uses
the existing Native image and virtio block device. It builds only a userspace
reader in the one shared workload output. Kernel, image, Native, toolchain,
measurement settings, design files and paper files retain their existing state.

[XRP](https://www.usenix.org/conference/osdi22/presentation/zhong) traverses index
reads through a patched NVMe completion hook. Its
[BPF-KV source](https://github.com/xrp-project/BPF-KV) uses a patched kernel for
that path. Here a small reader avoids that dependency and supplies a disclosed,
fixed format: 4096-byte nodes, 16-way branches, five levels, 2,097,152 keys and
64-byte values. The fixed 4096-key sequence uses root replicas carrying the
query key; lower index/leaf nodes are shared. This is a bespoke workload.

The ordinary O_DIRECT traversal generates the value oracle outside the target
cgroup. Each measured result is compared byte for byte against its oracle
record. Four workers use the same key sequence in both modes. Completion mode
expects a leaf from its initial read and reports an error when no offload runs.

First record the actual Native completion entry during this workload with the
existing finite debugger observer. Record task identity, preemption state and,
where the entry receives a request, its sector, length and flags. These pauses
are diagnostic only. The rules in kernel_rule.c fill process/cgroup context
only in task context, and rule_tasks.c selects the current task's saved view;
request-origin binding must therefore be established from the actual path.

| Step | Result |
|---|---|
| Workload source and fixed inputs | Prepared; no execution result yet |
| Completion entry and context | Not run |
| Changed component and ordinary/site admission | Not produced |
| Five-pair throughput/p99 cohort | Not measured |

After entry evidence, use the existing single-component producer and ordinary
and standalone site admission. Publish only in the key-value cgroup, preserving
other processes' image function. The one cohort has five control/candidate
pairs, 65,536 lookups per arm, throughput as its own primary metric and p99
beside it. Keep when the median paired candidate-minus-control throughput is
positive and integrity/publication/restoration checks pass. Preserve every arm
and error; add no all-pairs or percentage condition. No benefit is claimed
before changed execution, exact values and the complete cohort are recorded.

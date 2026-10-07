# Whole-image type rules

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Full x86 barriers to system SC fences; late BPF exchange uses one initialized four-byte word per function | Pending WK's full-run comparison | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or forty-word state differences |

Applied to all **20,965 IR bodies** from canonical IR in place: **374 barriers
in 223 functions**. Early output is byte-identical to the previous rule;
scratch storage drops from **1,496 to 892 bytes** in aggregate. Functions with
multiple barriers keep every exchange; the largest has eleven. Core examples
include `process_srcu`, `tracepoint_probe_unregister` and console paths.

WK's pipeline uses `ebpfos-hardware-fences` before optimization and
`ebpfos-bpf-fences` after its final optimization. The same whole-image plugin
re-emits the executed representative object byte-identically. Both stock
loads process 358 instructions at the unchanged 1,000,000 limit. The canonical
guest admits that object but test execution returns `-524`; paired execution
uses the existing image `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Host regression: 200,000 comparisons, zero differences; unsupported forms
and weaker/single-thread fences remain explicit.

Reproduce the whole-image transformation with `run-whole-fences.py --input
/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc --plugin PLUGIN --work WORK
--out RUN`. Raw commands, per-function counts, compiler controls, the failed
canonical execution request and separate native/eBPF guest logs are retained
in the compressed run cited below. No canonical IR, BTF or image is copied.

Raw archive: `results/v-whole-fences-20261007.tar.gz` (164 files), SHA256
`e6b7704335140c8cf63993331b7b3bf4f126976e6b7ccde7b9ef7829baf28540`.

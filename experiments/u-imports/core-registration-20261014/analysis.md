# Core proof-service registration diagnostic

Raw evidence: `results/u-core-registration-20261014/`. [Key data](data.csv).
This work adds no compiler or kernel rule. P's kernel commit `00643093e`
already repairs the ordinary kfunc registration-table cardinality failure;
U's overlapping, uncommitted service-hook change was removed after checking
that both edited files still matched the measured source snapshots.

The measured candidate moved existing ordinary proof services to the common
registration hook and retained their program-context restrictions. It added
no instruction descriptor and changed no verifier budget. Paired KVM boots
used the retained `/var/tmp/sc-native-inline-cr4-20261012/image` object tree,
the same 241-entry native declaration file from P's retained image, and the
same rebuilt native objects. The candidate additionally changed only
`koperation.c` and its frame-address declaration header. These are rebuilt
diagnostic images, not P's published image or the current kernel HEAD:

| Arm | bzImage SHA256 | Core initializer |
|---|---|---|
| Before | `caa17f8197674c3298a50cae58ea624bcfc96a1d56c12d3363d028d940eddbd8` | `-E2BIG` (-7), 863 microseconds |
| Candidate | `5e089ae338848873bb3c1316b06983b1b1fd48caa6283dff61ecc418169008f0` | 0, 742 microseconds |

Both guests used KVM, four CPUs and 1 GiB. The candidate admitted existing
bit64, flags-read and fence controls in syscall and marked component
contexts. The three unmarked raw-tracepoint controls rejected. Only syscall
controls executed: the stack bit test returned 1; flags-read and fence
wrappers returned 0. This verifies registration and context handling for
those controls, not original Linux-body admission or a native differential.
The SCHED_CLS probes failed with EINVAL and empty logs because this image
does not build networking; they supply no permission-policy evidence. The
old harness's expected column and always-zero process exit are not verdicts;
the CSV records each actual load and run result.

The entire **38-function greedy_80 registration group** compiled in both
arms and received 76 scoped load attempts. However, its retained prepared
source already contained calls lowered against WK's older image. Rebuilding
the binding metadata did not replace those embedded IDs. In the candidate,
ID 32030 names `bpf_is_async_callback_calling_insn`, whereas the old input
used it for `bpf_ebpfos_kop_user_access_open`. The comparison is invalid for
admission attribution. All 76 original-body CSV rows are marked
`invalid_image_binding`; **zero newly admitted functions are claimed**.
The retained object receipts and failures are preserved rather than
reclassified as semantic regressions. A future comparison must regenerate
source calls against the selected image before lowering them.

Compiler commands, control source, candidate source and readback scripts
are compressed beside the raw receipts. Four incomplete image-build attempts
and the initial boot without initializer tracing are setup diagnostics;
they establish no execution result. No raw result is deleted by this step.

The committed loop work remains the active compiler result: the 71-function
group gained four named bodies and three complete loads across
`9b75d80de` and `29ab7fd5f`, pending a containing WK run. The allocator
closures still stop on nullable metadata-pointer arithmetic:
`pcpu_next_md_free_region` at instruction 63 after 60 processed instructions,
and the real callee in `pcpu_chunk_refresh_hint` at instruction 682 after
877,432. No annotation was added; U's existing annotation count remains one.

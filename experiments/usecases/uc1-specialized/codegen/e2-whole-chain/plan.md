# E2: private pread chain under a stable file-operations assumption

Question from docs/paper/experiments.md: can an automatically specialized whole private read path beat stock, per scope? Role: decisive for automatic ordinary-Linux specialization, distinct from E4's handwritten policy gain and the earlier unsuccessful single-function fixed-argument cases. Specialization itself is not claimed as new; Synthesis and Synthetix already specialize per file. This tests automatic generation plus actual normal-tier admission for an ordinary Linux chain.

Extend the existing version-object module, not a second generator. The compiler substitutes uses of an explicitly recorded pointer-field value and exposes the prepared private chain to LLVM's ordinary optimization/inlining. It adds no assumption validation, refusal, guard, wrapper or kernel call-path dispatch. Original volatile/atomic loads remain for LLVM to preserve their effects. Original entry ABI and shared allocation identities remain. Actual backend and verifier outcomes decide what can execute and what claims follow.

The entry is __x64_sys_pread64. The scoped assumption is that every reached vfs_read receives a file whose f_op is the original shmem_file_operations. A long-lived descriptor to a tmpfs file satisfies this controlled workload assumption; read size, position and descriptor number are not fixed. The same generic mechanism applies to every matching load in the supplied private chain. Scope contains only controlled pread callers; ordinary read of the publisher's hold pipe is outside this syscall root. Do not publish a tmpfs-specialized process-wide vfs_read over pipe reads.

Use E4's matching stock/support O2 full-LTO configurations and native build. Source IR comes from a cached link of that exact support build's frontend objects, using its recorded link recipe and upstream --save-temps. No new whole-kernel compilation is needed. Extract the syscall chain, the actual shmem read callback and operations-table initializer with upstream llvm-extract. Derive file.f_op offset from this matching native layout, not an unrelated configuration. The earlier frame-native Os/GUESS input remains a compiler-development probe only; it must not be published over the O2/E4 image.

The existing module options record the assumption and private entry roots. LLVM folds constant table loads and devirtualizes calls, performs interprocedural simplification, and chooses inlining with its existing cost model. Leave semantic tests, LSM and fsnotify code in the source: only ordinary compiler simplification may erase work under the stated assumptions/configuration. No handwritten kernel C is the result.

First compile generic and specialized versions from the same configured source through the existing compiler/packager. Submit every emitted private body to the real loader; retain per-body verified/trusted/native outcomes and raw rejection text. A trusted root or required private BPF body does not establish the requested admitted-specialization gain. Do not measure such a result as verified or silently replace it with native code.

If the changed chain is admitted, use the existing E7 scoped publication/owner-restore path for cgroup A. One worker and an unselected peer inherit descriptors to the same tmpfs inode and hot pages; the selected worker issues only the declared pread workload. Restore through the owner before deliberately changing the descriptor's filesystem assumption; then run the generic path. No per-call assumption check is introduced. Record byte/error oracles and selection/restoration separately from timing.

Primary real workloads: retained-descriptor hot-cache pread and the same upstream static SQLite executable on both baselines, running a readonly workload whose database exceeds SQLite's own cache but fits the kernel page cache, with mmap reads disabled. Confirm the actual pread path before timing. Stock O2 is the main baseline; support-native and the generic BPF chain are component controls. Rotate stock/support boots and within-support version order across five pairs. Report application elapsed/throughput and per-boot ratios with medians/ranges, peer timing and all reversals. Shared-host spread limits precise magnitudes. No weighted score, new gate or optional performance tuning.

Positive result: an admitted automatically generated private chain is faster than stock on a real workload in most paired boots, with assumptions and peer cost reported. Contradictory result: no gain or a reversal bounds this transform; preserve it. Failure to compile or admit is a setup/feasibility boundary, not a measured zero-speedup result. Neither outcome certifies a whole-AOT kernel or universal safety.

Development conformance already uses chain.ll: an ordinary pointer-field load, a volatile load, a multi-function indirect path and an unselected peer with different operations. Compare unchanged and transformed native executions over signed inputs and retain the original volatile access. This is a compiler fixture, not a use-case performance result. The first whole-source attempt forced alwaysinline over every helper and consumed about8GiB RSS before being stopped; the final mechanism keeps explicit source attributes, makes the chain private and leaves LLVM's normal cost model in charge. Preserve that attempt's raw log rather than hiding it.

Raw data and compiler inputs are under results/uc1-specialized/codegen/e2-* and /var/tmp/uc1-e2. Reusable final inputs may move to UC1's durable input directory only within its15GB cap. Commit all code/config before execution. The main path uses the retained committed compiler SDK while the shared launcher contains a foreign draft. This solves that dependency without overwriting it.

## Current continuation, 2026-11-09

The operator now assigns this work to SPECIAL and explicitly separates actual
performance from verification tier. A trusted result can be timed with its
normal rejection recorded; it is never described as verified. This replaces
the older verified-only timing condition above. The requested first workload
is the long-lived-descriptor hot-cache pread comparison, followed by measured
cache/TLB attribution and independent file/process selection with an original
peer. SQLite and wider application cases are deferred to that concrete target.

Read the completed isolation Native input directly from the shared persistent
tree. Generate the private closure with the existing compiler's dependency
walker, including callbacks referenced through data initializers, after
recorded field substitution. Private member selection is automatic. Preserve
normal LLVM inlining decisions. Reuse the existing Source-unit extraction,
make stages, census packaging and real verifier/JIT. No full-image Source or
AOT prerequisite is needed for this focused preparation and Native guest.
The queued tree command uses pipeline_run.sh, which already owns its lock.

Run generic and specialized source from the identical preoptimization input.
Use the matched Native layout (file.f_op byte 8, freshly read with pahole on
2026-11-09) and retire the owning publication before the filesystem promise
changes. Inspect the emitted hot chain and normal/trusted outcomes before
interpreting timing. Stock must be rebuilt from the same ordinary isolation
configuration; historical stock images and numbers do not serve as this
baseline. Speedup is stock elapsed / specialized elapsed, with all five
alternating-boot ratios, their median and full range. Record actual PMU event
availability, instructions and I/Os, as well as time and peer cost.

## Current per-file method comparison, 2026-11-14

The active constructor replaces the scalar-read slot of an operations-table
version selected per file. Its known callback assumption applies only to
those files; existing, foreign and late-opened files keep their original
methods. The other methods of each selected table also retain their Native
implementations. Original read methods are packaged from the current Source
units, even when the previous whole-image census is still retained.

Use the file systems configuration's one Native kernel for both descriptors
in each pair. Each arm first passes all 12 recorded scope, byte/error and
lifetime cases. The observer closes before timed work. Four pinned pthread
workers read separate descriptors, byte-checking 262,144 64-byte preads each;
five cycles alternate Native-first and selected-first order. Record each
cycle's elapsed time, checksum, read count and error, retaining all reversals.
The generic selected/Native ratio G/N determines this sparse deployment's
required fractional saving, 1 - N/G. It does not reuse the full-image
18.4733% threshold. The direct-boundary and fused variants face the same
Native comparison; failed admission is an incomplete comparison rather than
a measured performance result. A favorable initial within-boot result needs
independent boot pairs before it becomes the final use-case claim.

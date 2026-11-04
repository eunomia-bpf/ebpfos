# Optional exception annotations must recognize ordinary bytecode

The ordinary rung1 command passed Native build, then failed matching-image CPU
feature capture. The Native guest booted and QEMU returned0, but the helper
returned1: libbpf's ordinary trivial-program probe could not load, reported
`-ENOTSUPP`, and the kernel printed `extable is not populated`. No Source/A/B
verdict is inferred from those distinct statuses.

The preserved failing native binary's `bpf_jit_get_call_exception` accepts all
non-KOP instructions, reads the preceding instruction and returns0. The libbpf
probe consists of MOV64 r0,0 and EXIT. The x86 JIT's existing post-instruction
exception-table emitter queries this helper for emitted instructions whenever
its extable pointer is present, including a zero-entry allocation. The false
annotation answers therefore fabricate entries absent from the verifier's count;
the final mismatch fails JIT emission and ordinary mandatory-JIT handling reports
unsupported loading. Source tracing and an independent binary-disassembly review
establish this causal path, beyond correlation of the guest log strings. This
record does not claim an instrumented runtime errno call stack.

An existing AUTOBIND draft in `kernel/bpf/fixups.c` restores the encoding discovery:
missing annotations return `-ENOENT`; recognized call/store/KOP annotations retain
the existing metadata path. This classifies optional metadata, without refusing
ordinary bytecode or adding an ordinary execution-path operation. REPRO did not
edit or stage that foreign hunk. Its owning code is now committed by LINK as
`28d294236` (`decode optional exception annotations without rejecting ordinary
bytecode`), and the parent already records the kernel pointer containing it.

## Provenance and real validation

The failed start snapshot `source-start-1793828857373582210` has no classifier
draft. The failed Native-built end snapshot
`source-native-built-1793829447278968682` already contains the draft, but the actual
failed binary still lacks the classification. Presence in that later snapshot
is therefore not evidence that this failed binary consumed it. Exact edit versus
compilation ordering remains unknown. The old matching image pair, configuration,
recipe, initramfs and available captured Native IR were retained separately in
`/workspaces/repro-inputs/features-extable-before` before overwrite.

The ordinary command was retried once with its valid incremental Kbuild inputs,
`--jobs8`, and no blind `--resume` shortcut, after19GiB available memory. Its log
confirms recompilation of `kernel/bpf/fixups.o`. The rebuilt Native stage exits0;
its matching-image feature KVM capture then exits0 and accepts all24 unique words
and768 feature/bug bits. The old/new classifier disassemblies and exact draft
patch are retained with the before/after guest logs and stage receipts under
`results/repro-rung1/feature-extable`.

This validates the repaired recognizer through the actual feature workload used
by the source rebuild. It is not an isolated end-to-end performance comparison,
and it does not establish completed Source or rung A/B. The same healthy normal
command continues into compiler-tool building and then its remaining stages.
Earlier failed-image source ordering is kept explicit rather than replaced by
an assertion of an immutable shared-tree snapshot.

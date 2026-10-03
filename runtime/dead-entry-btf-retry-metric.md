# Dead entry definitions: external BTF retry

`tools/componentizer/whole_kernel/run.py --prune-dead-entry` adds LLVM
`internalize,globaldce` after the existing O2 entry optimization. It keeps the
probe entry, license, arena map, and checked root public. The selector
`select_btf_retry.py` only uses this alternate object when the ordinary load
failed to resolve external BTF and the alternate passed the stock guest
verifier. Reachable source code remains in the emitted program.

On the same 993 BusyBox-executed functions and image, the ordinary O2 arm
compiled 235 BPF objects and admitted 85. Applying dead-entry pruning to
every function compiled 237 but still admitted 85: four admission gains and
four losses. The losses are verifier pointer/access failures, so pruning
globally is not a safe default. The failure-class selector takes only the
three gains whose original failure was external BTF resolution:
`__ptrace_may_access`, `mlock_future_ok`, and `d_instantiate`. The assembled
set was reloaded in three 4-vCPU KVM guests (100, 100, and 35 objects); all
guests finished and the result was **235 compiled and 88 admitted (+0/+3)**.

Image: `.build/s-busybox-counter-fields/bzImage`, SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Compiler: Ubuntu clang/LLVM 18.1.3. Raw paired coverage, compiler diagnostics,
and 4-vCPU KVM guest output:
`results/r-dead-entry-prune-20261003/`. The count is stock verifier
admission for synthetic checked entries, not live BusyBox substitution.

To reproduce selection, first run the normal census, then use
`select_btf_retry.py list BASELINE RETRY-NAMES.txt`. Run the same census
configuration with `--function-file RETRY-NAMES.txt --prune-dead-entry` in
another output directory, then use
`select_btf_retry.py select BASELINE RETRY MERGED`. The merged directory
contains the chosen objects, full coverage and `selected.tsv`.

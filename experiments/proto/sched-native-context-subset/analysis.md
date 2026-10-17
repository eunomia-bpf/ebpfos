# Native-call context and the RT fallback

RT's complete object
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`
already loads in the sleepable syscall context. That is the parent used by
the [63-body direct-cost measurement](../archive/performance/sched-linked-body-cost/README.md).
This experiment changes the load context, not the original program, for the
first comparison. It does not attach or execute the load root.

Final raw guests are `native-context-05/context/` and
`native-context-06/context/` under
`results/proto-sched-native-context-subset-20261015-01/`. Both boot RT image
`1e7b550a4476b75d38c22a97a600f6c6182c818b8647bcab0eae54693f945e96`,
kernel `05b8a1dbb`, four CPUs/2GiB, actual TSC before/after. RT's frozen C++
loader selects non-sleepable native replacement admission and retains the
ordinary source-field metadata callback. The complete object's first refusal
is exactly:

```text
kfunc btf_id 32777 is not registered as a KOperation
processed 0 insns (limit 1000000)
```

Its retained instruction-symbol metadata identifies `ud2_terminal` at that
image ID. This is not an instruction/state budget failure or a lost source
body check. Do not remove the terminal error path or disguise its instruction.
P/RT must make the existing instruction contracts available in the intended
context, or explicitly select a smaller component.

`subset.cpp` first selects the same 63 pure scalar originals, retaining their
actual physical signatures. This differs from the earlier four-word adapters.
All 63 source instruction extents match the complete object exactly; all 63
independently check at 2,087 processed. That earlier guest is
`native-context-03`; its diagnostic image preserves all original BTF and
native verifier code as established by the preceding cost study. Attempt02
stops before KVM because its guest-directory label was reused; later attempts
use distinct work directories. Earlier raw children were moved out of the cost
root when this separate question was named; recorded command paths stay intact.

`context_subset.cpp` grows that selection to 88. It follows calls and constant
function/global references, excluding 47 complete closures containing inline
instruction primitives. It removes their calls only from RT's diagnostic
root, internalizes omitted definitions and runs ordinary LLVM dead-code
removal. Retained source functions stay external and independently checked;
their instructions, guards, natural loops, metadata and physical signatures
are unchanged. No bytecode patching occurs. `context-code.csv` compares every
retained BPF function extent with the complete ELF: all 88 agree byte-for-byte.
The rebuilt ELF also reproduces the exact object copied into the final guest,
SHA `0e6a8d7a035cb3de9a0e7bd3fe9242d6dd32e7671bc39da13ee920830d23a3e6`.
Full logs independently check all 88 at 5,054 processed. The original source
table has 806 declarations owned by selected functions; the normal loader
matches only owners present in this object. Source globals keep U's original
real kernel/per-CPU bindings. No private mutable replacement storage is added.

Exact RT handoff: consume `native-context-06/borrowed.json.gz` and the retained
`context-subset.o.gz`, or reproduce through `build.py`. The original 135 scope,
the 47 omissions, full named checks and all raw failures remain separate.
`publication.csv` joins RT's existing cold register-ABI check and native ELF:
85 candidates pass that ABI check; `sched_debug_setup`,
`sched_init_granularity`, `set_sched_topology` and `wait_bit_init` occupy
discarded init text, leaving 81 live candidates. Three empty group functions
retain RT's `logical_argument_layout` refusal. Its current stored-call discovery
finds seven cells for the admitted subset. Those counts are neither a proven
complete caller set nor a publication result. RT still needs its common
quiescent switch, inverse journal, context/caller validation and actual BusyBox
execution counts. Timings remain those of the preceding 63-body study; this
load-only subset supplies no new body speed or source differential claim.


Retained artifacts: `results/proto-sched-native-context-subset-20261015-01/work-retained.tar.gz` preserves 27 regular files and 0 symbolic links. Every regular-file hash and link target was read back before removing only this prototype's scratch directory, after its analysis and CSVs were pushed. [Retention sizes and archive hash](retention.csv). Raw guest logs, object extracts and receipts remain in place; borrowed inputs were not deleted.

# Linux-source policy versions in two process groups

The baseline now comes from the retained original Linux LLVM definition of
`special_mapping_split`, not a supplied C body. Two BusyBox groups run its
deny-split policy and an intentionally different allow-split policy on private
mappings concurrently. Four workers and their four fork children pass136
policy/data checks, matching the separate native guest. Workers select each
of the four CPUs in turn across32 fresh-mapping iterations; their object
bindings survive scheduling and fork. Six invalid bindings refuse and module
removal succeeds after every mapping is gone.

Raw: `results/pp-process-versions-20261016-13/`. Failed source attempts:
`results/pp-process-versions-20261016-10/`, `-11/`, `-12/`; host compiler
controls remain in `results/pp-process-versions-20261016-01/`.
[Outcomes](../../archive/experiments/pp-process-versions/source-data/outcomes.csv), [workers](../../archive/experiments/pp-process-versions/source-data/workload.csv),
[costs](../../archive/experiments/pp-process-versions/source-data/costs.csv), [source](../../archive/experiments/pp-process-versions/source-data/source.csv),
[callable BTF](../../archive/experiments/pp-process-versions/source-data/callable-types.csv), [attempts](../../archive/experiments/pp-process-versions/source-data/attempts.csv),
and [image/module offsets](data/header-layout.csv) retain small extracts.

The C++ packager consumes the existing definition, uses the compiler's
`lowerAddressValueArguments` to remove its unobserved pointer capability,
and creates a load root without supplying the source body. The source before
and after that existing rule still has just `ret i32 -22` as executable code.
Normal component ELF preparation and BPFv3 code generation emit the two-slot
source function. A six-instruction program independently verifies the global
under the unchanged1,000,000 limit; its root is never invoked by the workload.
The actual Linux VMA splitter calls the verified function through the existing
operations slot, as in the [first step](analysis.md). The evolved allow policy
is installed only on fixture-owned private pages, never vDSO/VVAR mappings.

The source extraction exposed two debug prerequisites. Libbpf discarded
invalid optional BTF when the synthetic context lacked a parameter name;
the cold contract refused, so those loads receive no independent-export
credit. WK's normal compile-unit debug trimming removed unrelated metadata
but did not fix that name. Naming/retaining the context accepted BTF; the
original source's static debug linkage then correctly prevented independent
verification/publication. The existing `normalizeDebugLinkage` matches the
chosen exported LLVM linkage, preserving source types and locations. Final
BTF has both globals and the verifier explicitly validates the source export.
No verifier, budget, program-argument assumption or call-path check changes.

The same #63 GCC13.3 native image, matching b809cfaaf37b headers, Clang18.1.3
BPF compiler and TSC2,200,000kHz apply. Both versions measure11.084ns compiled
versus12.939ns native median callback-plus-loop cost. Each has1,024 windows
of1,024 calls. Compiled window p99 is68.46/69.16ns; native67.02/78.10ns,
with the larger native maxima retained. These are batch-normalized costs in
separate guests with one resident copy, not single-call tails or a speedup
proof. Version selection adds zero instructions to the existing callback.

Reproduce with `run.py --out NEW_RAW --work SMALL_BUILD --source-bitcode
RETAINED_NATIVE_IR --elf-plugin COMPONENT_ELF_PLUGIN`, followed by
`report.py --run NEW_RAW --out EXTRACTS`. The raw directory retains the selected
original IR, transformed IR, exact emitted object, ELF plugin and source/build
commands. No whole-image batch or canonical input copy is made.

This completes a private-object memory-policy demonstration. Task-wide
selection for arbitrary direct calls, automatic discovery of every object
owner, larger memory components and coexistence proofs for shared scheduler
state remain separate work. One shared entry patch cannot select a different
implementation for each task without an additional mechanism; this step
avoids that cost by binding where Linux already has an object operation table.

After acbe8de02 and its extracts are pushed, remove the completed owned
`.build/pp-process-versions-20261016` tree: 357175296 allocated bytes
([retirement](../../archive/experiments/pp-process-versions/source-data/retirement.csv)). No active command/open file uses it;
all compressed raw outputs and the borrowed RT inputs remain. Zero PP build
trees remain.

# Component extraction lost required private source bodies

A compiler cut can retain a helper precisely because no callable outside implementation exists. Later extraction must preserve that helper and follow its real callees; component membership and public exports alone do not describe the executable closure.

## What happened

On 2026-10-05 [b0864fc7](https://github.com/eunomia-bpf/ebpfos/commit/b0864fc7) repaired a linker that deleted a helper marked `ebpfos.cut.retain`, producing an unresolved `.text` extern that libbpf refused. A private helper without native FUNC BTF also incorrectly needed an independent native entry. The correction distinguished unit roots from component exports and retained the body inside its caller. Two KVM loads admitted the two unique fixture members, without invocation or publication. Raw: `results/lk-retained-members-20261005.tar.gz`.

Later [858daaa5](https://github.com/eunomia-bpf/ebpfos/commit/858daaa5) fixed discovery that scanned only cut roots: a two-level helper chain invented a native `local_two` import and omitted the real `bar` dependency inside `local_one`. Traversal through reachable retained bodies recovered that dependency while keeping existing component boundaries. The typed two-entry object refused before verification because the guest lacked a native `bar` attach target. A separate ordinary one-entry fixture admitted four members in KVM but was not invoked. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records both repairs and those limits. Raw: `results/lk-retained-graph-20261005.tar.gz`.

The earlier September 23 [a0cd7002 patch](https://github.com/eunomia-bpf/ebpfos/commit/a0cd70021a537573074f822d10df680027689850) found the same incomplete-closure shape in the successor packer: walking only existing pseudo-calls omitted callees whose calls had been replaced by discard markers. The recorded relocation still named the real callee. Reading that edge and restoring the call increased the reported execve unit from six members/343 instructions to 159/10,126 with 115 restored calls; 317 unresolved markers remained. After fall-through-chain handling, [6dac423a](https://github.com/eunomia-bpf/ebpfos/commit/6dac423ad094809de28aee8459d843982a67d459) reports 553 members/41,757 instructions and 767 restored calls. The complete [48cd4286 patch](https://github.com/eunomia-bpf/ebpfos/commit/48cd428629c2364dc366bdb8a8ae1cc261ef830c) checks that a callable known callee is not left discarded and classifies the 1,313 remaining obligations: 1,286 compiler/portal calls and 27 indirect calls with no closed actual target set. The host fixtures check a restored direct call and an unavailable callee left as an explicit obligation. These are attributed generated-unit counts and inspected fixtures, not executions, verifier admissions or evidence that a larger unit fits stock budgets.

## Root cause

The reports identify extraction and graph discovery using explicit member/root lists while ignoring compiler-retained local definitions. Inference: a public interface inventory was mistaken for the complete source call closure.

## Options and trade-offs

Dropping private helpers makes objects smaller but breaks Linux calls or creates unavailable imports. Publishing every helper requires extra interfaces/programs and cannot conjure a missing callable contract. Following real retained LLVM bodies preserves source semantics, costs graph work and can enlarge verifier-visible programs. A visited set handles traversal cycles; it does not make recursive execution stock-verifiable. Retention grants no field authority or component ownership. Today's closure-complete compiled kernel still needs every real callee and callback, with stock admission and performance measured separately.

Following both real call edges and unresolved records recovers dependencies already known to the compiler, at graph and closure-size cost. Ignoring those records makes a smaller unit by omitting source work; treating a descriptive label such as `manifest-reachable-canonical-components` as a target set fabricates an indirect-call contract. Refusing the missing provider preserves the obligation until its actual compiled semantics and target set exist. This costs delivery effort without relaxing stock checking or establishing performance. The [September 23 closure/check patches](https://github.com/eunomia-bpf/ebpfos/commit/48cd428629c2364dc366bdb8a8ae1cc261ef830c) are historical; today's [Design Loading and linking](../../docs/design.md) assigns the complete direct/indirect closure to C++ LLVM compilation.

## Decision and rule location

The C++ linker retained required bodies, traversed their calls and emitted entries only for selected exports. [Design Compilation and Loading and linking](../../docs/design.md) own compiled closure and actual exports. [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes native fallback as the current solution and requires honest partial results.

## Notice it early

Use a two-level private helper chain whose inner helper has no outside callable contract. Inspect the final call graph and object: every required body and real outside dependency must survive, and private helpers need no invented public entry.

The [October20 WK writable-buffer fixture/CSV](../experiments/eval/witnessed-writes-20261020/analysis.md) initially rejects `is_valid_gup_args` after ABI normalization adds a public forwarding entry around its original fastcc body. The fixture now follows only structural forwarding calls with identical prototypes, unchanged positional arguments and unchanged returns, and includes callee allocation requirements. Tests reject shifted arguments and stronger unprovided contracts. The compiler and adapter remain unchanged; four KVM runs match65536 timed return/output hashes and256 boundary checks. The earlier host-only stop remains under `results/wk-witnessed-writes-20261020-02/`; the measured run is `results/wk-witnessed-writes-20261020-03/`.

The [October28 component import report and CSVs](../archive/experiments/rt-linking/component-imports-20261028/analysis.md)
find a dependency omitted even after member traversal: a direct callee with an
LLVM declaration but no image body was dropped from the component import
list. Declared operations-table methods were similarly absent from imports.
The generic analysis now retains both, while excluding LLVM intrinsics. The
paired image adds 840 import entries in 162 component groups, covering 360
external symbols; all 34,170 function records and both frozen name cohorts
stay unchanged. Names such as static-call trampolines still need their real
bindings; listing them does not close mutable targets or grant a provider
contract. Host declaration, helper, syscall, Kbuild and command controls cover
the metadata. No KVM execution, source-body admission or newly replaceable
Linux component is claimed.

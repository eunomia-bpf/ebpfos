# Source function units and closures

The C++ splitter reads configured Linux LLVM IR and emits one source
function per bitcode unit. Calls to definitions outside a unit remain
ordinary compiled symbols. The component linker must supply their bodies;
an unresolved callee cannot qualify as closure-complete.

```sh
python3 tools/compiler.py whole-kernel build .build/function-split
.build/function-split --input linked-ir.bc --out .build/function-units
.build/function-split --input linked-ir.bc --out .build/source-closures \
  --closure --selection-file selected-ids.txt
```

`whole-kernel build-source-image` writes `linked-ir.bc` from the native
image's configured full-LTO link, after native preparation and before machine
code generation. The preparation pass writes this module when
`EBPFOS_NATIVE_SOURCE_IR` names its output. The default recipe retains this
input without saving every linker temporary; a caller-supplied older plugin
keeps the existing linker-temporary route. Module and decompressor links do
not replace the kernel input. The recipe publishes the input after the image
build succeeds. Re-emitting an older prepared module with a newer backend
does not update constants already folded from `sizeof`, array strides or
field offsets; compiling the native link's source retains its configured C
layouts and winning definitions without guessing numeric constants.

`functions.tsv` records stable input-order IDs, source locations, direct
calls and callee IDs, indirect calls, inline assembly sites and extracted
definition counts. `--start` and `--count` select a range;
`--selection-file` selects explicit IDs. `--closure` retains reachable
source definitions, including function values in used data initializers and
ordinary instruction operands. The batch inventory records these code
dependencies too; retention lists and debug metadata are excluded. Initializer
cycles are visited completely before caching. Non-interposable aliases resolve
to their bodies. This supplies bodies for code references and does not close
an unresolved mutable callback target set.
Unresolved indirect calls and external implementations remain obligations.
WK's `compiled_calls.cpp` reads executable BPF direct-call relocations after
code generation. Its emitted external targets augment the source inventory
before linking and closure measurement; local helpers and data relocations
do not add external call edges. `source-functions.tsv.gz` retains the original
graph and `compiled-calls.tsv.gz` the emitted edges. This includes ordinary
callees introduced by LLVM's library optimizations without closing mutable
bindings or substituting unavailable definitions. Cached and archived objects
use the same analysis; older frozen compilers retain their captured interface.
File assembly and source data are retained for subsequent component assembly
and lifting; extracting a unit is not an admission or execution proof.

`returning_steps.cpp` emits finite returning implementations of selected loops
and their selected callees. Repeated `--callee NAME` options propagate pending
calls within those implementations; source functions retain their ordinary ABI.
Join actual source bodies before lowering so caller and callee physical
prototypes agree. For example:

```sh
clang++-18 tools/componentizer/whole_kernel/returning_steps.cpp \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader bitwriter analysis transformutils) \
  -O2 -o .build/returning-steps
.build/returning-steps --input selected-lowered.bc --function caller \
  --callee loop_helper --quantum 16 --out returning.bc
```

Records remain private to one live call; pending statuses require compiled
completion with the original context and arguments. Admission of these
implementations alone gives no original caller closure credit. The rule and
memory obligations live in [constant loop counts](../../../docs/idioms/constant-loop-counts.md).

`test_resume_null_checks.py --tool PATH --out DIRECTORY` checks source NULL
exits, restored header facts, aliased arguments, completed idempotence and
invalid active NULL resumption. Host checks are diagnostics; the linked rule
records the separate-native KVM evidence and remaining original-entry work.

`test_relative_cursors.py --tool PATH --out DIRECTORY` checks constant-stride
cursor state, reverse and paired scans, duplicate edges and a mutable field
captured once. Unknown strides and genuinely loaded pointers retain typed
storage; no integer offset gains pointer or bounds authority.

`test_prefix_locals.py --tool PATH --out DIRECTORY` checks fixed source
objects whose complete lifetime ends before every return boundary and whose
addresses are never used on a resumed path. Their stack allocation and
initial address effects stay separate from saved values; missing, partial,
conditional, live or over-aligned cases refuse.

`test-function-units.py --splitter PATH --linker PATH --out DIRECTORY`
checks single-body units, alias resolution, complete direct closures,
compiled linking, host differential execution and BPF codegen. The
component linker lives in [`component_link/`](../component_link/).

Retained tools also include LLVM memset/cttz lowering, ordinary dead-data
pruning, read-only source-reference analysis, module build orchestration,
and diagnostics of recorded compiler/guest failures. `preflight.py` only
propagates an existing C++ instruction inventory through direct calls; it
does not generate code or establish verifier admission.

Current end-state measurements are in
[`experiments/m2-busybox-set/STATUS.md`](../../../experiments/m2-busybox-set/STATUS.md).
The removed native/arena census and binding documentation are archived in
[`archive/history/toolchain-before-end-state/whole-kernel/`](../../../archive/history/toolchain-before-end-state/whole-kernel/).

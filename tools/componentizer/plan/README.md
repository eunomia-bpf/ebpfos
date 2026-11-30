# Boundary planner (experimental IR report)

`inventory_pass.cpp` runs in Kbuild beside E2's `ir_pass.cpp`. It emits typed
constant ops slots, direct callback registrations, LLVM function signatures,
direct table-global uses in stores and call arguments, and functions containing inline
assembly. The current asm record does not distinguish source code from header
expansions, so coverage calls its origin unresolved. `plan.py` reads ELF
export and module-entry symbols and x86's `syscall_64.tbl`. It
reads both passes' records, builds the function closure from local registered
ops targets, and invokes `mincut.cpp` for a weighted source/sink cut. The cut
pins declared private structs and entry functions inside; other structs are
outside. Each exact IR access edge costs one static site plus executions
observed by E2's KVM trace. Repeated IR rows sharing a trace site divide that
site's observed count. Direct call edges cost one per IR call site. A local
helper left inside is an `inlined_helper`; a cut helper is an unresolved import.

This is a **planning report**, not a generated component or a proof of safe
state ownership. It uses exact IR sites in source translation units; may-alias
sites, header-origin accesses, dynamic callback registration, indirect call
targets, and pointer/lifetime proofs are not silently promoted to facts. The
module denominator is every entry in the build's `modules.order`. The file
class denominator is every constant `file_operations` table found by the IR
pass in the build. This is an inventory of statically discoverable table-backed
classes, not a complete census of dynamically allocated operation tables.
`entry_table_uses` in each selected contract object lists direct uses of its
table global: `store` gives the destination GEP struct, and `call_arg` gives
the direct callee. These are candidate binding paths, not live registration
or lifetime proof. Runtime-built or aliased table flows remain unresolved.
For a direct store, the inventory also gives the GEP field index, byte offset
and destination struct size. With `--btf-member-probe` and the matching
`--btf-image`, the planner compares same-name, same-size BTF members at that
offset and retains a pointer member whose pointee name is the table type.
`btf_destination` reports the member name and how many same-size BTF variants
contain it. Name/offset agreement does not establish live object provenance.
For a direct call argument, the inventory gives its zero-based LLVM index.
With `--btf-function-arg-probe`, `--btf-image` and `--object-build`, the
planner compares consumer/provider object DWARF declarations and the same-image
BTF FUNC parameter at that index. `callee_parameter_evidence` records the
bounded type result and provider. Per-call rows are in raw
`table-call-argument-checks.tsv`. `table_parameter_flow.cpp` takes a TSV of
`function<TAB>zero_based_argument_index` roots and saved same-build LLVM IR
files. Compile it with LLVM 18's `llvm-config --cxxflags --ldflags --libs core
irreader support --system-libs`; its stdout is a TSV of direct-call SSA paths
to constant-offset struct stores. Pass that report as `--table-flow-report`
along with `--btf-image` and `--btf-member-probe` to annotate
`callee_state_flow_candidate`. The annotation includes the direct-call path,
store field and same-image BTF member comparison. Memory aliases, indirect
calls, PHIs, selects, live registration and lifetime remain unresolved.
`table_return_uses.cpp` takes `callee<TAB>argument_index<TAB>table_global`
roots and consumer IR files, then emits direct calls and memory stores of each
matching call's returned pointer. It uses the same LLVM build command as the
parameter-flow tool. `--table-return-report` adds these immediate uses to
`caller_result_uses`; a store into caller memory stops the trace.
`table_output_slots.cpp` takes that return-use TSV and same-TU consumer IR.
For caller-argument memory escapes, it follows exact constant-offset pointer
arguments through direct calls and reports matching alloca loads dominated by
the call plus their direct call consumers. `--table-output-slot-report` adds
`output_slot_sink_candidates`. This is a candidate route across memory:
intervening writes, aliases and path conditions are not proved.
For a focused replay of saved Kbuild commands, `table_use_replay.py` takes
`--build`, `--plugin`, `--out`, and source paths; it writes LLVM IR and the
new inventory under the raw output directory without modifying the saved
build objects.

Build the plugins with:

```sh
sh tools/ownership/build-ir-pass.sh results/p-planner-20261001/ownership-current.so
python3 tools/compiler.py plan build results/p-planner-20261001/inventory.so
```

Run Kbuild with `LLVM=1`, both `-fpass-plugin` paths in `KCFLAGS`,
`E2_OWNERSHIP_DIR` and `P_PLAN_DIR` pointing to separate raw directories.
Use the shared kernel config in an isolated `O=` output directory. The
instrumented build used for the committed report is recorded in
`archive/experiments/p-planner/STATUS.md`. To regenerate the reports after Kbuild:

```sh
c++ -std=c++17 -O2 tools/componentizer/plan/mincut.cpp -o results/p-planner-20261001/mincut
python3 tools/componentizer/plan/plan.py \
  --ir results/p-planner-20261001/ir \
  --inventory results/p-planner-20261001/inventory \
  --modules-order results/p-planner-20261001/build/modules.order \
  --dynamic archive/history/retired-experiments/e2-ownership/scale-dynamic-sites.tsv \
  --solver results/p-planner-20261001/mincut \
  --out archive/experiments/p-planner \
  --raw-out results/p-planner-20261001/plan
```

For same-build BTF prototype evidence, compile the small libbpf reader and
pass the exact `vmlinux` used for the in-Kbuild records:

```sh
cc -std=gnu11 -O2 -Wall -Wextra -Werror \
  -I kernel/tools/lib -I kernel/tools/include -I kernel/tools/include/uapi \
  tools/componentizer/plan/btf_entry_compare.c -o results/p-planner-20261001/btf-entry-compare \
  -l:libbpf.so.1 -lelf -lz
cc -std=gnu11 -O2 -Wall -Wextra -Werror \
  -I kernel/tools/lib -I kernel/tools/include -I kernel/tools/include/uapi \
  tools/componentizer/plan/btf_function_probe.c -o results/p-planner-20261001/btf-function-probe \
  -l:libbpf.so.1 -lelf -lz
cc -std=gnu11 -O2 -Wall -Wextra -Werror \
  -I kernel/tools/lib -I kernel/tools/include -I kernel/tools/include/uapi \
  tools/componentizer/plan/btf_named_type_probe.c -o results/p-planner-20261001/btf-named-type-probe \
  -l:libbpf.so.1 -lelf -lz
# Add to the plan.py invocation above:
# --btf-checker results/p-planner-20261001/btf-entry-compare \
# --btf-image results/p-planner-20261001/build/vmlinux
# --btf-function-probe results/p-planner-20261001/btf-function-probe
# --object-build results/p-planner-20261001/build
# --btf-named-type-probe results/p-planner-20261001/btf-named-type-probe
```

`btf-entry-checks.tsv` compares return and argument BTF type IDs for each
external ops slot and named function. Matching IDs give an exact prototype
match within that BTF image. Differing IDs are compared recursively by BTF
kind, qualifiers, primitive width/encoding, aggregate name/size/field layout,
array shape, enum values, and function arguments. Recursive pairs are tracked
to handle self-referential structs. Unknown kinds or excessive recursion are
reported as unresolved; a structural match means equivalent recorded type
shapes in this BTF image, not pointer ownership, lifetime, or callable kfunc
admission. Missing BTF functions remain explicit.
`import-btf-checks.tsv` checks every native `handle_call` import in the local
and combined cuts against the provider's same-image BTF FUNC prototype. It
records the consumer and provider LLVM signatures, BTF function/prototype IDs,
and a coarse ABI signature: integer width, floating-point width, and opaque
pointer positions. The contract repeats this as `imports[].type_evidence`.
`coarse_abi_match` means those three signatures agree. It does not establish
the pointee type, pointer provenance, ownership, lifetime, calling context,
or that the function is admitted as a callable kfunc. Missing or ambiguous BTF
functions, unsupported aggregate signatures, and mismatches remain explicit.
`btf_set8_membership.py` separately compares those FUNC IDs with resolved
static set8 entries in the same `vmlinux`. It reports absence or membership,
not live callable admission; later module registration is outside this audit.
With BTF import evidence enabled, the planner carries this status under
`imports[].type_evidence.static_vmlinux_set8` and writes
`import-set8-checks.tsv` beside the contract.
`import_dwarf_compare.py` uses the same-build object DWARF to compare C return
and argument type names between the consumer declaration and provider
definition, including pointer pointee names and qualifiers. Its per-pair
`import-dwarf-checks.tsv` report is a declaration check; names alone do not
establish recursive type layout, pointer lifetime or callable admission. Run
it with `--imports` on `import-btf-checks.tsv`, `--build` on the matching Kbuild
output, and `--out` on a raw results directory.
`import_layout_compare.py` takes that DWARF prototype report and compares
`pahole`'s printed size and member layout for direct aggregate pointer targets
in both object files. For matched direct aggregates it also compares one hop
of named `struct`/`union` pointer members, reporting each unavailable layout
and retaining the original dumps under `--out`. This is a bounded layout
check. Direct scalar typedef pointees are classified only when both object
DWARF chains end in built-in scalar types; the complete printed chains must
match. Other typedefs, deeper pointer targets, pointer provenance, lifetime
and callable admission remain unresolved. `import_typedef_member_compare.py`
separately compares printed declarations for plain typedef pointer members
of matched direct aggregates. Run the layout audit with
`--prototypes` on `import-dwarf-checks.tsv`, the same `--build` directory, and
a raw `--out` directory.
`import_callback_target_compare.py` separately checks direct struct/union/enum
targets and one typedef alias named by matching callback declarations. It
retains paired `pahole` dumps and target-level statuses.
`import_second_hop_compare.py` takes matching rows from the one-hop
`nested-layout-checks.tsv` and compares one further level of named pointer
targets in the same object DWARF. It reports occurrences, including repeated
names and recursive paths, and leaves missing layouts unresolved. Its input
is `--nested-report`, with the same `--build` and a separate raw `--out`.
When `plan.py` receives `--object-build` together with the BTF probe options,
it runs both object audits and copies their per-import results into
`contract.yaml` under `imports[].type_evidence.c_declaration` and
`imports[].type_evidence.direct_pointee_layouts`. One-hop status counts are in
`imports[].type_evidence.nested_pointer_layouts`; matching direct aggregates
also carry any `imports[].type_evidence.typedef_pointer_members` with the
member alias, status, and both printed declarations, and
`imports[].type_evidence.callback_target_layouts` with bounded target statuses
under each callback member.
Matching one-hop named pointer layouts are examined one further level;
`imports[].type_evidence.second_hop_pointer_layouts` reports the occurrence
counts by status. For missing second-hop layouts,
`missing_second_hop_target_exact_accesses` counts exact E2 IR sites in the
paired translation units. These counts do not resolve aliased or transitive
accesses, pointer provenance, or lifetime.
With the matching-image BTF probe, missing second-hop names are also counted
under `missing_second_hop_image_btf`; target-level IDs and sizes are in
`second-hop/image-checks.tsv`. A global name match does not bind an
object-local pointer to that type.
The target-level report is
`nested-layout-checks.tsv` under the raw layout audit. The detailed reports and
original layout dumps go under `--raw-out/import-types/`. The object directory
must come from the same Kbuild run as the IR inventory and `vmlinux`. These
fields report type evidence for consumers; they do not confer callable or
ownership authority.
For unavailable named one-hop layouts, `nested-access-checks.tsv` counts exact
E2 IR accesses to that struct in the importing and provider translation units,
including header-attributed sites. The contract carries pair totals as
`imports[].type_evidence.missing_nested_target_exact_accesses`. Zero means no
exact named access was recorded in these units; inexact/aliased accesses and
accesses in other units remain unresolved.
With `--btf-named-type-probe`, the planner reads matching-image `vmlinux`
BTF once and reports each unavailable named target as a unique full type,
ambiguous full types, forward-only or missing. Raw IDs and sizes are in
`named-image-types.tsv`, per-import targets in `nested-image-checks.tsv`, and
status counts in `imports[].type_evidence.missing_nested_image_btf`. A global
BTF name does not establish that an object-local declaration has that layout.

`contract.yaml` is schema `p-plan-1`. Each `objects.<name>` contains source,
typed table slots, entry closure, inside/outside functions and structs, a
before/after count, a `split`, callback entries, and granularity choices.
Top-level `dynamic_key_match` counts measured E2 keys and executions whose
full recorded identifiers match exact IR sites in this build, alongside
unmatched and basename-ambiguous counts. `dynamic_key_audit.py` writes the
per-key report and same-line field alternatives; it never moves a measured
count to a different field offset.
`external_entry_slots` resolves table targets defined in another in-Kbuild
translation unit when the name has one external definition and its LLVM
function signature matches the table source's declaration. Each records its
source-unit direct-call/callback closure and remaining cross-unit calls. LLVM
opaque-pointer signatures do not establish BTF or pointer-provenance agreement.
For the four selected targets, `combined_cut` places the owner and these
external source-unit closures in one graph. Direct calls to included
functions have static unit-weight edges; other imported calls have unit-weight
sink edges. Exact field edges add E2's matched dynamic count to one static
site. `combined_cut.crossings` includes exact foreign private-state sites
outside this closure. `cross_unit_entry_uncut` marks other candidate classes
whose screen still uses only the owning translation unit.
`unresolved_entry_slots` records targets with no unique matching definition.
`boundary-summary.tsv` presents local and combined before/after counts. Before
means shared-field sites plus private sites outside the entry closure plus
external calls. After means field sites cut by the solver plus private sites
outside the closure plus retained imports. Both are site counts, not runtime
call counts. The combined cut's `weighted_cut_cost` includes its optimizable
field, direct-call and import edges; fixed foreign private sites are counted
in crossings but do not change the cut objective.
`inlined_helper` counts local call sites retained inside the cut; it is
separate from the crossing total.
The replacement unit is a class or module; entry closures are verification
units; publication is one atomic package. Tables whose entry closures each
write one owned struct at at least four exact IR sites are merge candidates.
Actual verifier-limit splitting requires a real verifier log. `crossings` lists exact field sites and cut
calls; `imports` lists external call sites. Each has `classification`:
`handle_call`, `L1_service`, or `unmapped_import`. `inlined_helpers` lists local
call sites kept inside. Both the local plan and `combined_cut` define
`transaction_families` for every `handle_call` in their `crossings` and
`imports`; the sum of family `sites` equals the handle split. Field families
list observed fields and directions. Imported-function families use
`import_<callee>`, empty fields/directions, and list candidate providers.
The `handle_call` name is a proposed API name, not a typed runtime signature
or atomicity proof. Consumers Z, M1, and M2 must
resolve unmapped imports and validate transaction invariants before compiling
or admitting a compat component. Arena compat safety is isolation, not
verification.
Each exact field crossing in both cuts retains E2's `scope_candidate` and
`memory_ssa` label, including private-state sites outside the entry closure.
A scope candidate records an acquire/release dominance pattern; it does not
establish lock object identity, a held lock on every path, or pointer
lifetime. Imported calls have no field-site MemorySSA label.
Exact field crossings also carry E2's `mustlock` result as
`must_lock_candidate_paths`, `must_lock_unknown_kinds`, and
`must_lock_records`. Empty candidate lists mean no named path; the latter two
fields appear only for unresolved operands or a record count other than one.
The planner intersects multiple records with the same
source site and excludes `kind:unknown` from named paths. E2's block-level
must analysis can establish that a field path key appears held through all
merged paths in one function, but a field path is not a unique lock object;
unknown operands, interprocedural handoff and lifetime remain unresolved.
Known L1 effect kinds take precedence over native export matches when an
import has both: the export does not turn a lock, wait, wake, signal, fasync
or network effect into an object handle. These are proposed service kinds,
not proof that a kfunc binding exists.
The catalog includes the observed scheduler/wait queue primitives and
`netif_carrier_on/off` as wait and net effects. Their source semantics still
need typed bindings; `do_wait_intr_irq` includes an IRQ-spinlock handoff.
For wait-service imports with one matching same-build provider, the planner
records `wait_handoff_candidate` when provider IR directly calls an IRQ or
ordinary spin unlock, `schedule`, and the corresponding relock. This is an
unordered call-set pattern. When each call has one E2 IR record, the candidate
also carries its `provider_ir_listing` in the pass's basic-block iteration
order with debug locations. Listing order does not prove control-flow order,
lock object identity, held-lock precondition, or a callable service binding.
The existing `must_lock` call-site label stays visible beside the candidate.
The optional `--wait-provider-ir`, `--wait-caller-ir`, and
`--wait-caller-source` inputs carry bounded same-build IR audits into
`wait_handoff_candidate.ir_evidence` for matching imports. The provider audit
checks same-block unlock/schedule/relock order and SSA operand identity; the
caller audit checks paths to each wait call for a matching direct lock without
an intervening matching unlock. These reports establish neither pointer
alias/lifetime safety nor a typed L1 service binding. For the current eventfd
contract, the reports are `results/p-wait-lock-identity-20261002/handoff.tsv`
and `results/p-wait-caller-20261002/caller.tsv`, with
`--wait-caller-source fs/eventfd.c`.
`service_dwarf_compare.py` reports a same-build C declaration comparison for
every proposed L1 service import in local and combined cuts. It selects a
provider only when one external in-Kbuild definition has the consumer's LLVM
signature, then compares consumer declaration and provider definition DWARF.
This describes the native Linux call, not a registered L1 binding or proof of
pointer ownership, lock discipline, or lifetime.
With `--service-dwarf-report` on the planner invocation, each matching
`L1_service` import carries this bounded result in
`native_declaration_evidence`. Use the `service-dwarf.tsv` generated from the
same saved Kbuild inputs. The reported provider is the native Linux
definition; it does not name a callable L1 service.
`service_btf_compare.py` takes that service report, probes each distinct
callee's FUNC record in the planner's `vmlinux`, compares its coarse return
and argument ABI shape to the LLVM signature, and scans resolved static
set8 symbols in the same image. A matching FUNC shape does not establish
pointer safety. Absence from static set8 does not rule out later module
registration; presence alone would not establish live callable admission.
With `--service-btf-report`, the planner carries the report's FUNC/prototype
IDs, coarse ABI result and static set8 status in each matching
`L1_service` import's `native_btf_evidence`. These describe native Linux
symbols in the planner image; consumers still need an actual typed L1 binding.

`module_machine_frontier.py` reports executable assembly retained in U's
linked closures. Given its module-assembly TSV, the planner's in-Kbuild
inventory, the same-build `vmlinux`, and `btf_function_probe.c`, it also emits
`typed-symbols.tsv`: one LLVM declaration shape per static-call trampoline
compared with its initial `__traceiter_*` BTF FUNC shape. A match does not
freeze the target. Tracepoint registration changes the static-call target,
so runtime binding and callable admission remain separate work.

`coverage.tsv` has one row for each module and discovered file table; multiple
reasons may apply. `taxonomy.tsv` ranks reasons by candidate count.
`service-gaps.tsv` ranks unhandled imported symbols and lists affected
candidates, making the cost of adding a service visible. The full per-object
service-gap listing, `discovery.tsv`, and full `composition-edges.tsv` stay under
`--raw-out`; `discovery-summary.tsv` counts each discovery kind.
`composition.tsv` counts proposed edges per consumer. The native handle-import
ABI check is only a coarse shape check; full BTF type agreement for the
composition graph is **not yet checked**. These edges are proposals and cannot
certify subset membership. A status of `outside`
means the available evidence cannot certify every condition in
`docs/design.md`'s defined subset. A zero certified count must not be read as
proof that no object could be componentized.
The isolated build's `brd.ko` split BTF has FUNC records for defined `brd_*`
functions, but no FUNC record for its imported `debugfs_create_dir`; checking
both ends of an import therefore needs consumer declaration type data beyond
that module BTF (for example its DWARF) or a compiler-emitted type record.

`round.py` starts the whole-tree loop with every `fs/` file table and every
`=m` driver in the shared build. It compiles each source unit with the generic
BPF arch port and the shared config, saves its command and raw log in the
untracked round directory, and writes `coverage.tsv`, `clusters.tsv`, and
`summary.txt`. A successful object emission is only a codegen pass. Until a
generic package loader and differential adapter exist for a class, verifier
and difftest are `not_run`, with `verifier` as the next stop. `--previous`
compares a preceding coverage table and recommends retaining a generic rule
only when stage pass counts rise without a differential regression. The driver
does not modify lowering rules automatically.

## Normal x86 Kbuild IR experiment

`x86_ir_round.py` replays the saved Clang x86 Kbuild commands from the isolated
build using the shared kernel configuration, changing only object emission to
LLVM IR and omitting measurement plugins and the subsequent objtool command.
The same 139 candidates contain 51 source translation units. `x86_ir_pass.cpp`
inventories exact callsite asm templates (with constraints, signature, side
effect bit, and call/callbr kind), target-specific intrinsics, and module-level
assembly directive lines. The committed `x86-asm-table.tsv` uses base64 for
text fields so tabs and newlines remain unambiguous; each row records its
family and a conservative lowering. Module directive lines are counted
separately from callsite asm strings.

`x86_codegen_round.py` exports the discovered ops entries, prunes other source
functions and native `llvm.used` retention metadata, then applies the table
with the LLVM pass. The pass checks named-struct sizes and field offsets when
changing the x86 IR data layout to BPF. It removes x86 stack-canary and target
attributes because the BPF verifier checks stack bounds and the BPF backend
does not implement x86 canaries. A removed asm annotation is only an x86
objtool NOP; `lock xadd` becomes LLVM atomic RMW, `current_task` uses the stock
BPF current-task helper, and static-key and full-barrier effects become
explicit unresolved imports. An unknown asm or intrinsic remains in IR and
can fail codegen. Export metadata in module assembly is removed only when
every directive in that module is classified as export metadata by the table.

The exact non-side-effecting x86 `bsrl` and `bsrq` forms with tied register
output lower to a width-halving LLVM IR bit search. A zero input selects the
tied output value, as the Linux `fls` forms expect; the 32-bit return
truncates the 64-bit index. This is ordinary LLVM IR, not a KOperation or a
bytecode rewrite. The generator preserves these `ir_bsr32` and `ir_bsr64` table rules separately
from descriptor-backed KOperations. Both LLVM 18.1.3 and 19.1.1 emit BPF for
the `__kfifo_init` closure. The earlier `ctlz` form stopped at LLVM 18's
backend opcode. The measured cut and guest probe are in
`archive/experiments/p-planner/bit-scan/summary.md`.

The same IR pass expands a dynamic `llvm.memcpy` into guarded byte accesses
only when LLVM ScalarEvolution proves that the length is at most 16 bytes.
Each access is guarded by the original unsigned length, preserving zero and
short copies. Copies without this bound remain visible to the BPF backend as
stops. `archive/history/retired-experiments/p-planner/bounded-memcpy/summary.md` records the measured
`mpi_read_buffer` case and its compiler limits.

This is a **codegen experiment**, not a loadable component package. Emitted
ELF `.text` lacks typed entry sections and many objects retain native externs.

After a round, `closure_frontier.py --coverage <round-coverage.tsv>
--round <raw-round-dir> --out <report-dir>` scans every failed closure's saved
IR and `llc` log. It ranks overlapping machine-operation and backend groups
and lists closures with only one observed group. Compiler diagnostics can stop
early, so this report does not predict which closures a new rule will compile.

## KOperation front end

`koperation_generate.py` reads the measured `x86-asm-table.tsv` and emits
`candidates.tsv`, a class summary, and a strict lowering table. Only a row
marked `ready` can become a KOperation call. The generated kernel headers
contain the 64-bit `lock xadd` proof, 32/64-bit families for exchange,
compare-exchange, add, increment, and decrement, 64-bit bit test/set/reset,
non-atomic 64-bit bit reset/set, 32/64-bit lock AND/OR, a compile-order-only
barrier, and the x86 `pause` spin-wait hint. The 64-bit `tzcnt` descriptor
uses a branch-based eBPF proof for
the zero input (result 64) and nonzero trailing-zero counts; its native emit
requires BMI1 so zero does not silently take legacy `bsf` behavior.
The 32-bit memory-load descriptor uses a verifier-checked `BPF_LDX_MEM` on
the same pointer and a matching native `mov` load. It preserves the measured
asm form's side effect and memory clobber; it does not make foreign pointers
safe or accessible.
Their descriptors consume the generated semantic digests and native bytes.
Other atomic and full hardware-barrier forms, along with per-CPU and current
access, remain explicit stops until their proof and native
bindings exist.
The `lock subl/subq` forms reuse atomic add with a negated operand; the IR
pass reconstructs a requested zero flag from the returned old value.
Lock AND/OR proof sequences use eBPF word/doubleword atomic operations and
return zero after the update. Their native emits use the matching x86 lock
operation and clear the otherwise unused return register.

The x86 IR pass emits the ready operation's BPF sidecar and call through LLVM
inline assembly, so both instructions are present before BPF code generation.
It fixes BPF argument registers (`r1` pointer, `r2` value, `r3` expected value,
`r0` old value) and uses BTF function IDs from the **target** vmlinux.
`koperation_btf_id.c` reads them from that build's `vmlinux`; set
`P_X86_KOP_XADD64_BTF_ID`, `P_X86_KOP_ATOMIC64_BTF_ID`,
`P_X86_KOP_ATOMIC32_BTF_ID`, `P_X86_KOP_BIT64_BTF_ID`, and
`P_X86_KOP_COMPILER_BARRIER_BTF_ID`, `P_X86_KOP_TZCNT64_BTF_ID`, and
`P_X86_KOP_LOAD32_BTF_ID`, `P_X86_KOP_CURRENT_TASK_BTF_ID`, and
`P_X86_KOP_CMP_MASK_BTF_ID`, for the pass. The compare-mask form maps an
unsigned x86 `cmp;sbb` to a width-selected eBPF branch proof and matching
native instructions.
`koperation_image_ids.sh <bzImage>` extracts those IDs from the exact image
that will boot; a concurrent module build can change the build tree's
`vmlinux` BTF IDs without changing a previously copied `bzImage`.
The current-task form requires the exact `current_task` symbol operand; its
KOperation proof uses the stock typed current-task helper, and its native
emit reads the same per-CPU symbol. The compiler barrier keeps
LLVM's side effect and memory clobber; its eBPF proof and native emit both set
the unused return register to zero. It does not claim hardware fence ordering.
The strict table leaves every unsupported inline asm form unlowered and
visible to the backend. A BPF ELF emitted by the whole-tree round is still
only codegen evidence until it has a typed entry, import bindings, verifier
acceptance, and a live takeover.
The IR pass also expresses signed integer division and remainder through
unsigned magnitudes and sign correction. This preserves defined signed
results and uses the BPF backend's supported unsigned operations; division
by zero and signed overflow retain their source-level undefined status.
`koperation_smoke.py` compiles every ready measured asm form through this pass
and checks the emitted BPF pseudo-call encodings; it is a compiler diagnostic,
not a verifier run.
`p-x86-coalesce-line-locations` is an optional LLVM pass after arena ABI
lowering and before `llc`. It keeps BTF types, function records, and the BPF
instructions while using one line location per function. Round 17 measured
this against `Invalid line_info` load failures from joined synthetic entries;
the original line precision is lost, so the pass is not enabled by default.
`archive/experiments/p-planner/matching-image/run-kvm.sh <out> <bzImage> <object.o>`
loads a generated syscall entry in a four-vCPU guest, checks for one native
`pause` emission, and executes the entry with `BPF_PROG_TEST_RUN`. Round 18
uses it on normal x86 Kbuild IR for `alarm_timer_wait_running`; the evidence
covers that source function only.
`koperation_frontier.py` applies the same inventory pass to U's transitive
same-build provider IR, deduplicates callsite asm/intrinsic forms, and emits a
merged table for the strict generator. It counts provider units rather than
duplicated component copies; inventory is not execution evidence.
For saved `too many arguments` backend stops, `call_abi_audit.cpp` reads LLVM
IR and lists every non-intrinsic call above BPF's five-register call limit.
`call_abi_frontier.py` applies it to a whole-tree round's compressed
`bound.ll.gz` files, joins the first backend error by function and debug
location, and writes `overlimit-calls.tsv` and `first-errors.tsv`. This is a
diagnostic only; a call with six arguments needs a typed callback or frame
ABI, not a verifier-limit change. Build and run it with:

```sh
mkdir -p results/p-call-abi-20261002
clang++ -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
  tools/componentizer/plan/call_abi_audit.cpp -o results/p-call-abi-20261002/call-abi-audit \
  $(llvm-config --cxxflags --ldflags --libs core irreader support) -Wl,-z,defs
python3 tools/compiler.py plan call-abi-frontier \
  --round results/p-kop-20261001/whole-tree-round-16 \
  --audit results/p-call-abi-20261002/call-abi-audit \
  --out results/p-call-abi-20261002/audit
```
`call_abi_pack.cpp` is an optional IR pass for direct internal functions with
scalar/pointer parameters and no address-taken use. It replaces an over-limit
call with a single explicit stack-frame pointer and reconstructs arguments
in the callee. Indirect and external ABI calls are left for typed bindings.
The pass is not in the default pipeline; the saved round-16 trial cleared
four first ABI errors but emitted no new BPF ELF. Reproduce it with:

```sh
mkdir -p results/p-call-abi-pack-20261002
clang++ -fPIC -shared -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
  tools/componentizer/plan/call_abi_pack.cpp \
  -o results/p-call-abi-pack-20261002/call-abi-pack.so \
  $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
python3 tools/componentizer/plan/test_call_abi_pack.py \
  --plugin results/p-call-abi-pack-20261002/call-abi-pack.so
python3 tools/compiler.py plan call-abi-pack-trial \
  --round results/p-kop-20261001/whole-tree-round-16 \
  --plugin results/p-call-abi-pack-20261002/call-abi-pack.so \
  --out results/p-call-abi-pack-20261002/trial
```
`register_frontier.py` joins a whole-tree round's saved llc register errors
to the retargeted LLVM IR via `!srcloc`, then ranks the first failing asm
forms by semantic class. It counts candidate classes and source units
separately; this is a diagnostic report, not a lowering or verifier result.
`global_preflight.py` also writes `released-functions.tsv`: exact link unit,
function ID/name, and the formerly blocking source function for closures
released by the proposed table. This list can drive targeted codegen; release
from preflight is not codegen or verifier admission.
The real KVM guest loader reached no verifier program in round 1: 20 objects
could not resolve external BTF, two used unsupported extern sections, one
lacked a BPF program type, and one contained no recognized program. A
successful libbpf `bpf_object__load()` with no programs is not a verifier pass.
The x86 front end preserves the x86 ABI; sampled `file` (184 bytes) and
`eventfd_ctx` (48 bytes) sizes match the guest kernel BTF, but whole-tree
field-layout parity and native pointer provenance remain unproved. Arena
compat isolation is not verification.
The table maps 223 of 302 callsite asm forms and classifies 284 of 384
module directive lines as removable export metadata; neither register
intrinsic is mapped. Round 1 emitted BPF ELF for 24/139 entry closures. A
round-2 trial added 13 generic per-CPU and CPU-query import declarations,
but codegen stayed 24/139 and the KVM guest still reached no verifier
program. Its trial table is retained as evidence; those mappings are absent
from the active table because whole-tree pass coverage did not rise.

Round 3 lowers the generic x86 `cmpxchg` old-value and success-flag forms,
and atomic increment/decrement with a zero flag, to LLVM atomics. The table
is generated by semantic class in `x86_ir_round.py`; it covers 233/302
callsite forms (plus two compiler-empty forms the BPF backend accepts).
This raises BPF codegen to 31/139 without losing a prior success. All 31
were tried in KVM. None reached the verifier or a takeover: 23 fail external
BTF lookup, six have an unrecognized native extern section, one lacks a BPF
program type, and one contains no program. `x86_report_round.py` joins the
guest case log to each component's coverage row.

Round 4 reuses M2's `ebpfos-arena-abi` LLVM pass after retargeting and links
the generic arena map IR compiled from `archive/history/retired-experiments/modules/net/arena-runtime.h`
with `clang-18 -target bpf -fshort-wchar -O2 -g -S -emit-llvm`. The
`-fshort-wchar` flag matches x86 Kbuild module flags. The planner's
`p-x86-aggregate-imports` pass also converts by-value aggregate arguments
and returns at direct declaration calls to pointer slots and a generated
`__ebpfos_byval_*` import. These are ABI contracts for future typed wrappers,
not bound services. The two passes raise BPF codegen to 32/139 (efivarfs is
new); all 32 were attempted in KVM, with zero verifier or takeover entries.
Twenty-eight stop at missing external BTF, two at native extern sections,
one at missing program type, and one at no program. The full M2 pass alone
was tried first and left codegen at 31/139. Raw diagnostics are in the ignored
`results/p-x86-20261001/{round-4,round-4-byval,kvm-verifier-round4}/`.

Round 5 adds semantic IR lowering for x86 bit test/set/clear, byte atomic
masking, atomic exchange, and trailing-zero count. The active table maps
243/302 callsite forms. Whole-tree codegen rises to 34/139, adding
`proc_coredump_filter_operations` and `signalfd_fops` with no lost successes.
All 34 BPF ELFs were attempted in KVM: 30 miss external BTF, two have
unrecognized native extern sections, one lacks program type, and one has no
recognized program. Verifier and takeover remain zero. Atomic bit offsets
are lowered as word offset plus bit within the word; no alignment or foreign
pointer provenance is inferred from that arithmetic.

Round 6 recognizes the x86 `__put_user` inline-asm family and lowers it to
one unresolved `bpf_ebpfos_effect_put_user(ptr, u64, u32)` import returning
the Linux error code. The pass removes the paired x86 `rsp` read/write
intrinsics only when their use chain is exactly the asm's stack-preservation
output; unrecognized register uses remain. The effect still needs U's typed
binding and fault/ownership contract. Four additional forms raise table
coverage to 247/302; `ns_file_operations` raises codegen to 35/139. KVM
attempted all 35, with 31 missing external BTF, two native extern-section
stops, one missing program type, one no program, and zero verifier/takeover.

Round 7 adds the matching `__get_user` family as an unresolved
`bpf_ebpfos_effect_get_user(ptr, u32, ptr)` import. It initializes the
result slot to zero for the fault path and removes only the paired x86 `rsp`
save/restore intrinsics. Two more forms make 249/302 active mappings;
codegen rises to 37/139 (autofs root and FAT file), without a lost success.
KVM attempted all 37: 33 miss external BTF, two have native extern sections,
one lacks program type, and one has no program. Verifier and takeover remain
zero. The effect needs a typed U binding and a checked user-pointer/fault
contract before it can run.

Round 8 trial mapped generic per-CPU increment/decrement imports and atomic
add/sub flag forms. It stayed at 37/139 codegen; KVM tried all 37 and reached
zero verifier/takeover entries. Those mappings are archived in
`x86-asm-table-round8-trial.tsv` and are absent from the active table under
the design's coverage-improvement rule. A separate private-function ABI
packing trial changed some 6+ argument definitions and reduced the call-ABI
first-stop cluster from 30 to 27, but also left codegen at 37/139, so that
pass was removed. Of the 30 current call-ABI stops, a diagnostic grouping
finds 13 indirect foreign-ops calls, nine locally defined functions with
more than five arguments, and eight variadic native imports. The indirect
and variadic calls need typed boundary/import contracts; register packing
alone cannot make them callable or verifier-safe.

Round 9 applies U's committed `u-bound-imports` pass after M2's arena ABI
pass, using U's generated `pairs.tsv`. The pass renames only bound `fget`
and `fput` declarations to registered BTF kfunc imports. Ten of the 139
closures contain a bound declaration; one of those ten (`ns_file_operations`)
emits BPF ELF. Codegen stays 37/139. The guest kernel has U's generated
`fget`/`fput` wrappers, and all 37 ELFs were retried in real KVM. No program
reached the verifier: 33 still miss another external BTF symbol, two retain
native extern sections, one lacks program type, and one has no program. In
`ns_file_operations`, the next loader stop is `may_see_all_namespaces`.
The binder is optional in `x86_codegen_round.py` through `--import-plugin`
and `--bound-pairs`; it does not rename unbound imports.

Round 10 specializes direct calls to variadic declarations with more than
five arguments into generated fixed-signature imports, then uses M2's arena
ABI packer. The generated symbol includes a stable hash of the argument
types. `P_X86_VARIADIC_RECORD` records the native symbol, fixed signature,
and packed field offsets; the committed `x86-round-10/variadic-imports.tsv`
lists 20 uses and 13 distinct generated signatures. They are **unbound**
until a typed wrapper can reproduce the native format and pointer semantics.
Codegen rises to 39/139 (proc mountinfo and timerfd), with no lost success;
the first-stop call-ABI cluster falls to 23. KVM attempted all 39 and still
reached no verifier or takeover: 34 miss external BTF, three have native
extern sections, one lacks program type, and one has no program. A separate
byte-exchange trial did not increase codegen: LLVM 18 BPF rejects 8-bit
atomic exchange. Its rule was removed.

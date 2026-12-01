# Typed-export loader handoff

Workstream I's compiler fixes are `fbf1d53a` (standard `.text` typed export,
stock `fentry/<source>` admission root) and `d02a7f66` (live native-global
`.ksyms` imports with LLVM-emitted extern BTF). Both preserve actual native
argument/result types. No verifier change, ELF repair, Linux body rewrite or
Python product generator is used.

Build the route plugins with
`tools/componentizer/function_route/build-compiler.sh BUILD LIBBPF_BUILD`.
Keep R's existing `ebpfos-route-publish-entry,verify` entry step. Add a normal
lowering step **before** its final ABI/constant-table/internalization step:

```json
{
  "stage": "lower",
  "plugins": ["BUILD/route_globals.so"],
  "passes": "ebpfos-native-globals,globaldce,verify"
}
```

Supply the matching `EBPFOS_NATIVE_ADDRESSES` and binary `EBPFOS_ROUTE_BTF`
(or `EBPFOS_TYPE_BTF`). Existing R configuration supplies both. Native
globals with matching-image symbols become live imports, including static
call keys; compiler-owned counters/maps/licenses remain component storage.
No initializer snapshot is used in place of mutable Linux state. Missing
debug descriptions for assembler/linker integer/array storage are emitted
from LLVM types; opaque pointers without source descriptions fail explicitly.

`audit.c` is a host-only C libbpf opener. Feed it the completed build table's
object paths. It reports the original libbpf diagnostic and root count; it
never loads, rewrites or substitutes a program. The regression tests verify
actual object opening and binary BTF. Opening alone establishes neither
stock-verifier admission nor KVM execution.

The complete frozen-pipeline rerun is recorded under
`results/i-loader-20261005/`, with objects in the reused
`.build/i-indirect/entry-preserved-cohort/objects/`. Its extraction inventory
is R's pinned native-cut inventory, and all other plugins are frozen from
R's 784-object recipe. KVM publication/running counts belong to R's one-round
load-and-substitute run using these same objects.

The completed paired audit is **784 compiled -> 784 compiled**, with all
1,031 per-function compiler stages unchanged: 205 codegen failures, 40 entry
failures and two lowering failures. **0 -> 784 objects open with libbpf v1.8**.
Each has exactly one load root, program type 26 (`TRACING`) and attach type
24 (`TRACE_FENTRY`). The first host-open barriers move as follows:

| First barrier | R baseline | Corrected objects |
|---|---:|---:|
| Typed export outside `.text` | 681 | 0 |
| Native-global section relocation | 68 | 0 |
| Missing native extern BTF declaration | 35 | 0 |

Raw `host-open.tsv`, `host-open.log`, `host-open-summary.json`, `build.tsv`,
`summary.json`, `comparison.json` and the effective `compiler-config.json`
are under `results/i-loader-20261005/`. Large completed compiler logs are
compressed individually. The **same audited 784 objects** remain available
for R in the reused build directory; no separate object form is produced
for execution. The C++ publisher/global regression tests, indirect/static
dispatch tests, native-cut callback differential tests and native entry tests
pass. No additional product-path Python or regex was added or restored.

**Admitted, composed and exercised counts remain unmeasured for this run.**
Opening performs no verifier load, admission, publication or execution. The
measured movement is compiled **+0**, host-open successes **+784**; no running
gain is claimed until R's KVM round.

## Native typed-entry integration

L1 kernel `de109b8a1` implements the agreed enter/exit lease and fault channel
in [runtime/README.md](../../../runtime/README.md#native-typed-export-interface-i--s).
S's independent KVM lease tests are in `results/s-typed-lease-20261005/`.
I's compiler-emitted canonical PELT check is
`results/i-typed-slot-20261005/native-kvm/console.log`:

- **1 compiled / 1 stock-admitted / 1 composed / 1 BusyBox-exercised**.
- **13,100** native differential calls, zero mismatches; ordinary BusyBox
  workload **60 compiled calls / 0 fallbacks**, identical SHA256 output.
- Synthetic fault before effects: **1,000** separately counted native
  fallbacks; its typed result is ignored. The fixture is not a cohort unit.
- Rollback reloads the same object as a fresh admission; a retired admission
  cannot be republished. It checks 100 compiled calls after rollback.
- Drain prevents compiled entry; native callers reach counted fallback.

The same actual LLVM/BTF signature is used by the native bridge and the
verified export. The stock fentry root is loaded but never attached or called
for native execution. No context/result adapter is on this path. Existing
context size 96 is solely the admission descriptor constant.

The first KVM attempt exposed a real pre-verifier native-global barrier:
`runnable_avg_yN_inv` has no VAR in kernel BTF. The generic globals pass now
retains immutable integer tables whose addresses are used only for ordinary
integer loads as verifier-visible constant data. Mutable/escaping globals,
including static-call keys and ops pointer tables, stay live imports. The
failed console is retained as `pelt-native-global-console.log`.

For this focused probe the movement is **1/0/0 -> 1/1/1** for compiled,
admitted and composed, with one BusyBox-exercised function on the native typed
path. This is not a full 1,031-function census or an increment to historical
redirection counts. The complete frozen-recipe compile finishes **784 -> 784 compiled**, with
**205 codegen / 40 entry / 2 lowering failures** and no stage changes across
all 1,031 functions. All **784/784** emitted objects open with libbpf v1.8,
with one TRACING/FENTRY root each. Raw comparison, host audit and effective
compiler configuration are under `results/i-typed-slot-20261005/cohort/`.
The same rebuilt objects are ready for R in the reused
`.build/i-indirect/entry-preserved-cohort/objects/` directory; no separate
execution form is emitted. Full-cohort admitted/composed/running counts stay
unmeasured here. The native typed-path focused running count is **one**.

Reproduce against an owned kernel snapshot and its reused output directory:

```sh
# Bootstrap L1 first; the compiler reads its opaque call layout from BTF.
cp BUILD/vmlinux .build/i-indirect/typed-runtime.vmlinux
EBPFOS_ROUTE_BTF=/workspaces/canonical/20261004-f696333e3/vmlinux \
EBPFOS_ROUTE_RUNTIME_BTF=$PWD/.build/i-indirect/typed-runtime.vmlinux \
EBPFOS_ROUTE_TYPED_ORACLE=1 \
opt -load-pass-plugin=.build/i-indirect/typed-live/route_binding.so \
  -passes=ebpfos-route-native-binding,verify ENTRY.bc -o NATIVE.bc > CONTRACT.json
archive/experiments/i-indirect/typed-entry/run-kvm.sh SOURCE BUILD PROVIDER.o CONTRACT.json RESULTS
```

`ENTRY.bc` is emitted by `ebpfos-route-entry` from the canonical PELT unit and
native ABI dictionary. The runner emits native bindings in normal Clang
Kbuild, using the same source contract and the bootstrap runtime layout.
Its C fixture is diagnostic and declares the actual PELT prototype; it does
not reproduce the Linux body. The synthetic BPF fault fixture is handwritten
test code, excluded from the compilation/BusyBox metric. Product-path Python
and regex added/restored/removed in this integration step: **0 / 0 / 0**.

## Compiler-produced borrowed-pointer entry

`6d95cf35` adds the generic LLVM/BTF pointer-result emitter. The follow-up
keeps reachable pointer-returning definitions static in both LLVM and BTF;
LLVM internal linkage alone left the native source's debug FUNC global and
the stock verifier correctly rejected its pointer return. The failed KVM
console remains `source-global-rejection-console.log` in
`results/i-pointer-entry-20261005/native-kvm/`.

The corrected compiler-produced entry runs through S's checked native lease
backend in four-vCPU KVM: **one diagnostic fixture compiled, stock-admitted
and composed**, 4,000 native pointer/NULL differential calls, zero mismatches,
zero fallbacks and zero active invocations after return. Rebinding a fresh
copy of the identical object leaves the old epoch's count unchanged. A
synthetic fault before effects returns `EIO` independently of the typed
pointer result, preserves the first fault and releases the lease. Fresh
admission rollback restores 1,000 correct calls. LLVM
extracts S's untouched Kbuild fixture definition, emits the entry and result
map, validates the actual ABI and produces the loaded object. The driver
uses S's existing typed native-call oracle; it generates no kernel stub.
These fixture calls are excluded from the BusyBox cohort and running metric.

```sh
sh archive/experiments/i-indirect/typed-entry/run-pointer-kvm.sh \
    .build/tools/s-direct-slot/bzImage .build/tools/s-direct-slot/slot-bench.o \
    results/i-pointer-entry-20261005/native-kvm
```

The native prototype remains unchanged. L1 executes the checked FENTRY root,
which calls the static typed helper and stores the result directly in a
complete native STRUCT-typed `kptr_untrusted` field. No scalar carries pointer
authority. Non-struct pointers, aggregate results and referenced-pointer
ownership transfer remain excluded. Pointer lifetimes remain the native
caller's responsibility. No verifier rule/budget or Linux body is changed.
Product Python and regex added/restored/removed: **0 / 0 / 0**. The focused
diagnostic movement is **1/0/0 -> 1/1/1** (compiled/admitted/composed); the
canonical BusyBox running gain from this fixture is **zero**.

### Paired de109 cohort census and compiler handoff

The frozen 1,015-function de109 recipe moves **779 -> 768 compiled,
7 -> 7 stock-admitted, 0 -> 0 end-to-end running**. Twenty-six non-struct
pointer results stop explicitly at entry; 15 already failed codegen and 11
previously emitted unadmitted objects. All 768 final objects open with libbpf
and have one TRACING/FENTRY root. No admission changes occur among retained
objects, and no formerly admitted object is lost. This is separate from M2's
later 992-function 4a73 matching-image cohort and the archived 1,031 set.

The full rebuild caught two generic emission regressions: remapping a local
type could clone an unlisted compile unit (83 missing-BTF objects), and
`llvm.used` created unique GNU-retained `.maps` sections (six bad relocations).
The emitter now preserves module CU roots. **R must append
`ebpfos-route-finalize-maps,verify` from `route_publish.so` after its final
internalization and before codegen.** That C++ pass exports map definitions
and uses compiler retention without unique GNU-retained sections. No ELF
or bytecode is edited. The corrected pointer entries (135) were rebuilt
through the same recipe; other outputs are byte-for-byte retained.

Raw `measured-summary.json`, `build.tsv`, `stock-loads.tsv`, host audit,
effective config and plugin hashes are in
`results/i-pointer-entry-20261005/cohort/`; the reused object directory is
`.build/i-indirect/entry-preserved-cohort/objects/`. Stock KVM output is in
`cohort-load/`, with exact-object transport retries in `cohort-load-retry/`
and `cohort-load-final-retry/`. The init script now waits two seconds before
reboot so the final compressed case reaches the host. Failed logs remain.

Unchanged indirect/static dispatch: **217** canonical sites, candidate sizes
**0..807**, median **15**, from R's whole-program inventory. The indirect,
static-key and cut-callback differentials pass; the route suite passes 32
tests with one optional control-plugin test skipped. Final pointer/fault
execution is `results/i-pointer-entry-20261005/final-native-kvm/console.log`.
No full-cohort bindings were installed in this admission census. The measured
movement is **compiled -11, admitted +0, end-to-end running +0**.

### Wide native entries and by-value arguments

The publisher now selects S's checked-root native backend when the actual
LLVM entry has more than five arguments or a `byval` record. The native
caller keeps its real prototype. LLVM folds the forwarding wrapper and uses
ordinary private-call argument packing; a native `byval` definition is folded
with LLVM's inliner after its argument bytes are copied from the BTF context.
Scalar results use the existing result service and faults use the independent
invocation status. No packed private helper is advertised as a native export.
The final validator retains and checks the executable context contract.
The standard `prepare_unified.py` recipe now appends the map finalizer.

The frozen 1,015-function de109 cohort moves **768 -> 775 compiled,
7 -> 7 admitted**. The 23 affected entry units were rebuilt using the same
cut units and frozen other plugins; the prior 768 object files were reused
unchanged. Stage totals are **775 built / 173 codegen / 65 entry / 2 lower**.
All 775 exact objects open with host libbpf, and a complete matching-image
KVM load census has 775 verdicts. Seven newly emitted functions remain
rejected at later import or verifier barriers. No full-cohort native bindings
were installed; full-cohort substitution remains unmeasured. The dispatch
inventory stays **217 sites**, candidate sizes **0..807**, median **15**.

S's untouched Kbuild eight-word ABI oracle, including a struct passed on the
native stack and a following register argument, is compiled by these passes
and runs through the native lease in four-vCPU KVM: **1 diagnostic compiled /
1 stock-admitted / 1 composed**, **3,000** native comparisons, rebind, separate
first `EIO` fault and fresh-admission rollback, with no active lease after
return. The synthetic fault body is test code. Both fixtures are excluded
from the BusyBox metric. Reproduce with:

```sh
sh archive/experiments/i-indirect/typed-entry/run-wide-kvm.sh IMAGE SLOT_BENCH.bc VMLINUX RESULTS
```

Raw evidence is `results/i-wide-entry-20261005/`: `measured-summary.json`,
`cohort/build.tsv`, `cohort/host-open-summary.json`,
`cohort-load/stock-loads.tsv`, `cohort-load/guest-wire.log`, and
`final-native-kvm/console.log`. The final contract uses the existing shared
context metadata table, so component extraction retains and renames it.
The seven rebuilt objects are byte-for-byte identical to the objects in the
complete KVM census (`cohort/contract-format-comparison.json`).
The route suite passes 35 tests (one historical
control-plugin test skipped); indirect/static and cut-callback differentials
still pass. No deleted Python generator was restored or called. Product-path
Python/regex lines removed in this step: **0 / 0**.
Measured movement: **compiled +7, admitted +0, end-to-end running gain +0**.

### Native callback identity after runtime instrumentation

The frozen c58 source/runtime round has **1,016** functions, separate from
the current canonical manifest. Instrumenting its native runtime renumbered
local LLVM symbols. C++ now resolves address-taken local definitions by their
source declaration and compilation unit against actual callable ELF entries
and DWARF in the live vmlinux. It adds 69 source-name address aliases; all
5,232 such definitions resolve uniquely. No numeric-suffix or base-name
guessing is used. `prepare_unified.py` freezes the executable and the standard
driver calls it before extraction/build; Python only invokes the compiler.

Rebuilding the 44 dispatch-link failures with R's frozen other passes gives
**743 -> 766 compiled**, with **172 codegen / 65 entry / 11 extract / 2 lower**
failures. All 44 link failures disappear; 21 reach later code-generation
failures. The 743 prior object files are reused exactly. The final resolver
also resolves three header-local identities absent from the initial trial;
none is a symbol in the 44 affected units. Raw configuration, that audit,
build tables, compiler logs and host-open audit are under
`results/i-native-identity-20261005/`. The frozen recipe still has **88 host
open failures** (81 missing/corrupt object BTF, six map relocations and one
extern BTF error); **678/766** objects open. This recipe predates the later
CU-root/map emission fixes; no object is repaired.

A complete matching-image four-vCPU KVM census attempts all 766 objects and
admits **10**, unchanged. All ten run substituted together through the native
typed leases in a second KVM round: **10 composed / 10 BusyBox-exercised**,
**637 compiled calls / zero fallbacks**, and matching workload output.
The 23 newly compiled functions have 20 libbpf load/import failures and
three host-open failures, including stale native-local import spellings.
Raw `cohort-load/guest-wire.log`, `stock-loads.tsv`, and
`composed/{guest-wire.log,composition-load-summary.json,composed-outcomes.tsv}`
retain all verdicts. The native image is R's completed c58 instrumented build,
not the host kernel. Dispatch candidate sizes remain **217 sites, 0..807,
median 15**. Native/static dispatch host differentials and the identity tests
pass. Thirteen focused orchestration tests complete (one optional skip); the
broader suite retains five failures and one error involving frozen plugins
and a BTF load diagnostic in `unified-tests.log`.

Product-path Python/regex lines removed: **0 / 0**; no deleted generators
were restored or invoked. Relative to R's completed c58 composed baseline,
measured movement is **compiled +23, admitted +0, end-to-end running +0**.

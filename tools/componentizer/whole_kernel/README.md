# Whole-kernel function census

`prepare.py` archives the parent repository's pinned kernel commit into an
isolated directory, copies the minimal KVM config, enables upstream
`CONFIG_LTO_CLANG_FULL` and the four workload modules, builds the image, and
replays the saved `vmlinux.o` link with LLD `--save-temps`. The selected
`vmlinux.o.*.opt.bc` is the linked, optimized LLVM IR for the exact guest
image. Keep the build outside the shared checkout when other lanes are active.

```sh
python3 tools/componentizer/whole_kernel/prepare.py \
  --out /tmp/ebpfos-m2-lto --config .build/kernel-x86_64/.config
python3 tools/componentizer/whole_kernel/modules.py \
  --build /tmp/ebpfos-m2-lto/build --out /tmp/ebpfos-m2-lto/modules
python3 tools/componentizer/whole_kernel/run.py \
  --ir /tmp/ebpfos-m2-lto/lto-vmlinux.o.0.4.opt.bc \
  --image /tmp/ebpfos-m2-lto/build/arch/x86/boot/bzImage \
  --bound-pairs results/u-imports-final-20261001/pairs.tsv \
  --link-unit vmlinux --out results/<run>/vmlinux --preflight
```

`modules.py` reads every entry in the configured build's `modules.order`.
For modules whose Kbuild link has already replaced source bitcode with native
ELF, it replays the saved Clang command with `-emit-llvm` and the same config,
then runs the module's LLD optimization with `--save-temps`. Its manifest
names each separate module link unit. Pass the same `--pass-revision` to every
`run.py` invocation so the aggregate uses one committed F/P/U pass set.

`split.cpp` inventories every defined function and emits a separate LLVM
bitcode unit for each direct-call closure. It builds each unit from referenced
globals, without cloning the entire linked module. A direct callee defined in
the same LTO link unit is included; external declarations are donor edges and
indirect calls are counted separately. Module-level x86 assembly is excluded from a
function slice; calls into assembly-defined symbols remain donor edges.
With `--cut-native-callees`, a direct callee with an exact matching-image
address and BTF `FUNC` name becomes a typed, counted native import. A callee
without BTF stays compiled in the unit. `--provider-coverage` optionally
reads an earlier matching-image cut result and links bodies of admitted
callees as compiled providers; the combined unit must pass the stock verifier
again. This is static provider composition, not a call between independently
loaded BPF programs. `bindings.tsv` records each choice per root.
With `--provider-targets`, the table selects the initial provider edges.
Their reachable dependencies also bind to compiled bodies when the coverage
table admits them, including calls through local helpers and callback
inventories. Rejected or unmeasured dependencies retain the native cut.
These bindings reduce native callees without changing verifier call limits;
the final linked importer still needs its own stock-verifier admission.
Calls through non-interposable LLVM aliases follow the same cut and provider
decisions as direct calls. Alias chains resolve before the slice is cloned.
The C++ cut authority tool emits the exact-image BTF FUNC inventory with
`cut-authority --btf-functions vmlinux names.txt`. The Python runner only
orchestrates that tool; it does not inspect BTF or source text itself.
`--argument-writes effects.tsv` emits scalar stores at constant argument
offsets, excluding unknown calls, pointer stores, atomics and volatile effects.
The C++ authority tool accepts the same table and checks every store against
its BTF struct argument, rejecting writes that overlap pointer fields.
This kernel pin requires trusted struct arguments for
ordinary kfunc calls by default; the stock checker validates the caller's
pointers. Native buffer writes and reference lifetimes
need separate contracts. In a unified recipe, `argument_write_contracts: true`
enables both outputs; `cut_authority_priority` optionally supplies observed
admission/first-denial counts to select within the existing hook capacity.
The splitter's non-sleeping body inventory excludes stores, atomics and
volatile accesses. A caller is proven only after every direct callee's body
is proven; unknown callees, indirect calls and recursive cycles stay excluded.
Pure value intrinsics use LLVM's memory and side-effect attributes;
effectful intrinsics stay excluded.
This body proof supplies the authority generator's read-only argument rule;
it does not supply a returned pointer's lifetime or a buffer size contract.
After the C++ authority tool classifies a first cut, a second split may use
`--native-authority-report report.tsv` directly. A source-backed import that
the generated kfunc set cannot register stays in the compiled unit; a
registered import stays a counted native call. This choice is recursive, so
the second cut must be compiled and verified on its own merits.
The cut driver runs whole-LTO callback candidate discovery before streaming
the units. This keeps source signatures and targets established by stores
outside a root's closure available to the existing typed dispatcher, instead
of emitting unsupported BPF indirect calls after those stores are cut away.
Native lifetime sections on selected definitions are mapped to BPF `.text`,
`.data` or `.rodata`. This only changes object placement: the instructions,
initializers and direct-call structure are preserved. Other Linux data
sections, including per-CPU and tracepoint state, remain visible to the
normal compiler and loader failure path.
For a non-relocatable guest image, `--native-addresses PATH` supplies unique
`symbol HEX_ADDRESS` pairs from that image's linker map. The splitter uses a
native function's address in copied global initializers, including when its
body is also compiled as a BPF subprogram. Direct calls still target the
compiled body. This preserves the source table's pointer identity and removes
data-initializer relocations that libbpf cannot bind to local kernel functions.
It grants no kernel-pointer type to BPF: a value loaded from such a table is
still a scalar to the stock verifier. A relocating image needs its actual
runtime addresses from the component route; linker addresses alone are valid
only for an image booted without relocation.
`run.py` streams selected units into a bounded compiler queue and checkpoints
coverage. `--resume` continues a partial run; `--retry-incomplete` retries
cases from an interrupted guest batch while keeping the first raw guest log.

`--preflight` runs P's exact x86 operation inventory on the linked IR once.
An operation with no P lowering rule is a deterministic front-end stop for its
function and every direct caller whose unit includes it. Those rows count as
BPF compilation failures, without emitting an object or attempting a guest
load. The module build cross-check found no false stops among 299 module
functions, including 222 that compiled to BPF without this shortcut.
`run.py` uses F's synthetic entry, P's x86 lowering and C++ KOperation data,
U's bound-import pass, and the generic arena ABI pass before
LLVM BPF codegen. Successful BPF objects are loaded in batches by F's loader
inside a real four-vCPU KVM guest. Codegen, loader admission and verifier
acceptance are separate columns. No function executes as a live component in
this census. Arena compat isolation is not verification.

Built-in P snapshots with the C++ KOperation data pass emit all headers and
manifests into `koperation-data/` before per-function compilation. The driver
invokes `p-x86-koperation-data,verify` on the pinned input module; Python does
not produce those data bytes. Historical compiler snapshots before this
interface and explicit `--p-plugin` overrides skip it. The deleted Python
classifier and its source-text family detection are no longer executed.
Raw source/compiler failures and preflight decisions are retained; empty
legacy class labels do not imply supported semantics. Actual intrinsic
identities and remaining requirements are in the C++ manifest.
Every backend attempt now runs the static-stack snapshot rule, including
unoptimized, assembly, trailing-zero and memset retries. A no-op transform
uses the original IR; dynamic allocations and escaped snapshots remain
unchanged. `--no-dead-stackframes` supplies a control. The final stack pass
defaults to HEAD independently of `--pass-revision`, like the intrinsic
retry passes; `--dead-stackframes-revision` or `--dead-stackframes-plugin`
pins it explicitly.
Defined-call ABI packing keeps original entry-block fixed allocations in the
new argument-decoding prologue. Leaving them in the cloned body would make
LLVM treat them as dynamic and introduce stack snapshots during inlining.
Variable-size and originally conditional allocations keep their original
placement.
After every successful codegen path, `normalize_map_exports.py` exports all
live map definitions in `.maps`/`maps` through ELF symbol binding and BTF VAR
storage linkage. LLVM internalization can make these definitions local;
libbpf requires allocated global map linkage. The rule does not retain unused
maps or change map contents, BTF type layouts or sections.
Local map references also need exported OBJECT relocations: LLVM emits a
SECTION reference with a map-offset addend, whereas libbpf selects a map from
the symbol's section offset. The emitter transfers this addend to the map
symbol and clears the LDIMM64 relocation placeholder. Instruction structure,
calls and branches remain unchanged; distinct maps keep distinct identities.
It can also repair frozen objects before a paired guest census. The regression
is `python3 tools/componentizer/whole_kernel/test_map_exports.py`.
`--entry-context` optionally supplies the synthetic caller's preemption
context after U import lowering. The compiler composes the effects of stock
`bpf_preempt_disable`/`bpf_preempt_enable` calls through direct callees and
acyclic control flow with a uniform exit delta. It inserts the required
disable calls before the extracted source call and balances any remaining
depth afterward. It leaves source bodies unchanged; loops, recursive calls,
unknown callbacks and unequal exit deltas receive no context lowering.
This is compiler effect composition, not a safety proof. The stock verifier
still checks the resulting program, including context balance. The inferred
precondition belongs to this diagnostic wrapper; live substitution needs
the actual native caller's state and ownership contract.
`--entry-context-revision` can pin this pass separately from
`--pass-revision` for a paired comparison. The matching-image set result is
in `experiments/m2-busybox-set/entry-context-round.md`.
The optional F guest runner watchdog is set to 60 seconds per load by default
(`--case-timeout 0` disables it). A timed-out verifier attempt is recorded as
`verifier_timeout`, never as a verifier rejection or acceptance.

The `--start`/`--count` and `--chunk` arguments allow a large census to be
resumed in measured ranges. A zero `--count` means all remaining functions.
`--function-file` selects exact defined function names, one per line, and can
be combined with a range. Missing or ambiguous names stop the run instead of
silently changing the measured set.
`--kop-ids` accepts the two-column output of
`tools/componentizer/plan/koperation_image_ids.sh BZIMAGE` and passes those
matching-image BTF IDs to P's ready KOperation lowerings. LLVM 18's direct BPF
object writer can fail with `Not supported instr: <MCInst 26>` on these
sidecars. For that exact failure, the driver emits BPF assembly with `llc`
and an ELF with `llvm-mc`; both logs are kept, and the resulting ELF takes
the same guest verifier path.
`prune_unit.cpp` runs by default after P lowering; `--no-prune-dead-data`
retains unreachable native definitions for a control run. The pass keeps
definitions reachable from the extracted BPF entry, its direct calls,
live data initializers and required license/map sections, then runs LLVM
`globaldce`. It removes data made dead by lowering while preserving native
addresses still used by source code. The paired matching-image KVM trial is
reported in `experiments/m2-busybox-set/dead-data-prune.md`; the global
baseline above does not enable this option.
`native_global_btf.py VMLINUX USES_TSV OUT_TSV` compares globals in an
`extern_use_audit.cpp` report with ELF symbols and BTF VARs in the exact guest
image. It identifies which native references can be represented by BTF
variable imports and which need a route-supplied or generated L1 reference.
For a whole-image callback audit, `global_ref_audit IR EXTERNS_TSV OUT_TSV
--transitive` follows each root's direct-call closure and records direct
function-address operands as well as globals whose initializers contain the
callback. Pass its output to `native_global_btf.py` with
`--column parent_global` to compare the referenced globals with the exact
guest vmlinux.
Raw IR, per-function logs, guest logs and coverage are retained under the
specified output path; commit only an aggregate table and short summary.
The full pinned LTO baseline and its ranked failures are in
`global-baseline.md`. `summarize.py` checks inventory completeness, pending
guest cases, pass revisions and matching guest-image hashes before writing
the report.

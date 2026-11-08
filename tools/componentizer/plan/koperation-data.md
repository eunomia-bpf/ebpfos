# P/Q KOperation data interface

`koperation_data.h` is part of the C++ instruction lifter. The
`p-x86-koperation-data` module pass emits the existing L1 data headers and
report manifests. It leaves the input module unchanged.

```sh
clang++ -fPIC -shared -O2 tools/componentizer/plan/x86_ir_pass.cpp \
  -o results/p.so $(llvm-config --cxxflags --ldflags --libs core passes mc mcparser x86)
P_X86_KOP_DATA_OUT=results/kop-data \
P_X86_KOP_CANDIDATES=archive/experiments/p-planner/kop-opcodes/candidates.json \
  opt -load-pass-plugin=results/p.so -passes=p-x86-koperation-data \
  -disable-output /dev/null
python3 tools/componentizer/plan/test_koperation_data.py --plugin results/p.so
```

`P_X86_KOP_CANDIDATES` is optional diagnostic input. It supplies no proof or
native recipe. An absent or empty value removes `candidate-opcodes.tsv`
from a reused output directory; other files are retained. Candidate and intrinsic
report fields use TSV quoting for embedded tabs, newlines and quotes, preserving
the source spelling and LLVM symbol names as single fields. The reviewed
catalog is C++; LLVM's MC parser produces MCInsts
and MCCodeEmitter produces every native byte. Encoding happens while the
MCContext is alive. Unresolved fixups and explicit `.reloc` directives are
rejected: the latter reach a separate MC callback whose default implementation
discards the relocation. Literal source bytes are
decoded with MCDisassembler and must represent one instruction; source and
bound encodings must agree. Fill, padding, alignment, offset and LEB directives,
and symbolic data expressions, require source lifting and are rejected here.
MCStreamer's default callbacks can discard their emitted bytes; accepting that
stream could falsely bind a padded source sequence to a single opcode. Concrete
integer directives still emit literal bytes and undergo the same exact decode.
Section switches outside the default text section and subsection switches
also require section-convention lifting. The encoder checks LLVM MC's section
callbacks: an instruction emitted into `.data` or an alternative section
cannot advertise a text opcode merely because its bytes match. Explicit
`.text` and `.section .text` remain supported.
No subprocess `llvm-mc` output is parsed.

P can use `lookupBoundOpcode(EncodedInstruction)` after normalizing operands
to the recipe ABI. It matches both MC opcode and encoding: CR0/CR2/CR3/CR4
share `MOV64rc` but have different operands. The returned `requirement` remains
mandatory. A descriptor match does not establish IRQ scope, stack ownership
or authority for a new address space. The CR3 write recipe is only an adjacent
read-and-unchanged-write reload. CR4 writes and INVPCID remain without a
recipe. The [source contracts](../../../archive/experiments/p-planner/kop-opcodes/interface.md)
and [pointer-pair contract](../../../archive/experiments/p-planner/kop-pointer-tags/interface.md)
remain the integration boundaries.

P can also pass an existing parsed `MCInst` directly to
`bindMCInstruction(instruction, info, emitter, subtarget)`. Call it while the
instruction's `MCContext` and any expression operands are alive, for example
inside the streamer's instruction callback, after normalizing operands to
the reviewed ABI. The `Expected<const OpcodeRecipe *>` result is an error for
unresolved fixups, null for an unreviewed opcode/operand encoding, or the
reviewed recipe with its source requirement intact. `encodeInstruction` is
the shared encoder behind this API and the data pass's streamer. Neither API
parses assembly text supplied by the caller. A direct-MC regression constructs
RDTSC and CR0/2/3/4/8 reads, CR3/4 writes and a symbolic CALL through MC objects;
it checks operand discrimination, the CR3 reload requirement and relocation
rejection.

For the already separate pointer/flags representation, P can use
`bindPointerTagMCInstruction(instruction, info, emitter, subtarget)` while
the MC context is alive. Normalize the scalar AND operands to RCX after
establishing the [pointer-pair contract](../../../archive/experiments/p-planner/kop-pointer-tags/interface.md).
The result is an error for unresolved fixups, null for an unreviewed encoding,
or a `PointerTagRecipe` containing mask 1, 3 or 7, the MC-encoded native
sequence, four vanilla BPF proof instructions and the source requirement.
Both operand width and register encoding must match. Pack the image's
`bpf_ebpfos_kop_ptr_tag_parts` BTF ID with the returned mask as documented in
that contract. `pointerTagRecipes()` is also the data emitter's catalog, so
the binder and emitted data use the same recipes. This API establishes no
typed pointer from a scalar or raw tagged word.

`opcodeEncodings()` encodes the immutable reviewed opcode ABI catalog once
per compiler process. Both `lookupBoundOpcode` and the opcode/BTF manifest
emitters consume that catalog, avoiding another MC parse for every source
lookup. It retains only opcode names and encoded bytes after the MCContext
dies. Source instructions are still encoded in their live context and matched
by opcode and bytes; source requirements and unresolved-fixup errors are
unchanged.

P's control-register-read and INVLPG binders use this API through `asm_lifter::parse`'s
optional `ParsedInstructionObserver`. The observer runs in the streamer's
instruction callback with the live context, target, register/instruction
tables and subtarget. The binder retains its source shape and constraint
checks, normalizes its constraint-bound scratch register to the recipe's RAX
or RDI ABI in a copy of the MCInst, then selects the descriptor by the encoded
operands. INVLPG keeps its source scalar address unchanged; offsets, indexes,
segments, extra instructions and pointer inputs remain unbound by this
address-only binder. CR8 stays unbound. Observers must copy results needed after parsing, rather
than retain context or expression pointers.

Source asm bindings also require an x86-64 module triple. Inventory keeps
foreign or unspecified source sites in its form record but never marks them
ready for these descriptors. Lowering uses the source architecture captured
before the pass retargets the module to BPF. This applies to balanced RFLAGS
reads, INVLPG, CR reads/current-CR3 reloads, RDSEED64, CPUID and timestamps;
the catalog data emitter itself does not require a source module. A regression
reproduces the formerly accepted AArch64, i386, BPF and unspecified triples
and checks that they retain their original asm calls without descriptor calls.

`registerIntrinsic(Intrinsic::ID, register)` binds LLVM read/write-register
intrinsics to MC encodings using the whole 64-bit GPR ABI. The module walk
checks the read's result type or the write's value type through LLVM objects;
other integer widths remain unbound with `register_width_requires_binding`.
A match without a reviewed recipe stays unready; in particular, RSP reads/writes still require
a stack ownership and continuation proof.

`bindIntrinsic(CallBase)` connects RDTSC, RDTSCP, RDSEED64, PAUSE, CLFLUSH, CLFLUSHOPT
and CLWB to these same
MC-derived recipes. P's ordinary `p-x86-lower` invokes it on x86-64 source
modules; `p-x86-inventory` uses the same binding for its per-site ready record.
The matching image supplies `P_X86_KOP_RDTSC_BTF_ID`,
`P_X86_KOP_RDTSCP_BTF_ID` and `P_X86_KOP_COMPILER_BARRIER_BTF_ID`. An absent
ID leaves the original intrinsic in place. RDTSCP's `{i64, i32}` result is
rebuilt from the native timestamp and a checked four-byte AUX slot; PAUSE
uses the existing compiler-barrier descriptor's hint variant. RDSEED64 uses
`P_X86_KOP_RDSEED64_BTF_ID`: its `{i64, i32}` result combines the native value
and a checked one-byte success slot, zero-extended to the source flag type.
Both slots are initialized before the call. The existing L1 descriptor
retains the RDSEED CPU feature requirement. RDSEED16/32 still need their own
per-opcode recipes. Cache bindings
use `P_X86_KOP_{CLFLUSH,CLFLUSHOPT,CLWB}_BTF_ID` and pass the source's
address-space-zero pointer unchanged to the checked byte-pointer ABI. The
stock verifier checks that memory argument; an integer-derived pointer
remains scalar and is rejected. CPU feature requirements remain in the L1
descriptor. Other intrinsic
ABIs retain their unresolved requirements. No source-text classifier or new
descriptor data is involved.

The compiled-intrinsic regression runs with:

```sh
sh archive/experiments/p-planner/kop-opcodes/run-intrinsic-kvm.sh \
  results/intrinsic-kvm MATCHING_BZIMAGE PATH_TO_P_PLUGIN
```

This test obtains IDs from the matching image's BTF through libbpf's C API,
compiles actual x86 intrinsic calls, invokes P and `llc`, and loads the
resulting object normally. It checks the stock verifier, generated native
bytes in the JIT, preserved data, timestamp ordering, AUX, RDSEED success
flags, CR0/2/3/4 reads and a scalar-address INVLPG on four guest
CPUs, plus a balanced PUSHF64/POP64r RFLAGS read and rejection of a cache
call with a scalar address. The RFLAGS result must retain architectural
reserved bit 1; the fixture makes no assumption about the interrupt flag.
Both the RDSEED intrinsic and assembly value/carry form execute through the
same recipe, with separate reported success counts. Native byte
matches consume the longest complete recipe, so CLFLUSHOPT's CLFLUSH suffix
and the CR3 read inside the reload recipe are not counted twice. The fixture
also performs an adjacent current-CR3 read/write and checks the observed CR3
afterward. It neither
rewrites the ELF nor substitutes hand-built BPF for the compiled fixture.
Four CPUID queries (leaf/subleaf 0/0, 1/0, 7/0 and 7/1) compare all four
output words with native CPUID on each guest CPU.

The pass also walks its input module and emits `intrinsic-opcodes.tsv` for
actual x86 and register-intrinsic call sites. `intrinsicAssembly` uses LLVM
intrinsic IDs for 34 system instructions (TSC, cache hints, random, xstate,
PKRU and monitor/wait); MC supplies their opcode and encoding. Existing
descriptor matches retain their recipe ID. RSP metadata is read through LLVM
metadata objects. Unknown intrinsics/registers and non-x86 modules remain
visible without a bound encoding. Every row is `not_lowered`: this data does
not establish source ABI binding, a feature guard, or stack/xstate authority.
The input module is unchanged. Pass the matching kernel IR instead of
`/dev/null` in the example above to obtain its actual call-site inventory.

Outputs replace the C-data generation from the three deleted Python tools:

| Output | Data |
|---|---|
| `koperation_opcode.generated.h`, `opcode-manifest.tsv` | 20 system/hint recipes, proof kinds, native ABI, feature guards and source requirements |
| `koperation_atomic{32,64}.generated.h`, `koperation_bit64.generated.h` | Existing atomic and bit-operation native sequences |
| `koperation_{xadd64,compiler_barrier,tzcnt64,load32,current_task,cmp_mask}.generated.h` | Existing scalar and current-task data |
| `pointer_tag.generated.h`, `pointer-tag-manifest.json` | Separate typed pointer/scalar flags, masks 1/3/7 and four vanilla proof instructions |
| `candidate-opcodes.tsv` (optional) | Bound MC identities and source readiness report |
| `intrinsic-opcodes.tsv` | Actual module call sites, MC encoding, descriptor identity and remaining source requirement |
| `btf-bindings.tsv` | 19 typed opcode descriptors and the pointer/tag descriptor, their MC encodings, proof services and ABIs for image-ID discovery |
| `core-btf-bindings.tsv` | The nine required baseline descriptor names used by matching-image discovery |

Existing semantic digests and descriptor layouts are retained for L1 ABI
compatibility. KOperation expansion, stock verification and native JIT
emission remain in the kernel. The deleted Python source classifier is not
restored: source selection belongs to the C++ instruction lifter. Python
test entry points invoke this pass and inspect its reports.

The eleven C headers match the pinned data exactly except for the generated-by
comment. Four-vCPU pointer/tag execution from this output and the metric are
recorded in [the batch status](../../../archive/experiments/p-planner/kop-pointer-tags/STATUS.md).

The whole-kernel harness snapshots `koperation_data.h` alongside
`x86_ir_pass.cpp` and `asm_lifter.h` from the requested compiler revision.
When reusing a build directory for a revision before this header existed, it
removes the newer header. This keeps isolated census builds usable without
reading C++ dependencies from the changing shared checkout.

The balanced PUSHF64/POP64r source binder also consumes `bindMCInstruction`
through the live parser observer. The first instruction's encoding selects
the PUSHF64 recipe; the existing second-instruction, output-register and
stack-balance checks establish its source contract. No register normalization
is needed for PUSHF64. Standalone pushes, POPF64 restores, 16-bit pushes,
wrong pop destinations and extra instructions remain unbound. The catalog's
standalone `modeled_stack_push` requirement remains visible.

The RDSEED64 assembly binder uses the same live `bindMCInstruction` API.
It requires the nullary `{i8 carry, i64 value}` source ABI, carry-flag output,
one register output and one instruction. Its constraint-bound RAX encoding
selects the shared RDSEED64 recipe. Narrow operands/results, RDRAND, wrong
flag outputs or destination registers, unexpected inputs and extra
instructions remain unbound. The initialized byte output slot, aggregate
reconstruction and existing L1 RDSEED feature guard are unchanged.

The adjacent CR3 reload binder uses the shared register-ABI helper on its
write instruction. Only the validated scratch source register is normalized
to RAX in an MCInst copy; the encoded control-register destination selects
RELOAD_CR3. The source contract still requires an immediately preceding CR3
read whose value has no other use. A scalar-selected page table, CR4 write,
wrong scratch source, shared read or extra instruction cannot bind this
recipe. The binder no longer uses a `cr3` assembly-text prefilter.

The CPUID source binder validates a side-effecting call with two `i32`
inputs, four `i32` outputs constrained to AX/BX/CX/DX, and input ties to
outputs 0 and 2. Its live observer binds the single operand-free MCInst
through `bindMCInstruction`; the `0fa2` encoding selects CPUID. With the
matching image's `P_X86_KOP_CPUID_BTF_ID`, lowering passes the unchanged
leaf/subleaf plus an initialized eight-byte output slot to the reviewed
`u64(u32,u32,u64*)` recipe. It rebuilds EAX/EBX from the return value and
ECX/EDX from the slot. Inventory uses the same source binder. Missing IDs,
wrong input ties/register outputs/widths and extra instructions stay unbound.
The existing vanilla BPF proof checks the typed output memory and calls the
registered CPUID simulation service; descriptor data and L1 are unchanged.

The timestamp assembly binder also selects its recipe through the live MC
observer. A nullary, side-effecting RDTSC call has two AX/DX register outputs;
RDTSCP has AX/DX/CX outputs, or AX/DX plus an explicit ECX clobber. All result
elements must be uniformly `i32` or `i64`. Lowering splits the recipe's
timestamp into two 32-bit words and zero-extends each for a 64-bit source
result; RDTSCP uses the initialized four-byte AUX slot. Inventory uses the
same binding. Fences, padding, alternative sections, missing ECX contracts,
wrong registers and other widths remain unbound by this binder. Section
selection and per-instruction fence composition belong to their respective
passes. The image-ID discovery script now exports RDTSC and RDTSCP after
checking descriptor/service prototypes through libbpf's C API. Its output
can be supplied as `--kop-ids`; frozen ID tables remain frozen inputs.

For a built-in snapshot with this header, `whole_kernel/run.py` now runs
`p-x86-koperation-data,verify` on the input module automatically, placing the
headers and manifests under the run's `koperation-data/`. Historical snapshots
before the C++ pass and explicit `--p-plugin` overrides skip that invocation;
the latter provide a lowering interface only. The driver no longer retrieves
or executes the deleted Python classifier. This changes data production and
reports, not source selection or verifier admission.

`global_preflight.py` compares saved inventory and lowering tables only. It
reads family names from the strict table and can join an existing
`candidates.tsv` using `--recorded-koperations`; its `form_id` values refer to
that table's IDs. Missing semantic/status metadata is reported as
`not_recorded`. The reporter never restores or runs a source classifier from
git history. Empty asm is skipped consistently with preflight.

`experiments/m2-busybox-set/frontier.py` likewise reads `--strict-table`
without extending it or inferring rules from assembly text. Optional
`--recorded-koperations` supplies saved metadata; `--ready-record` consumes
the C++ inventory's exact per-site readiness rows. A repeated unbound site
still blocks its function even when another occurrence of that form is ready.
This report emits diagnostics only. BusyBox execution uses the
[unified real-entry pipeline](../../../runtime/UNIFIED.md), which snapshots
the C++ lifter and emits KOperation data itself. The old M2 census launcher
and historical Python-driver adapters are retired; completed census results
remain historical comparisons.

The indirect frozen-pipeline adapter also launches the C++ data pass when its
snapshot contains `koperation_data.h`. Its compiler-driver handoff uses named
arguments for current and historical signatures. A historical `classify`
reporting callback copies metadata from the frozen machine table or optional
`--recorded-koperations`; missing or ambiguous metadata is `not_recorded`.
It creates no compiler rule and never loads the removed classifier. Source
selection and the frozen preflight exclusions remain the C++ pipeline's
existing inputs, so this adapter repair does not establish a fresh admission
or composed-execution result.

`koperation_frontier.py` inventories provider IR with the C++ pass and joins
exact form keys against its saved `--baseline` table. Optional
`--recorded-koperations` supplies saved operation metadata using that table's
form IDs. Unmatched forms and missing metadata are `not_recorded`; the
reporter infers no semantic family or lowering rule from assembly/intrinsic
text. Its `frontier-forms.tsv` and `classes.tsv` are diagnostics only. It no
longer imports the deleted generator or emits `merged-asm-table.tsv`, and
removes that legacy table when reusing its report directory. Source selection
and all KOperation data emission remain in C++.

Image-ID discovery consumes the C++ catalog's `btf-bindings.tsv`:

```sh
python3 tools/compiler.py plan koperation-image-ids MATCHING_BZIMAGE \
  PATH_TO_DATA/btf-bindings.tsv > results/koperation-ids.tsv
```

Without the optional manifest argument, the script builds the small C++
`koperation_bindings.cpp` bootstrap entry, which calls the same MC-backed
emitter before a plugin exists. The nine required core descriptor names also
come from its `core-btf-bindings.tsv`; the shell script contains no descriptor
name list. A supplied older optional manifest without that companion file
uses the current C++ bootstrap's core list while retaining the supplied
optional manifest. Required-symbol lookup behavior is unchanged. Optional
opcode names and ABIs come from `btf-bindings.tsv`.
PAUSE uses that baseline's compiler-barrier hint variant. IRQ rows name the
stock save/restore simulation services; their source scope/token requirements
remain mandatory. A libbpf C reader matches the catalog's scalar/pointer
parameter widths, return type and arity against the actual descriptor and
service BTF. Missing or incompatible pairs are omitted. Legacy ABI command
aliases remain supported. This discovers callable IDs; it does not establish
source ownership, opcode readiness or a feature guard.

The pointer/tag row names `ptr_tag_parts` and its exact
`void*(void*,u64,u64*)` descriptor ABI. Its `encoding_hex` field lists the
three MC-encoded scalar AND variants, separated by commas, for mask payloads
1/3/7. It expands directly to vanilla BPF proof instructions and has no
simulation kfunc; `service` is `-` for this case. The discovery script still
checks the descriptor's actual BTF ABI. The C reader distinguishes a void
pointer from integer/typed pointers, including typedefs and qualified void.
An image lacking the descriptor omits the optional ID. Frozen ID tables
remain authoritative inputs and are not expanded implicitly.

The compiled fixture uses this manifest and discovery script directly,
replacing its duplicated descriptor list. The normal driver can now validate
supplied CPUID and cache IDs against the matching image. Frozen ID tables
are still inputs and must be regenerated explicitly to enable newly
discovered optional operations. The C++ pass continues to emit the same
eleven runtime headers; the binding manifest changes compiler metadata only.

The BusyBox `rerun.py` launcher uses
`whole_kernel.run.prepare_koperation_inputs` to invoke the pinned C++ data
pass, discover matching-image IDs from its manifest, then run the C++
inventory with those IDs. `--p-table` supplies the recorded table to both
the reporter and compiler. The reporter consumes `whole-ready.tsv`; it emits
no compiler rules. This path no longer recovers a deleted Python generator
from git or uses the reporter's removed generator options.

A supplied `--kop-ids` table replaces inherited descriptor IDs: IDs absent
from the table are disabled before inventory and lowering. Otherwise an
environment variable left from a development image could enable an opcode
whose descriptor is absent from the selected image. Without a supplied
table, the driver's explicit environment-based binding interface is retained.

Unified builds with `lowering.lifter` also invoke the C++ data pass once,
before entry ABI preparation or per-function codegen. The headers and
manifests live in the run's `koperation-data/`; `compiler-config.json` records
that directory. A failed data pass stops preparation with its raw diagnostic.
The frozen `kop_ids` table remains an input: it disables descriptor IDs
inherited from the process or configuration environment when absent from
that table. Builds without a supplied table retain explicit environment
bindings. This step does not infer image IDs or expand a frozen table.

The host integration regression runs after building the ordinary lowering
and entry plugins:

```sh
UNIFIED_KOP_PLUGIN=PATH_TO_LIFTER \
UNIFIED_KOP_LOWERING=PATH_TO_SECTIONS_AND_MACHINE_PLUGINS \
  python3 runtime/test_unified_koperations.py
```

It runs the real C++ data and lowering passes, emits one ordinary BPF object,
checks all eleven headers against the pinned C data, and keeps admission and
execution unmeasured in its host summary.

## Port handoff (2026-10-05)

The data-production port of `opcode_koperation.py`, `koperation_generate.py`
and `pointer_tag_koperation.py` is complete: the lifter emits all eleven L1
headers, opcode/intrinsic reports, pointer/tag recipes and both image-binding
manifests. The source/binding APIs above are the P/Q interface. No caller of
those deleted tools remains in the audited C++, Python or shell paths under
`tools/`, `runtime/` and `experiments/`.

The saved `20261005-de109b8a1` input manifest has 598 intrinsic sites directly
in 159 of its 1,015 executed roots: 305 reads and 293 writes of RSP. These
need stack ownership and continuation semantics; emitting their MOV encoding
does not provide that proof. These are input-site counts, not terminal
failures or predicted admissions: later source lifting may consume a site.
CR3/CR4 writes, IRQ transitions and tagged words loaded from memory likewise
retain the authority and representation requirements described above.

The audit and input-site join are in `results/q-kop-port-audit-20261005/`.
It uses recorded results and adds no compiler rule or descriptor. The last
execution evidence remains the 384 four-vCPU pointer/tag executions recorded
in `results/q-kop-core-catalog-20261005/`; this audit ran no new KVM batch or
full census. Measured movement for this handoff: **roots unblocked +0; no
additional admission or composed-function gain established**.

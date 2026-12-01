# Opcode KOperation interface for workstream P

Workstream P passes the bound LLVM `MCInst` opcode name, concrete operand encoding,
LLVM IR call signature, and register/operand bindings after section conventions
are resolved. The KOperation generator accepts one opcode recipe only when it
has a verifier-visible eBPF proof, a native ABI, and matching semantics. It
uses LLVM MC to derive native instruction bytes from that ABI. The manifest
key is the recipe ID plus the MC opcode name and concrete instruction encoding,
not the source assembly string; spelling variants with the same bytes share a
recipe. Different control-register numbers share LLVM's `MOV64rc` opcode class
but require separate recipe IDs and typed effects. The generated header carries proof
instructions, native bytes, and a semantic digest for an L1 descriptor.

The whole-kernel preflight requests `P_X86_READY_RECORD` alongside
`P_X86_RECORD` and passes the image's KOperation BTF IDs to the same inventory
plugin used for lowering. A ready sidecar row is the zero-based inventory row
index followed by its seven unchanged inventory fields. P writes it only when
the source call matches the same MC opcode and operand predicate as lowering
and the matching image supplies that descriptor ID. Preflight skips only that
indexed row; duplicate asm forms at other callsites remain blocked. This
currently covers balanced `PUSHF64`/`POP64r` and scalar-address `INVLPG`.
Each recipe also pins the concrete MC encoding used by its native ABI; a
different register or control-register number must receive a separate review
even when LLVM reports the same opcode class.
It also emits a descriptor row for each reviewed typed opcode. L1 expands each
row into one KOperation using the recipe's proof, native bytes, semantic digest,
and a host feature guard. The typed service and CPU guard still receive
explicit review.
The manifest also records the exact BTF function name and call ABI to use for
lowering each ready opcode, its source-side proof requirement, and the reviewed
host feature guard. Workstream P resolves that function's ID from the target image,
checks the source requirement before lowering, and preserves the operand
bindings described below. The manifest's concrete encoding is the descriptor
ABI exemplar; a source instruction with different register allocation must
be normalized through its MC operands to that ABI, never matched by text.

When U selects a CPU alternative, P's inventory now records the
`u.original.asm` lookup key that P's lowering pass already uses. A preflight
over feature-selected IR must run CFG cleanup before inventory and use the
same machine lowering table as compilation. The current standard driver
still inventories the original whole IR, so its first-reason hub counts can
include instructions on unreachable guest-feature branches. This metadata
alignment is not a KOperation recipe or an admission result.

Machine-import lowering can replace an alternative's feature branch with
`bpf_ebpfos_effect_cpu_feature(constant_bit)` before section selection.
The section pass now specializes that declared boot-feature service with
the same target feature vector. Unknown and dynamic queries remain calls.
P must inventory the resulting live CFG: the observed unfurled OSPKE query
kept WRPKRU in `arch_set_user_pkey_access` even on an OSPKE=0 image.

`llvm.read_register.i64` and `llvm.write_register.i64` in the measured IR use
metadata `rsp`. Map them to register-read and register-write machine operations
with the bound `RSP` operand. They need a stack ownership and continuation
proof before a KOperation can be admitted; treating them as ordinary `MOV64rr`
or dropping them changes the kernel stack. The pass should report them as
unmapped opcode semantics until that proof exists.
The canonical lowering table already maps the recognized paired preservation
forms to U's `u_preempt_rsp_context` rule. That rule proves a specific use
chain; it is not a generic `RSP` read or write KOperation. The generator's
two `MOV64rr` candidate rows retain the encoded register binding so P can
distinguish any remaining intrinsic sites from ordinary moves.

For typed-effect recipes the generated spec contains an ordinary eBPF
kfunc-call proof instruction with an empty ID slot. L1 binds only the
descriptor's registered service BTF ID into that slot before the stock
verifier checks the call. The same spec supplies the native bytes and semantic
digest, so each opcode's proof and emission come from one reviewed recipe.

The first recipe is `PAUSE`, which has no architectural state change. Its proof
sets the unused return register to zero; the bound native emission is LLVM
MC's `pause` encoding followed by LLVM MC's `xor %eax,%eax`. The existing
`bpf_ebpfos_kop_compiler_barrier` descriptor already executes that semantic
operation. This generator's output is a new declarative interface, not a
second live descriptor.

`RDTSC` now has a bound typed L1 effect service. The generated proof calls
`bpf_ebpfos_x86_rdtsc` using its exact BTF ID. L1 permits only the descriptor's
declared proof call, registers it in the ordinary verifier's kfunc table, and
then restores the native opcode sequence after verifier acceptance. The
generated native sequence is `rdtsc; shlq $32,%rdx; orq %rdx,%rax`; it returns
the same raw 64-bit TSC value as the typed service. The normal verifier checks
the proof call's BTF prototype and program type. Workstream P can read the KOperation
BTF ID from the target image and lower the opcode to a no-argument `u64` call;
split the result into EAX and EDX for the original asm output constraints.
`RDTSCP` uses the same typed-effect interface with one verifier checked `u32 *`
output for TSC_AUX; workstream P binds that pointer, splits the returned counter into
EAX and EDX, and binds TSC_AUX to ECX. Both opcodes use one descriptor each.

`RDSEED64r` has a separate `u64(u8 *success)` typed effect. The bound MC
instruction writes RAX and CF; the generated `SETCCm` suffix stores CF into a
verifier checked byte. P matches the decoded `RDSEED64r` with its destination
bound to RAX, then reconstructs the source `{ i8, i64 }` output from the byte
and return value. A source form containing another instruction stays unmapped.
The descriptor is available only when `X86_FEATURE_RDSEED` is present.

`CPUID` has one descriptor with a typed `(u32 leaf, u32 subleaf, u64 *out)`
contract. The return packs `EBX:EAX`; the checked eight-byte output packs
`EDX:ECX`. Workstream P splits those words into the four original register outputs.
The generated native sequence saves and restores RBX and emits the exact MC
`CPUID` bytes between the argument and result moves.

`CLFLUSH`, `CLFLUSHOPT`, and `CLWB` each have a typed `(u8 *ptr)` contract, so
the stock verifier checks an addressable byte at the line address. Each
generated native sequence emits its bound instruction bytes and returns zero.
L1 checks the relevant CPU feature before emitting it. Workstream P can bind a
memory operand to this pointer when the original instruction addresses
verifier visible memory.

`PREFETCHT0` uses the same checked `u8 *` address ABI and emits its exact
cache-hint opcode followed by a zero return. The source form occurs inside an
alternative-instruction section, so workstream P must first select the active
variant and then bind its memory operand. The hint has no functional program
effect, as described by Intel's Software Developer's Manual, Volume 1,
section 10.4.6.3.

`PREFETCHW` is the other variant of that measured alternative. It has its own
encoding (`0f0d0f`), `u8 *` checked address ABI, and CPU guard matching the
kernel's `X86_FEATURE_3DNOWPREFETCH` selection. Workstream P must use the selected
alternative's opcode and preserve its memory operand; it cannot replace an
unselected `PREFETCHW` on a CPU without the feature. The generated JIT sequence
emits `prefetchw (%rdi)` followed by zero return. The operation is a cache hint
without functional program effect ([Intel SDM Volume 2B, PREFETCHW](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf)).

`INVLPG` takes a `u64` linear address and emits the bound TLB invalidation
followed by zero return. The instruction does not load the addressed byte;
the stock verifier checks the scalar argument and the KOperation's native
encoding. Workstream P can pass the source asm's `i64` address without inventing
pointer provenance. A noncanonical address is a no-op under the x86 INVLPG
contract ([Intel SDM Volume 2](https://cdrdv2-public.intel.com/774492/325383-sdm-vol-2abcd.pdf));
the four-vCPU probe includes one such address. `INVLPGB` and `INVPCID` have
different opcode identities and remain unready.
The current compiler binds a single MC `INVLPG` with base-register-only
addressing to this descriptor. Its image-ID discovery advertises the opcode
only when both the KOperation and its verifier proof service have the
`u64(u64)` BTF signature. The pinned canonical image has an older pointer
proof ABI and therefore keeps this source opcode unmapped; the newer
four-vCPU image has the scalar ABI and admits the binding. P can move this
MC predicate into the shared instruction lifter without changing the recipe
or accepting the old pointer ABI.

`PUSHF64` has one typed `u64()` KOperation. Its generated native sequence is
the MC `pushfq` byte followed by `popq %rax`, matching the kernel's
`native_save_fl()` operation and leaving the physical JIT stack balanced.
The proof calls a typed RFLAGS read service. Workstream P must write the returned
value to its modeled stack at the original `pushf` position; a standalone
`pushf` stack effect is not covered by the KOperation alone.
The compiler can directly bind a source sequence of exactly MC `PUSHF64`
followed by `POP64r` into its bound output register: that balanced pair has
no surviving source stack effect. The nullary descriptor and proof service
must both have `u64()` BTF signatures in the boot image. An extra opcode,
different pop target, or missing image ID leaves the source operation visible
as unmapped.

`CLI` and `POPF64` now have a paired IRQ-state contract. The `CLI` KOperation
receives a fresh, uninitialized eight-byte BPF stack slot, saves RFLAGS into
it, and executes the bound `cli` instruction. Its proof calls the stock
`bpf_local_irq_save` kfunc. `POPF64` receives the same slot and emits the
bound `popfq` instruction after loading the saved flags. Its proof calls the
stock `bpf_local_irq_restore` kfunc. The stock verifier tracks the slot,
requires LIFO restoration, and rejects program exit with a live IRQ token.
The descriptors are registered for TC and sleepable syscall programs; both
program types passed the four-vCPU oracle. A syscall program must request
`BPF_F_SLEEPABLE` and cannot call a sleeping operation inside the saved
IRQ region.
Workstream P may lower only a source save/disable and matching restore region whose
data flow gives it that same stack token. The existing standalone `PUSHF64`
read does not create the token. A bare `cli`, `popf` with arbitrary flags, or
`sti` is not covered by this pair.
The image-ID table advertises `cli_save`, `popf64_restore`, and `sti_restore`
individually only when the descriptor and both stock IRQ token kfuncs have
the exact `void(unsigned long *)` BTF ABI. A listed ID is availability, not a
source-region proof. The pinned canonical image lists the first two but has
no STI descriptor; the 16 next-CLI roots in the focused cut have no same-body
POPF, so those IDs cannot currently clear their stop.

`STI` is a second restore recipe for a matched `CLI`/`STI` region when source
control flow establishes IF was enabled on entry (as in the local IRQ
disable/enable path of `flush_tlb_mm_range`). It consumes the same stock
verifier IRQ token and emits MC `sti` followed by a flag-preserving zero
return. Its source requirement is
`same_verified_irq_token_and_initial_IF_enabled`. P must keep a bare `sti`
or a region with unknown initial IF as a stop.
The stock verifier does not permit a proof to force IF=1 by editing the
saved flags slot: an ordinary BPF store removes its special IRQ-token state,
and the following restore is rejected as `expected an initialized irq flag`.
The four-vCPU negative probe and unchanged positive paired probes are in
`results/p-kop-opcodes/guarded-irq-kvm-20261004/guest.log`.
The pinned IR's next-CLI frontier includes 14 functions with a saved-RFLAGS
bit-9 mask before a later STI. A matching pass must prove the actual SSA/CFG
guard for each STI and consume the verifier's IRQ-save token on *both* branch
outcomes; merely replacing the guarded STI leaves the IF-clear path with a
live token and fails stock verification. The two remaining next-CLI functions
have no same-body STI. `flush_tlb_mm_range` has no saved-IF guard, so this
conditional pattern does not authorize its unconditional STI. The syntactic
IR inventory and extracted functions are under
`results/q-pushf-pinned-cut-20261004/`.
The two-branch opcode probe confirms that the stock verifier accepts a
saved-IF branch only when both outcomes restore its IRQ token. Generated
CLI, STI, and POPF64 sequences appear once each in each JIT. One program
branches on saved pre-CLI flags and executes STI; another rereads flags
after CLI and executes POPF64. Both ran on four vCPUs, and omitting the
IF-clear restore is rejected at program exit. This is a verifier/encoding
fixture, not authorization to insert POPF64 into a Linux source path: that
transformation still needs an equivalence proof for all observable flags.
The POPF64 probe began with IF enabled, so it does not test IF-clear entry.

The `MOV64rc` CR3 recipe and `READ_CR0`, `READ_CR2`, `READ_CR4` recipes bind
`mov %crN,%rax` to the respective `0f20c0`, `0f20d0`, `0f20d8`, and `0f20e0`
encodings. Each has a separate typed `u64()` read service and its MC instruction
as the entire native sequence. Workstream P must match both the MC opcode and concrete
encoding, bind the destination RAX result to the original output operand, and
retain any source form's control-register binding. No generic `MOV64rc` rule
may treat another control-register number as CR3. CR writes remain unready.
Each service and native sequence is compared inside one loaded BPF program in
the four-vCPU oracle.
The source binder now accepts one MC `MOV64rc` with a bound `R10` output and
source `CR0`, `CR2`, `CR3`, or `CR4`, plus one scalar output and no inputs.
The descriptor returns the value through its native `RAX` ABI; the IR binder
replaces the original SSA output with that value.
It selects the matching descriptor ID only when the image exposes both the
nullary KOperation and typed proof service. Extra MC instructions, other
control registers, and images without the matching ID remain unmapped.

For the closure hubs, P's `mov $0,%cr3` is `MOV64cr` with concrete CR3 bytes
`0f22d8`; CR4 is `0f22e0`. The source `.byte 0x0f,0x01,0xfe` and
`.byte 0x0f,0x01,0xff` forms are `INVLPGB64` and `TLBSYNC`, distinct from
the ready `INVLPG` descriptor. The candidate manifest also binds
`INVPCID64`, `RDPKRUr`, and `WRPKRUr`. All remain
`semantic_proof_needed`; P should retain them as explicit stops. A CR write
recipe needs verifier-visible validity and authority for the new page table,
not only a scalar argument. Hardware feature alternatives must be selected
before P asks for a KOperation.

The `RELOAD_CR3` recipe covers only a narrower `MOV64cr`: its sole operand
must be the result of an adjacent same-block MC `MOV64rc` from CR3, with no
other non-debug use. The compiler consumes that pair and emits one nullary
KOperation. Its generated native sequence reads the running CPU's CR3 into
RAX immediately before the bound `MOV64cr`, then returns zero. The stock
verifier checks the nullary typed effect service. The candidate table marks
an isolated `mov %rax,%cr3` as `source_proof_required`; it is not ready merely
because the encoding matches. P may share the MC predicate, but must retain
the SSA and adjacency proof. This does not authorize either CR3 write in
`switch_mm_irqs_off`, whose operands are built from `mm->pgd`.

On the pinned four-vCPU guest feature vector, section selection and CFG
cleanup remove the `INVLPGB64`/`TLBSYNC` sites from both TLB flush hubs and
the PKRU sites from `handle_mm_fault` and `arch_set_user_pkey_access`.
`switch_mm_irqs_off` still has two CR3 writes, and `handle_mm_fault` still
has two `STAC` and two `CLAC` sites. The selected
`flush_tlb_mm_range` body also has one `CLI` and one `STI` around a call to
`flush_tlb_func`; `switch_mm_irqs_off` has one balanced `PUSHF64`/`POP64r`
flags read. These three sites were omitted from the initial selected-opcode
census and are included in `selected-opcodes-expanded.tsv`. The `CLI`/`STI`
region cannot bind the current paired recipes without a proof that IF is set
on entry: their stock-verifier IRQ token restores the old IF value, whereas
the source `STI` enables it unconditionally. The pinned 1,031-function image
has the `u64()` PUSHF descriptor and proof service; its original static ID
file omitted them, while the Q image-derived ID table includes both. The
source PUSHF/POP pair in `switch_mm_irqs_off` is already marked ready, and
the function stops on other forms. The TLB opcode candidates remain unready
for other CPU feature vectors; a selected-away site needs no opcode binding.
The source also has `lockdep_assert_irqs_enabled()` before this CLI/STI
region, but the pinned image disables `CONFIG_DEBUG_LOCK_ALLOC` and its
extracted IR has no check. Treating that source assertion as a verifier
proof would silently change behavior for an IF-clear entry. The 18
BusyBox-executed first-reason roots through this hub therefore remain an
upper bound until a genuine checked entry condition exists.

For those two raw-byte TLB forms, the generator now decodes the **source
bytes** through LLVM MC, checks that they form exactly one instruction, and
requires the decoded identity and bytes to match the bound ABI assembly.
It also parses each literal `.byte` directive and requires it to match the
declared source encoding, so an inventory label cannot silently bind the
wrong opcode.
`source_name` in `candidate-opcodes.tsv` records the observed `.byte` spelling
for inventory; P should bind the MC opcode and encoding after feature
selection. This identifies the instruction but does not make it ready.

Standalone `cli`, `sti`, arbitrary `popf`, MSR, CR writes, remaining TLB operations,
XSAVE/XRSTOR, HLT/MWAIT, port I/O, and STAC/CLAC still need an eBPF proof model
or typed L1 effect service. A `return_zero` proof for any of these would be
false. Keep their opcodes visible as stops until a semantic proof and bound
native path both pass the verifier and execute in four-vCPU KVM.

The existing stock `bpf_preempt_disable` / `bpf_preempt_enable` verifier state
cannot, by itself, serve as the `STAC` / `CLAC` proof. If `STAC` simulated a
disable, an ordinary `bpf_preempt_enable` call could clear that state before
`CLAC`; the verifier would then permit sleep or exit with AC still set. An
opaque `KF_ACQUIRE` reference independently forces a release, but it does
not tie that release to the preemption state or forbid sleep while AC is set.
The earlier four-vCPU probe in `results/p-kop-opcodes/ac-scope-kvm-20261004/`
used a non-sleepable syscall program, which the stock verifier rejects before
checking the pair. A future recipe must make the AC lifetime itself visible
to the stock verifier and ensure its native emission has the same lifetime.
P should continue reporting these opcodes as unmapped in sleepable syscall
components.

Generate the header and manifest with the C++ lifter's data pass:

```sh
P_X86_KOP_DATA_OUT=results/p-kop-opcodes/host \
P_X86_KOP_CANDIDATES=archive/experiments/p-planner/kop-opcodes/candidates.json \
  opt -load-pass-plugin=PATH_TO_P_PLUGIN -passes=p-x86-koperation-data \
  -disable-output /dev/null
```

`candidate-opcodes.tsv` contains MC identities and exemplar encodings for the
requested instruction families. Those encodings are observations for bound
operands, not general native emitters. A `semantic_proof_needed` row cannot be
lowered or loaded as a KOperation. A `source_proof_required` row has a live
descriptor but remains unready until P establishes its listed source contract.
This includes CLI/STI, POPF64, standalone PUSHF64, scalar-address INVLPG, and
the adjacent CR3 reload pair. A `ready` descriptor row requires only the
bound opcode and ABI before P may lower the source operation:
`CLI` needs a matched IRQ region, `POPF64` needs its verifier-tracked token,
and standalone `PUSHF64` needs a modeled stack push. The `source_kind`, `source_name`,
and `bound_register` columns keep the two `rsp` intrinsics distinct from
ordinary `MOV64rr` instructions and from each other. The intrinsics remain
unready without a stack ownership and continuation proof.

Execution evidence and the ranked BusyBox residue are in `STATUS.md`.

CPUID now binds directly in P through the live MC observer and shared
`bindMCInstruction` API. Its source ABI is two `i32` inputs tied to EAX/ECX
and a four-`i32` EAX/EBX/ECX/EDX result. `P_X86_KOP_CPUID_BTF_ID` selects
the matching image's reviewed descriptor; absent IDs retain the original
call. The C++ lifter reconstructs the four words from the descriptor's
packed return and initialized eight-byte output slot. Wrong register/tie
contracts, widths or additional instructions do not bind.

RDTSC/RDTSCP assembly calls now use the same live MC binding API as their
LLVM intrinsics. RDTSC returns AX/DX words; RDTSCP additionally returns CX,
or requires an explicit ECX clobber when AUX is discarded. Source outputs
are uniformly i32 or i64; each i64 register result is zero-extended from its
32-bit architectural word. IDs are `P_X86_KOP_RDTSC_BTF_ID` and
`P_X86_KOP_RDTSCP_BTF_ID`, now exported by `koperation_image_ids.sh` when the
matching image has the descriptor and simulation-service ABI. Alternative
sections and fenced multi-instruction sequences still require upstream
selection/composition; this binder accepts only the single decoded opcode.

The C++ data pass now emits `btf-bindings.tsv` from these same MC-encoded
recipes. `koperation_image_ids.sh IMAGE [BINDINGS_TSV]` reads descriptor and
simulation-service IDs through libbpf C and verifies their catalog ABI.
Without pass output it builds the shared C++ bootstrap emitter. CPUID,
cache and prefetch descriptors are now discovered alongside the existing
system descriptors. Discovery grants no source scope or pointer authority;
the listed source contracts and CPU feature requirements still apply.

The `flush_tlb_one_user` development-image trial exposes a pass-order
requirement for P's opcode inventory: classify the IR **after** section
conventions choose the guest CPU's active alternative. The raw source has an
INVPCID form, but the measured four-vCPU guest has feature bit 298 clear;
without source preflight, its selected body compiles and calls the scalar
INVLPG descriptor. Preflight on the unspecialized source reports a false
`unmapped_x86_operation` stop. The one-root stock-verifier admission and
the separate native-execution fixture are recorded in `STATUS.md`.

## Pointer/tag pair interface

The separate-pair `AND64ri8` generator is
the C++ lifter's [data pass](../../../../tools/componentizer/plan/koperation-data.md).
Its [contract](../kop-pointer-tags/interface.md)
requires an existing typed pointer and separate scalar flag half; it never
recovers pointer authority from a scalar word. P must establish the pair
representation before emitting it. The [rank and evidence](../kop-pointer-tags/STATUS.md)
keep candidate mask counts separate from newly accepted source functions.

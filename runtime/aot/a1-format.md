# A1 object interface

AOTJIT produces ELF64, little endian, `ET_REL`, `EM_X86_64`, using the image's
`arch/x86/net/bpf_jit_comp.c`. AOTLINK consumes these ordinary objects; it must
not copy bytes from a loaded JIT allocation or bind their guest addresses.

Each function has one executable, allocated `.text.<original-name>` section,
aligned to 16 bytes, and a global `STT_FUNC` symbol with its original name,
entry offset zero and complete size. AOTLINK retains the configured native
prefix padding before that symbol when replacing its body; that prefix is
not part of the exported function and is not executed at entry. Names come from the program's BTF
function record, rather than the shortened BPF program name. Ordinary ELF
local symbols distinguish private definitions when objects are combined.

External references use `SHT_RELA`, linked to `.symtab`, with explicit addends
and zero bytes at the relocation field. Direct calls use `R_X86_64_PLT32`
with addend -4; jumps to external thunks use `R_X86_64_PC32` with addend -4.
Full addresses use `R_X86_64_64`. Signed absolute displacements, including
`%gs:this_cpu_off`, use `R_X86_64_32S`. Unsigned IDs use `R_X86_64_32`.
An interior address uses the original symbol plus its byte offset. A callx
instruction remains indirect; any constant address used to form its target
uses the same ordinary symbol relocation as another function address.

Kernel patch records use the kernel layouts and section names:
`.altinstructions`, `.altinstr_replacement`, `__jump_table` and
`.static_call_sites`, with relocations relative to each record field as in
native assembly. Empty tables convey no sites. A producer must refuse an
unsupported site, never silently freeze its current boot-patched value.
Native source tables cannot be copied with their old instruction offsets:
the compiler/JIT must supply the new instruction locations.

BTF IDs which are materialized in machine instructions require a symbolic
ID reference. AOTLINK resolves those against the final BTF before final link;
a numeric ID from the build guest is not a final-image ID. Kfunc IDs used
only by the verifier become ordinary calls to their named kernel functions.

The build driver runs the kernel's objtool on every emitted object before
linking. Its normal stack, IBT and noinstr validation and ORC generation
apply. The object retains the configured entry ENDBR, native stack frame,
return thunk and indirect-call mitigation; it adds no call-path checks.
Objects and reports retain the verified/trusted tier separately. An object
is a build artifact, not evidence that the function executed or verified.

The guest uses `BPF_OBJ_GET_INFO_BY_FD` with `bpf_prog_info.aot_request`
pointing to `struct bpf_aot_request` from `include/uapi/linux/bpf_aot.h`.
`func_index` selects a rewritten subprogram. The first request returns
`aot_size`; a second supplies `aot_elf` and that capacity. Symbolic operands
can identify global/static storage, per-CPU objects and scalar BTF IDs by
rewritten BPF instruction index. Successful normal loads retain their verified
tier. This export does not load an unverified program or grant it a tier.

`.bpf.aot.offsets` is an array of little-endian u32 section offsets. Entry
zero is the end of the prologue; entry i is the end of BPF instruction i-1.
A 64-bit immediate occupies two BPF instructions; its second slot is not a
patch-site boundary. `tools.aot.jit` consumes this map with supplied compiler
patch-site descriptions, preserves original init/noinstr placement and
runs objtool. Native static calls retain `__SCT__`/`__SCK__` references so
objtool emits `.static_call_sites` using the kernel's own rules.

For the final kernel objtool pass, AOTLINK must regenerate objtool-owned
records for the combined image, including the retained native bodies. Remove
the per-object `.orc_unwind*`, `.static_call_sites`, `.return_sites`,
`.retpoline_sites`, `.call_sites` and `.ibt_endbr_seal` sections and their
relocations before that pass. Keep the actual alternatives, jump-label and
exception records. Otherwise objtool sees a partial pre-existing table and
skips generation for the rest of the image.

AOTLINK retains the configured native prefix padding and leaves call-depth
accounting to boot's `__call_sites` patching. It emits configured return and
indirect thunks for objtool/boot specialization. It does not freeze an ITS
allocation or a CPU-selected BMI2 instruction from the build guest.

Explicit operand descriptions must name the value seen by the verifier:
64-bit references are checked against the named kernel symbol plus addend.
Scalar IDs use `__ebpfos_btf_id_<kind>__<name>` (func, struct, union, var,
typedef or enum) and must match that vmlinux BTF ID in the build guest.
AOTLINK resolves that named kind against the final image BTF. Arbitrary
scalar substitution is refused. These are export/link checks only.

The current exporter refuses opaque KOperation encoders without relocation
contracts, instance-owned map/private-stack storage without a final symbol,
instruction-array indirect jumps, arenas, exception-boundary frames and
kCFI/FineIBT source entries whose native type preamble is not available.
These are whole-function native exceptions, never silently frozen objects.
Ordinary IBT, source ABI frames and probe-load exception records are supported.

A producer supplying jump-label sites requests
`BPF_AOT_F_PATCHABLE_JUMPS`. The shared JIT then retains five-byte
unconditional branch/NOP slots instead of shortening or removing them.
`AOTJIT_PATCHABLE_JUMPS=1` selects this mode in the guest export drivers.
The site descriptions still supply the kernel key, branch orientation and
BPF target index. This changes encoding width, with no inserted check.

The current x86 kernel's native `struct bug_entry` also contains a format
pointer displacement before the verbose file/line fields. With this image's
relative pointers and verbose BUG records it occupies 16 bytes, as specified
by `arch/x86/include/asm/bug.h` and `include/asm-generic/bug.h`. AOTLINK's native
record removal must use that layout. The first source-batch link refusal is
retained in `results/aot-a1/link.log` (`Incomplete native patch table:
__bug_table`); the emitted objects remain available for the repaired link.

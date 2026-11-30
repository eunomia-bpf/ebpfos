# A1 object interface

The JIT exporter produces ELF64, little endian, `ET_REL`, `EM_X86_64`, using the image's
`arch/x86/net/bpf_jit_comp.c`. The AOT linker consumes these ordinary objects; it must
not copy bytes from a loaded JIT allocation or bind their guest addresses.

Each function has one executable, allocated `.text.<original-name>` section,
aligned to 16 bytes, and a global `STT_FUNC` symbol with its original name,
entry offset zero and complete size. The AOT linker retains the configured native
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
ID reference. The AOT linker resolves those against the final BTF before final link;
a numeric ID from the build guest is not a final-image ID. Kfunc IDs used
only by the verifier become ordinary calls to their named kernel functions.

Build-time loading can use `BPF_BTF_SOURCE` for built-in native externs absent
from kernel BTF. This namespace takes its types from the program's source BTF
and is accepted only in the trusted tier. Normal verification also rejects
user BTF file descriptors as descriptions of native storage. Function calls
and function/data addresses still export as ordinary symbolic relocations;
module references retain the existing kernel/module BTF path and lifetime.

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

For the final kernel objtool pass, The AOT linker must regenerate objtool-owned
records for the combined image, including the retained native bodies. Remove
the per-object `.orc_unwind*`, `.static_call_sites`, `.return_sites`,
`.retpoline_sites`, `.call_sites` and `.ibt_endbr_seal` sections and their
relocations before that pass. Keep the actual alternatives, jump-label and
exception records. Otherwise objtool sees a partial pre-existing table and
skips generation for the rest of the image.

The AOT linker retains the configured native prefix padding and leaves call-depth
accounting to boot's `__call_sites` patching. It emits configured return and
indirect thunks for objtool/boot specialization. It does not freeze an ITS
allocation or a CPU-selected BMI2 instruction from the build guest.

Explicit operand descriptions must name the value seen by the verifier:
64-bit references are checked against the named kernel symbol plus addend.
Scalar IDs use `__ebpfos_btf_id_<kind>__<name>` (func, struct, union, var,
typedef or enum) and must match that vmlinux BTF ID in the build guest.
The AOT linker resolves that named kind against the final image BTF. Arbitrary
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

Native patch-table layouts come from the image's BTF, including its
configured `struct bug_entry`. The AOT linker now resolves those layouts and rebases
references into compacted native tables. The earlier layout refusals remain
in `results/aot-a1/link.log` and `link-2.log`; `link-3.log` records the repaired
host link.

The verifier retains a bitmap of resolved symbolic ldimm64 operands before
clearing their pseudo source tags. The AOT path uses that bitmap rather than
classifying an integer by its numeric address range. An untagged integer
whose bits happen to equal a kernel address stays an integer. Explicit
symbolic operand requests still undergo the value checks above.

The refreshed pilot input is
`/workspaces/aotjit-inputs/objects-symbolic/manifest.json`; every checked
object matches the earlier `/workspaces/aotjit-inputs/objects/` batch byte for
byte. Its producer uses `/workspaces/aotjit-inputs/source`, based on the
published f8028eed89ee kernel commit plus the symbolic-origin fix published
as kernel commit 01e888d2e074. The
matched image also includes the AOT linker's bee26eb6c2df init-section tool fix;
that changes modpost/objtool section handling and leaves the JIT unchanged.

The first boot of the AOT linker's defconfig pilot failed in task release:
`__put_task_struct_rcu_cb` in the W2 source input subtracts 0x7f0, while the
defconfig native body subtracts 0xb38. This is a real source-layout mismatch,
not a JIT relocation or frame failure. Raw output and both disassemblies are
in `results/aot-a1/linked-pilot-first/` and `task-release-{aot,native}.txt`.
The repair is to build the pilot from the source input's W2 configuration,
with the same current JIT source. The completed build is under
`/var/tmp/aot-a1/image`, with durable outputs under
`/workspaces/aotjit-inputs/image`. The guest export against that image
uses `/workspaces/aotjit-inputs/pilot-matched/files.json`, the original
focused batch plus `lcm` for the existing native direct-call probe, and writes
`/workspaces/aotjit-inputs/objects-matched/manifest.json` as the final input; keep the failed boot as evidence.
`tools.aot.export` now requires `--source-config` and rejects source/image
configuration differences before running a guest. Pahole's version number is
metadata and is excluded; its capability settings are compared normally.
This catches the configuration mismatch observed in that failed boot.

Build guest tools with `python3 -m tools.aot.build_export --kernel-source
KERNEL_SOURCE --output INPUTS`. This builds the producer kernel's libbpf and
uses its UAPI headers, including the mirrored AOT request header. Then run
`python3 -m tools.aot.export --help` for the focused export/objtool command.
The original prepared input plan, source configuration and real load tiers
remain inputs; the export driver does not attach or replace live functions.

Batch export accepts `--sites` with a JSON map from original function names
to the patch-site descriptions accepted by `tools.aot.jit`. Native
alternative/jump-label records and static-call trampoline references require
those new BPF instruction locations. A function without a complete mapping
stays native; its old patch sites are not silently dropped when its body
changes. These checks run while building the object, with no call-path code.

A matched-image relink initially kept the old identity output: changing
`AOTLINK_CONFIG` JSON did not invalidate Kbuild's unchanged LD command.
`tools.aot.build` now removes its generated `vmlinux.o` before each AOT
link (and final BTF-ID relink), so the wrapper consumes the new manifest.
`results/aot-a1/image-jit-build.log` retains that rejected zero-replacement
result; subsequent linked-image evidence must contain the supplied JIT tiers.

The matched pilot now boots with the supplied JIT objects and matches the
separate native image. `tools.aot.patch_probe` also loads real exported
fixture bodies through native alternatives, static-key and static-call
module patchers; all controls pass. The completed counts, limitations and
raw paths are in [A1 analysis](../../experiments/aot/a1/analysis.md).

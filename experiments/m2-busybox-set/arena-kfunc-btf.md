# Arena ABI kfunc BTF (2026-10-02)

The three same-IR first failures with no source direct-call-closure use all
name `bpf_arena_alloc_pages`. The arena ABI pass adds this call after source
IR analysis when it moves an oversized local or packed call frame to the
arena. All three saved BPF objects contain relocations for both arena
allocation and free, but their object BTF contains no extern FUNC records.
The exact guest vmlinux has both upstream kfuncs as BTF functions. The first
libbpf error was therefore generated-import metadata, not dead source data.

The generic arena ABI pass now attaches typed declaration debug metadata
when it emits these calls. In a 600-byte local-frame fixture, the emitted
BPF ELF has extern FUNC records for both kfuncs in `.ksyms`, with five and
three parameters matching the upstream prototypes. Raw fixture C, IR,
object and BTF dump are under `results/m2-arena-kfunc-btf-20261002/`.
The paired three-function run used the exact original vmlinux IR and
four-vCPU KVM image (bzImage SHA-256
`e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`),
Clang/LLVM 18.1.3, and the same P table and bound imports in both arms.
The parent pass revision `c50d1bd6` compiled all three objects, but libbpf
stopped all three at missing BTF for `bpf_arena_alloc_pages`. Revision
`c1da3599` also compiled all three. Its first failures advanced to
`kallsyms_num_syms`, a packed `amd_pstate` import, and the stock verifier's
arena user-address requirement respectively. None was admitted.

The F guest loader previously assigned the arena user base only to a map
named `arena`. It now selects any arena map by type and sets the established
`1 << 44` base when none is supplied. In a further real four-vCPU KVM run
of the saved `ethtool_aggregate_rmon_stats` object, libbpf resolved both
upstream arena kfuncs and created `ebpfos_component_arena`. The stock
verifier then rejected indirect `callx` (`opcode 0x8d`) at instruction 86
before instruction analysis. This is the new first failure, not an
admission. The map-base experiment that encoded `map_extra` as ENUM64 was
removed: the guest's libbpf rejected that map definition at open.

Raw paired compiler and guest results are under
`results/m2-arena-kfunc-btf-20261002/{control,patched}/`; the final loader
guest log is `results/m2-arena-kfunc-btf-20261002/loader-map-base/guest.log`.
Arena compat provides isolation, not verification. A synthetic-entry load
would not show live component execution.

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
This is a host compiler result; stock-verifier loading on the matching
four-vCPU KVM image is the next check. Arena compat provides isolation,
not verification.

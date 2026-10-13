# Native assembly boundary handoff

[Current stage](../../docs/native-set.md): no new lifting or KOperations.
[Candidate CSV](native-boundaries-20261012.csv): **183 source records** across
**50 families**, including all **69** source-associated symbols in WK's
`163930Z` assembly catalog. These are boundary proposals, not registered
entries or admission gains. Alias, dispatch and unsourced rows are not counted
as additional assembly bodies.

| Family | Smallest original function/sequence to provide |
|---|---|
| IRQ flags / halt | `native_irq_disable/enable`, `native_local_irq_save/restore`, `native_save_fl`, `native_safe_halt/halt` |
| CR / PKRU | `native_read/write_cr*`, `__native_read_cr3`, `rdpkru/wrpkru`; keep CR0/CR4 pinning |
| Descriptor / segment state | `native_load/store_gdt`, `native_load_idt`, `store_idt`, `native_load_tr_desc`, `native_set_ldt`; original segment/base helpers |
| MSR / PMC | `__rdmsr`, `__wrmsrq`, safe MSR helpers, `native_read_pmc`, `rdmsr/wrmsr_safe_regs` |
| Ports | Original scalar `BUILDIO` and `ins*/outs*` expansions |
| User access / fault copy | Typed `raw_copy_from/to_user` around the original `copy_user_generic` body; `__clear_user`; original get/put-user width sequences |
| TLB / cache / fences | `flush_tlb_one_user`, `flush_tlb_local`, `native_flush_tlb_global`; original cache, barrier and serialization helpers |
| Traps | `BUG_func`; original source-site BUG/WARN sequence with its records and continuation |
| CPU queries / entropy | `native_cpuid`, `rdtsc/rdtsc_ordered`, original random helpers |
| Copies / page / string stores | Original memcpy/memmove/memset leaves and width stores; original page call-site sequence when its register ABI differs |
| Checksums / SIMD crypto | `csum_partial_copy_generic`, `csum_fold`; original SHA/BLAKE source FPU envelope |
| Arithmetic / atomics / bits / CPU storage | Original scalar, atomic and per-CPU helper/width specialization |
| FPU state / CPU wait | Original save/restore/xstate and paired kernel FPU begin/end; monitor/wait helpers |
| Instruction patching / static dispatch | `text_poke`, original runtime-constant specialization and selected `__SCT__` entry |
| Context / tracing / boot entries | Original entry boundary; special stack/register/frame ABI remains SC selection work |

SC owns prototype/dispatch resolution, including original call-site wrappers
for special register ABIs; WK selects/registers entries and updates
`docs/native-set.md`. The CSV records source locations and argument, span,
CPU/context, FPU, lifetime and recovery obligations. It claims no registrations,
new compilation, verifier admission or KVM execution. Existing KOperations stay.

[FPU prototype and extent readback](native-fpu-boundaries-20261012.md) refines
the six FPU candidates against canonical and retained L1 BTF.

[TRAP readback/CSV](native-trap-boundaries-20261013.md) distinguishes the
ordinary `BUG_func` prototype from its actual code-address uses, WARN's
variadic caller frame and architectural exception entry. Registration and
address resolution remain separate SC/WK obligations.

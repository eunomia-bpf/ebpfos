# Dynamic per-CPU RMW operands (2026-10-04)

The X86 MC lifter now accepts `INC32m` and the other already supported
memory RMW opcodes when `%gs:` addresses a dynamic pointer operand. The
constraint binder still requires the indirect output and matching indirect
input to name the same pointer. It emits `bpf_this_cpu_ptr` (helper 154),
then one full-width sequentially consistent BPF atomic RMW. Named per-CPU
globals retain their existing ksym conversion. A pointer with no per-CPU
provenance is left for the stock verifier to reject at helper 154; the pass
does not cast a scalar into a trusted pointer. Other segments and section
directives remain unlifted.

The native differential fixture compares `incl %gs:(dynamic pointer)` and
lifted IR on 100,000 seeded inputs, including wraparound, using the same
GS base and aligned cell. Existing named GS unary, GS memory, and ordinary
memory RMW fixtures also pass 100,000 inputs each; their lifted IR emits BPF
ELF with LLVM 18.1.3. The one-root KVM probe emits `call 154` followed by a
single `lock *(u32 *) +=` instruction, with no bytewise replacement stores.
Raw target: `results/p-asm-lifter-20261004/gs-dynamic/target-atomic/`.

The full pinned 1,031-function per-function cut used the matching
`20261004-f696333e3` image and IR and the frozen driver/splitter. The run
resumed after 200 roots, using four compilation workers thereafter. All nine
four-vCPU KVM guest batches exited 0 with one
`F_GUEST_END` each. Raw results:
`results/p-asm-lifter-20261004/gs-dynamic/canonical-cut/`.

| Pinned cut metric | Prior XCHG run | Dynamic GS run | Attributable to P |
| --- | ---: | ---: | ---: |
| BPF compiled | 882 | 886 | +2 |
| Stock verifier admitted | 159 | 159 | 0 |
| First failure: unmapped inline asm | 54 | 50 | -2 |

`alloc_vfsmnt` and `mnt_get_write_access` each gain one MC `INC32m` lift
and one BPF object. The first stops at unresolved extern BTF for
`__start_rodata`; the second reaches the stock verifier, which reports
`R1 type=scalar expected=percpu_ptr_, percpu_rcu_ptr_, percpu_trusted_ptr_`
at helper 154. Both failures remain visible. The raw compiled change is +4:
`alloc_pid` and `up_read` independently recover from earlier entry/backend
errors without using this opcode rule. Two other asm first-failure rows
(`current_save_fsgs`, `copy_thread`) are reclassified as LLVM errors with
unchanged P lift counts, so the raw asm count falls by four. The admitted
function set is identical before and after. The latest separate composed
route remains 25 providers / 21 exercised; it was not rerun, and neither
new BPF object was admitted. Arena compat isolation is not verification.

The current emitted-error residue is
`results/p-asm-lifter-20261004/gs-dynamic/opcode-residue.tsv`. Counts are
error sites and nonexclusive affected roots, not a claim that all sites of
each opcode are unlifted. The leading rows are `CLI` 34/31, `STI` 37/27,
`PUSHF` 58/26 (Q's CPU state), and `SHRL` 4/4 (U's runtime section
convention). The table includes every remaining emitted mnemonic and its
affected BusyBox functions. Next P work is after Q/U's state and section
passes: provenance-safe admission for the invalid-access/other rejects.

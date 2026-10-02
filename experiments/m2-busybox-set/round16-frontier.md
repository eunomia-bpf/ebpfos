# BusyBox x86 operation frontier

Exact trace-to-LTO joins: **976**. With the selected KOperation table, **862** have at least one unmapped x86 form in their same-IR direct-call closure; **114** have none. In the saved baseline, **862** of these were marked `unmapped_x86_operation`. Relative to that baseline, **0** clear the x86 preflight and **0** enter it under the selected table; these are preflight changes only. **25** functions have exactly one distinct unmapped form across the closure.

## Single-form opportunities

| Exact form SHA-256 | KOperation class | Sole form | Affected functions | Directly executed | Assembly excerpt |
| --- | --- | ---: | ---: | ---: | --- |
| `9f9bd0a58dfa8801` | `percpu_access:typed_pointer_proof_needed` | 3 | 743 | 65 | `movq %gs:$1, $0` |
| `cbddfbf4cf4efedf` | `outside:other_assembly` | 3 | 492 | 17 | `# ALT: oldinstr 771: movq $2,$0 772: # ALT: padding .skip -(((775` |
| `dd32425efa64c76e` | `memory_barrier:memory_order_proof_needed` | 3 | 503 | 4 | `# ALT: oldinstr 771: # ALT: oldinstr 771: rdtsc 772: # ALT: paddi` |
| `e608131b51b5553d` | `outside:other_assembly` | 3 | 495 | 2 | `bsfl $1,$0` |
| `a57c7ae5b31ab2aa` | `memory_barrier:memory_order_proof_needed` | 2 | 483 | 2 | `` |
| `0b58944aae738a32` | `outside:other_assembly` | 1 | 523 | 43 | `# ALT: oldinstr 771: # ALT: oldinstr 771: jmp 6f 772: # ALT: padd` |
| `f4a1c5113341e472` | `outside:other_assembly` | 1 | 601 | 39 | `ud2` |
| `7f73427712313e13` | `atomic_or8:descriptor_needed` | 1 | 520 | 39 | `.pushsection .smp_locks,"a" .balign 4 .long 671f - . .popsection ` |
| `7a945048d9b11e5f` | `atomic_and8:descriptor_needed` | 1 | 504 | 31 | `.pushsection .smp_locks,"a" .balign 4 .long 671f - . .popsection ` |
| `b03b8579f3d8114d` | `outside:other_assembly` | 1 | 472 | 9 | `bsrl $1,$0` |
| `e0916701d0eea7c4` | `memory_barrier:memory_order_proof_needed` | 1 | 38 | 8 | `` |
| `5a0801b24d1e1688` | `percpu_access:typed_pointer_proof_needed` | 1 | 476 | 6 | `decq %gs:$0` |
| `59ccbfe148222993` | `outside:other_assembly` | 1 | 598 | 3 | `1: mov $1, $0 2: .pushsection __ex_table, "aM", @progbits, 12 .ba` |
| `31e6d30b31b28a4a` | `outside:other_assembly` | 1 | 1 | 1 | `inb ${1:w}, ${0:b}` |
| `0b55d5e8f58abd16` | `outside:other_assembly` | 1 | 1 | 1 | `outb ${0:b}, ${1:w}` |

## Widest overlapping forms

| Exact form SHA-256 | KOperation class | Affected functions | Trace events | Directly executed |
| --- | --- | ---: | ---: | ---: |
| `2ca13bd906364fdc` | `percpu_access:typed_pointer_proof_needed` | 770 | 82,167 | 11 |
| `b6049562db39eca1` | `percpu_access:typed_pointer_proof_needed` | 769 | 82,366 | 12 |
| `9186b91166f00f12` | `outside:not_inline_asm` | 758 | 86,244 | 156 |
| `76ee071764bbb8eb` | `outside:not_inline_asm` | 758 | 86,244 | 156 |
| `b1a50f952d262d7b` | `outside:other_assembly` | 749 | 85,399 | 130 |
| `9841715b45892ef1` | `percpu_access:typed_pointer_proof_needed` | 745 | 85,408 | 129 |
| `64fbca0130006276` | `percpu_access:typed_pointer_proof_needed` | 745 | 84,866 | 127 |
| `9f9bd0a58dfa8801` | `percpu_access:typed_pointer_proof_needed` | 743 | 83,296 | 65 |
| `e954382fd9dd0f27` | `percpu_access:typed_pointer_proof_needed` | 740 | 80,163 | 51 |
| `0a1b969a4827a950` | `percpu_access:typed_pointer_proof_needed` | 721 | 79,836 | 10 |

`Affected functions` counts exact-joined traced functions that can reach an unmapped form. Forms overlap across closures. `Sole form` counts functions whose entire direct-call closure contains only this one distinct unmapped form; clearing it would clear their x86 preflight only. Trace events are workload frequency, not a verifier or performance forecast. Direct calls outside this LTO link unit and indirect calls are excluded.

The exact committed lowering table was used without form extension. Lowering table SHA-256: `77b7c3bdd27b3671fd7e5c4ca77b3c75636342d586d7e3cf9b5dd519ec35b6ec`. Source: the saved whole-kernel vmlinux inventory and the real 4-vCPU BusyBox KVM trace. Trace and LTO use the same image. No new BPF codegen, verifier, or execution outcome is claimed. Arena compat isolation is not verification.

Raw per-function and exact-form rows: `results/m2-busybox-r16-20261002/frontier`.

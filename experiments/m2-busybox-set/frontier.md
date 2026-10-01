# BusyBox x86 operation frontier

Exact trace-to-LTO joins: **1,077**. With the current generated KOperation table, **924** have at least one unmapped x86 form in their same-IR direct-call closure; **153** have none. In the saved baseline, **917** of these were marked `unmapped_x86_operation`. Relative to that baseline, **8** clear the x86 preflight and **15** enter it under the stricter descriptor-backed rules; these are preflight changes only. **51** functions have exactly one distinct unmapped form across the closure.

## Single-form opportunities

| Exact form SHA-256 | KOperation class | Sole form | Affected functions | Directly executed | Assembly excerpt |
| --- | --- | ---: | ---: | ---: | --- |
| `fa039d6a6158904e` | `outside:other_assembly` | 14 | 772 | 227 | `1: ud2 .pushsection __bug_table,"aw" 912: .pushsection .discard.a` |
| `5fb7531b70dda0da` | `outside:other_assembly` | 8 | 824 | 221 | `1: jmp ${2:l} # objtool NOPs this .pushsection __jump_table, "aw"` |
| `edb8bea978ca0f27` | `memory_barrier:memory_order_proof_needed` | 6 | 682 | 50 | `lock addl $$0,-4(%rsp)` |
| `5cc7e6f1887b45b1` | `outside:other_assembly` | 4 | 682 | 68 | `lea (2f)(%rip), $0 1: .pushsection __bug_table,"aw" 912: .pushsec` |
| `68dda4f306d4baea` | `outside:other_assembly` | 3 | 679 | 49 | `1: ud2 .pushsection __bug_table,"aw" 912: .pushsection .discard.a` |
| `cbddfbf4cf4efedf` | `outside:other_assembly` | 3 | 672 | 22 | `# ALT: oldinstr 771: movq $2,$0 772: # ALT: padding .skip -(((775` |
| `a57c7ae5b31ab2aa` | `memory_barrier:memory_order_proof_needed` | 2 | 677 | 4 | `` |
| `9f9bd0a58dfa8801` | `percpu_access:typed_pointer_proof_needed` | 1 | 785 | 90 | `movq %gs:$1, $0` |
| `0b58944aae738a32` | `outside:other_assembly` | 1 | 701 | 55 | `# ALT: oldinstr 771: # ALT: oldinstr 771: jmp 6f 772: # ALT: padd` |
| `7f73427712313e13` | `atomic_or8:descriptor_needed` | 1 | 689 | 46 | `.pushsection .smp_locks,"a" .balign 4 .long 671f - . .popsection ` |
| `7a945048d9b11e5f` | `atomic_and8:descriptor_needed` | 1 | 682 | 38 | `.pushsection .smp_locks,"a" .balign 4 .long 671f - . .popsection ` |
| `71fcf8f4a4554636` | `percpu_access:typed_pointer_proof_needed` | 1 | 672 | 27 | `incl %gs:$0` |
| `9db55a766e82fdef` | `percpu_access:typed_pointer_proof_needed` | 1 | 690 | 12 | `movq $1, %gs:$0` |
| `59ccbfe148222993` | `outside:other_assembly` | 1 | 668 | 5 | `1: mov $1, $0 2: .pushsection __ex_table, "aM", @progbits, 12 .ba` |
| `ab65e2a2cca4bfc0` | `outside:other_assembly` | 1 | 669 | 4 | `bsr $1,$0` |

## Widest overlapping forms

| Exact form SHA-256 | KOperation class | Affected functions | Trace events | Directly executed |
| --- | --- | ---: | ---: | ---: |
| `5fb7531b70dda0da` | `outside:other_assembly` | 824 | 82,982 | 221 |
| `b6049562db39eca1` | `percpu_access:typed_pointer_proof_needed` | 808 | 82,496 | 155 |
| `2ca13bd906364fdc` | `percpu_access:typed_pointer_proof_needed` | 808 | 82,496 | 154 |
| `9f9bd0a58dfa8801` | `percpu_access:typed_pointer_proof_needed` | 785 | 80,119 | 90 |
| `e954382fd9dd0f27` | `percpu_access:typed_pointer_proof_needed` | 784 | 80,034 | 110 |
| `9186b91166f00f12` | `outside:not_inline_asm` | 784 | 81,890 | 192 |
| `76ee071764bbb8eb` | `outside:not_inline_asm` | 784 | 81,890 | 193 |
| `bd82b2d02fbfa276` | `outside:other_assembly` | 778 | 81,732 | 165 |
| `64fbca0130006276` | `percpu_access:typed_pointer_proof_needed` | 775 | 81,284 | 172 |
| `9841715b45892ef1` | `percpu_access:typed_pointer_proof_needed` | 774 | 81,764 | 163 |

`Affected functions` counts exact-joined traced functions that can reach an unmapped form. Forms overlap across closures. `Sole form` counts functions whose entire direct-call closure contains only this one distinct unmapped form; clearing it would clear their x86 preflight only. Trace events are workload frequency, not a verifier or performance forecast. Direct calls outside this LTO link unit and indirect calls are excluded.

The measured base table was extended with **2,850** additional exact forms from the LTO IR before KOperation generation, so unlisted forms with ready descriptors are recognized. Generated lowering table SHA-256: `74de340115ad4f7a1d184ae6b41c5665fc0241080033b20f818752e712e099b4`. Source: the saved whole-kernel vmlinux inventory and the real 4-vCPU BusyBox KVM trace. The trace image differs from the LTO image, so exact symbol joins are comparative. No new BPF codegen, verifier, or execution outcome is claimed. Arena compat isolation is not verification.

Raw per-function and exact-form rows: `/workspaces/repository/results/m2-busybox-frontier-20261001`.

# `versions.csv`'s `*_bytes` are characters of disassembly text, not code bytes

`experiments/usecases/component-composition/versions.csv` has
`baseline_bytes` / `candidate_bytes` columns that read like section sizes.
They are not. `versions.py:300-301` computes
`sum(len(line) for line in theirs)` over the strings returned by
`disassembly()` — each element is one line of
`llvm-objdump-18 -d --no-show-raw-insn` output for that function's body.
So the figure is the total character count of the printed disassembly,
mnemonics, operands, tabs and all. It moves when an operand name gets
shorter, and it has no fixed relation to the `.text.<fn>` section size.

For `alloc_pid` the three numbers that look comparable are all different
quantities:

| source | value | what it is |
| --- | --- | --- |
| `versions.csv` `candidate_bytes` | 5,483 | characters of disassembly text |
| `versions.csv` `candidate_instructions` | 318 | instruction lines in the body |
| `llvm-objdump-18 -h 4/program.o` `component/alloc_pid` | 0xa48 = 2,632 | section file size |
| AOT image tier table `size` | 2,098 | bytes of the compiled body in the image |

318 instructions in 2,098 bytes is ~6.6 B/instruction: BPF has 8-byte and
16-byte encodings, so instruction count and section size are not
proportional either. Use `candidate_instructions` for "how many
instructions", the object's section size for "how big is the body", and the
image table's `size` for "how big is it in the image". Never quote
`*_bytes` as a size.

The instruction count itself does reconcile, and is worth checking that
way: `grep -cE '^\s+[0-9a-f]+:'` on
`llvm-objdump-18 -d --no-show-raw-insn -j component/<fn> 4/program.o` gives
318 for `alloc_pid`, matching `candidate_instructions`.

# Reading the AOT tier table out of the image: stop at `__ebpfos_aot_tiers_end`

The table sits in `.rodata` between `__ebpfos_aot_tiers_start` and
`__ebpfos_aot_tiers_end`. Reading to `_end` instead runs past the table into
BSS and produces 57,151 rows rather than 43,657 — a wrong row count that
still parses as a table, because the bytes past the table are ordinary
`.rodata` strings: the very first ones are `\0\0\0\0Linux version 7.1.8+
(root@coder-…)`, and 12,147,848 bytes of such text yield 13,494
newline-separated non-empty lines that parse like table rows. On the current
image the two symbols are
`0xffffffff82754b3c` and `0xffffffff82a6a378` (span 3,233,852 B), while
`_end` is `0xffffffff83600000`.

Correct read, with `.rodata` vaddr `0xffffffff82200000` and file offset
`0x1400000`:

    start = __ebpfos_aot_tiers_start ; end = __ebpfos_aot_tiers_end
    read [foff + (start - vaddr), end - start)

gives 43,657 rows, header `function,native_section,offset,size,replacement`,
`jit` 42,443 / `native` 1,214, and zero duplicate function names — the same
split `inputs/counts.json` states.
# MC per-CPU scalar load (2026-10-04)

The cut-mode pinned 1,031-root control compiled 868 functions and admitted 146
with the stock verifier. Preflight marked 94 roots `unmapped_x86_operation`, but
without preflight only 54 of those still stop at inline assembly after entry
optimization. Of the 70 actual inline-asm failures, 40 have one of eight
`MOV8rm`, `MOV16rm`, `MOV32rm`, or `MOV64rm` `%gs` source forms in their own
body. The form-level counts are nonexclusive: 40 affected roots is their union.

The P lifter binds the register output and indirect memory input from their
constraints, expands the template, and accepts only a single parsed X86 MC
`MOV*rm` with the bound registers, zero displacement, and a GS segment
override. The pointer must resolve to a named per-CPU global or a GEP rooted
there. It calls BPF helper 154 with that BTF per-CPU symbol and emits a volatile
scalar load. This also permits reading the `this_cpu_off` per-CPU scalar;
subsequent address arithmetic still faces the stock verifier. Runtime-loaded
and unknown pointers, other segments, sections, and other opcodes remain asm.

`test_asm_gs_load.py` compiles the original templates and lifted IR natively
and compares 100,000 seeded values each for 8, 16, 32, 64, and
`this_cpu_off` 64 bit loads. Negative pointer and FS cases remain unlifted;
the positive IR emits BPF ELF. `test_asm_lifter.py` also passes. The MC probe
accepts form IDs 291, 292, 293, 697, 710, 758, 819, and 857, with 293
source sites across the whole image. It uses a synthetic named per-CPU symbol
at form preflight; the production pass repeats pointer provenance checks at
each site.

In a cut-mode KVM trial of the 40 previously asm-blocked roots, **12 compile**
and **0 pass the stock verifier**, versus 0/0 in the paired full control.
Eight of those 12 hit verifier or native-import pointer failures, three fail
libbpf's extern BTF lookup for packed native imports, and one reaches an
unknown-opcode verdict. Six of the eight pointer-class cases first hit denied
native kernel function calls, while two hit unbounded map-pointer arithmetic.
`this_cpu_off` itself resolves as a BTF var in the guest. The full compiler
pass emits **881/1,031** objects, up from 868. Twelve are these GS-load roots;
the thirteenth, `alloc_pid`, previously stopped at `entry_failed` on an
`Invalid no_cfi record` in F before P ran, so its improvement is not
attributable to the load rule. Remaining inline-asm first failures fall from
70 to 57: 12 compile and `arch_scale_freq_tick` advances to a separate backend
selector error. All nine real KVM batches reached `F_GUEST_END` and exited 0.
The **stock-verifier admitted set is identical** at **146/1,031**, with no
gained or lost root. The latest separate composed route remains 25 providers
and 21 exercised; composition was not rerun because no root gained admission.
This step moves the pinned cut metric **+13 compiled total (+12 attributable),
+0 admitted, +0 composed providers**. Raw targeted run:
`results/p-asm-lifter-20261004/gs-load/target-cut/`; full run:
`results/p-asm-lifter-20261004/gs-load/canonical-cut/`.

The 57 remaining cut roots with `unmapped_inline_asm` produce this opcode
residue in their first optimized BPF codegen attempt. Sites count emitted
error occurrences, so they can differ from original source call counts;
roots are nonexclusive. A `*` means the log gives an instruction family but
does not retain enough operand detail to name one exact MC opcode. Section
templates remain U's work. Full names and less frequent rows are in
`results/p-asm-lifter-20261004/gs-load/opcode-residue.tsv`.

| Opcode or family | Error sites | Affected BusyBox roots |
| --- | ---: | ---: |
| `CLI` | 35 | 32 |
| `STI` | 38 | 28 |
| `PUSHF64` | 60 | 27 |
| `MOV32*` | 9 | 5 |
| `ADD32*` | 5 | 4 |
| `SHR32*` (section template) | 4 | 4 |
| `MOV16*` | 7 | 3 |
| `FXRSTOR64` | 2 | 2 |
| `XCHG64*` | 2 | 2 |

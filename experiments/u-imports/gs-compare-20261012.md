# Scalar GS compare-and-exchange — 2026-10-12

The generic compiler rule now binds unlocked GS CMPXCHG at **8, 16, 32 and
64 bits** through the original-layout typed CPU area. In a scoped compiler
pair, the original `mod_node_page_state` changes from a byte CMPXCHG binding
refusal to compilation. Its KVM load still rejects the nullable incoming node
argument before CPU storage, after 17 processed instructions. **Zero original
admission gains** are claimed; WK's next containing measurement is pending.
[CSV extract](gs-compare-20261012.csv). Annotations: **0 added / 1 total**.

The stock proof retains the desired and expected scalar inputs across CPU
selection, loads the original field at its exact width, compares the old word
with the width-normalized expected word, and checks a store on both outcomes.
The failed comparison stores the old word: x86 requires a writable destination
even on failure. Missing writer authority cannot be bypassed by making the
comparison fail. Pointer fields and partial pointer accesses remain rejected.
The proof returns the zero-extended old word, retains the full desired word
in register 6 and normalized expected word in register 7, and clears registers
3–5. LLVM declares both additional scratch clobbers.

Native execution uses one unlocked GS CMPXCHG at the source instruction.
Register moves establish the proof's register results without changing its
flags. There is no native helper or extra memory access in the emitted effect.
The source's CPU selection, preemption and interrupt operations remain in
place. Interrupt contention, migration and preemption stress were not run.
The source success flag is derived from returned old versus expected, without
a racing reload. LLVM MC checks widths and operands; numeric templates,
negative offsets, wrong address spaces, pointer exchanges, FS forms and LOCK
forms remain unbound by this scalar GS rule. Ordinary wide and locked rules
retain their existing paths. No verifier analysis, budget, NULL check,
argument contract, field nullability or modeled lifetime is changed.

**102 host controls** pass: 20 decoder/footprint controls, 13 narrow XADD
controls, 19 pointer-store controls and 50 arithmetic controls. Exact field
widths and repeated lowering pass. The before compiler uses the same unrelated
frozen headers as the after compiler, differing in the five rule files.
It refuses the original core and all four new source CMPXCHG widths. The
existing four-width XADD load object and all authority/site tables are
byte-identical before and after; its exact loaded-artifact verdict is reused,
without claiming an additional before-arm execution.

Real four-CPU KVM gives **40 load controls: 8 admit / 32 reject**, with no
failed expectations. Refusals cover missing authority, missing authority on
failure, another function's authority, NULL, a read-only scalar symbol, pointer
slots, object bounds and descriptor payload bounds. Negative programs never
execute. The source global independently admits with its original diagnostic
NULL check, using exact per-function field authority delivered before load.

The same C source is compiled for native Linux and eBPF and executed in
separate KVM guests. **1,024/1,024** compare-and-exchange source records match,
including old values, success flags and every neighboring byte. The existing
XADD source also matches **1,024/1,024** records. A direct descriptor test
matches **4,096/4,096** native register and memory records, 1,024 per width,
covering successful and failed comparisons, expected inputs with high bits,
old-value extension, both retained scratch words, the three cleared registers
and all seven sample fields. Private CPU storage is outside the kernel
gitlink; native Linux uses a private GS window. These tests do not execute
installed Linux counters or the rejected original core body.

The fixture-free product image additionally boots in KVM and admits all four
widths against an existing scalar CPU field, **load only**. No private carrier
exists in that image. Its exact image/BTF/config identities are in the CSV.
Kernel `c7ce3bb8073413eef1c6b35caf1d8918bc3becdf` is pushed before the parent
gitlink. The fixture-free image is
`.build/u-gs-compare/image/arch/x86/boot/bzImage`, SHA256
`a36639b471159ee33bd85b39c569b17e1341370463921e991c2f368e53a9c784`;
its BTF is `b7b44f0e5a3e6b913107c096d229adb938a93c7f2669b2cffb72066618af044f`.
The private execution image is `8a43f55e115292eb409f54402961660538baea37f7d2c7319299bfd3dcd5ad69`,
with BTF `fc72bce890faf01fc9976c695b47f79556ccd2076c8965aee7bd6770a08ac958`.
The canonical config remains `758a32380d2a6aa473041b4ddf06d448bfc3982d3e40f20d168f6f666c10e906`.
LLVM is 18.1.3; the compiler snapshot starts at `d856fa2f8d8c`, kernel at
`0243138642ac`. Canonical native Linux runs separately.

An initial kernel build used a pointer-valued BTF lookup directly with boolean
compound assignment; converting the result explicitly to boolean fixed the
build. An initial host assertion wrongly prohibited Clang's existing boolean
flag assumption; the final test checks that lowering adds no assumptions.
A preparation script initially used an obsolete common-code delimiter and
reran that failed host check; the corrected delimiter and refreshed authority
helpers were used before any source execution. These failed attempts remain
compressed alongside the successful results; they are diagnostics, not
verifier counterexamples or executed candidates.

Raw: `results/u-gs-compare-20261012/`, including compressed KVM commands,
serial output, verifier/JIT logs, native traces, source/products archives and
the recipes. Canonical IR, BTF and images stay in place. No whole-image batch
was run. WK confirms the previous narrow-XADD step in its
[containing scoped check](../../archive/history/wk-runs/wk-hubs-20261012T070417325153Z.md):
fixed six-hub delta 0/0/0. Zone's dynamic GS binding already compiles; its
nullable formal and ring's nullable descriptor arithmetic remain open.
Indexed pointer stores, CPU object producers, linked/deleted field phases
and retry termination remain separate compiler obligations.

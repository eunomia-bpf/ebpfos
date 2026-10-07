# File-assembly compilation

Architecture: [`docs/design.md`](../../docs/design.md); repository workflow:
[`AGENTS.md`](../../AGENTS.md). Current census: [CENSUS.md](CENSUS.md).

The C++ tools read assembled x86-64 ELF functions, with LLVM MC decoding and
ELF relocations. `asm_file_lift.cpp` injects LLVM definitions into its input
module. It infers the ABI from an existing C declaration or the original
inline-assembly callers' fixed-register constraints. A complete single CALL
can bind directly to its lifted definition. Partial templates, alternatives
and extra caller instructions are retained until their semantics are handled.

```sh
sh tools/componentizer/plan/build-asm-files.sh .build/p-asm-files
python3 tools/componentizer/plan/test_asm_files.py
.build/p-asm-files/lift input.bc assembled.o symbols.txt lifted.bc report.json
.build/p-asm-files/lift input.bc assembled.o symbols.txt lifted.bc report.json \
  --features /workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv
```

`symbols.txt` selects compilation units, one ELF symbol per line. It does not
select replacement implementations. Every accepted body comes from decoded
instructions. `--no-inline` retains subprograms for measurement; normal
compilation may inline them. Output is ordinary LLVM IR for the existing
idiom passes, component linker, BPF backend and stock admission.

The `--features` input selects Linux alternatives for the configured machine.
The C++ reader resolves the packed section fields through ELF PC32/PC64
relocations, retains section coordinates, applies inverted feature tests and
chooses the last eligible record at each site with the largest original span.
Replacement instructions keep their logical code addresses; control transfers
are resolved before rebuilding the CFG. Missing features, unsupported direct
call alternatives and overlapping sites remain errors. No host CPUID default
or instruction-text match determines the selection.

MOVS/STOS are decoded instructions lowered to element loops, with REP count,
pointer updates, zero count and ascending/descending direction preserved.
Their ordinary memory effects have an IR meaning and need no KOperation.
The C ABI supplies a clear direction flag on entry and requires it on return;
raw register callers need their own bound state or an explicit CLD. Arithmetic
flags are preserved by these instructions. Register aliases retain overlapping
byte/word state without inventing their unused high bits. Faultable string
instructions still need the recorded Linux exception recovery semantics.

The census additionally accepts the saved M2 JSON graph, a machine ELF, an
LLD map, the MC inline-call observations, an object/source TSV, and original
IR. The pinned boot image can supply a stripped machine ELF when the original
unstripped `vmlinux` is unavailable. The symbol extents still come from the
saved map. Its output retains uncertain source attribution and caller ABIs.

Module-level assembly labels and weak aliases are read through LLVM MC.
Assignments to a single symbol are recorded as possible aliases; the census
also checks whether alias and target have the same saved image extent and
whether the target has a C IR body. This is attribution, not admission.
`module-object` assembles the unchanged module assembly into an ordinary ELF
object with symbols and relocations; the census can compare its bodies with
the original image, then the same whole-function lifter consumes it.

```sh
.build/p-asm-files/module-object input.bc module.o module-report.json
python3 tools/componentizer/plan/test_asm_module_object.py
```

The module-assembly report does not guess a prototype or the compilation unit
of assembly in the merged LTO module. A per-unit bitcode input supplies its
own source filename. Weak aliases can be overridden by linking and require
the configured image match before being attributed to their target.

```sh
.build/p-asm-files/census M2.json image.elf linker.map assembly-calls.json \
  objects.tsv original.bc census.json
python3 experiments/p-asm-files/report-census.py census.json \
  experiments/p-asm-files/CENSUS.md
```

The differential runner links the actual Linux `.S` object into a native
oracle and its lifted IR into a separate BPF object. They run in separate KVM
guests. It uses the existing libbpf C runner, retains raw stock logs and checks
loaded function records. Native code generation of lifted IR is an optional
instruction-semantics diagnostic, never an eBPF result. `measure.py` joins the
C++ emitted source graph and the measured assembly admissions with M2.

Direct assembly tail transfers use symbol/relocation targets and forward the
current argument registers through the caller's C ABI. The separately lifted
callee must satisfy that ABI and remains an ordinary linked-body obligation.
Incompatible declarations, undefined targets, interior labels, conditional
external branches and transfers with saved registers still on the stack are
errors. Ordinary assembly CALLs and raw-register tail ABIs remain open.

Local PC-relative references to allocated, read-only ELF sections become
private LLVM constant byte arrays with the section's alignment. References in
different lifted functions share the same array and retain their offsets.
Mutable, external and executable symbols require typed data/code bindings;
constant sections containing relocations also remain binding obligations.

SSE integer moves, packed dword/qword arithmetic, bitwise operations, byte
and dword shuffles, shifts and low-lane unpacking use scalar IR lanes. Reads
precede overlapping writes; legacy writes preserve upper vector-register
state. These operations preserve integer flags. Aligned memory loads require
an existing alignment fact. Narrow ABI inputs bind only their supplied bits;
SSA carries later register definitions across branches and rejects any live
unknown high bits at a join. Native host diagnostics cover randomized shuffle
masks, carry, out-of-range shifts, flag preservation and register definitions.

Immediate memory stores use the same MC memory-address operands as register
stores. `MOV8mi`, `MOV16mi` and `MOV32mi` store their decoded-width constant;
`MOV64mi32` stores the sign-extended 32-bit immediate as 64 bits. They preserve
the flags and other register state. Native fixture diagnostics cover unaligned
addresses, guard bytes, sign extension and condition flags.

The image-matching module-assembly helper is tested with `--pilot module`
and `.build/p-asm-files/alternative-module.o`. The native oracle exposes its
local symbol and keeps the original code sections, dropping unrelated export
and initcall records with undefined C symbols. The completed differential run
is `results/p-asm-module-store-20261007/`; its driver checks every byte of a
32-byte stack buffer over 1,024 cases. `nop_func` is available as lifted IR,
but its empty call is optimized away in the retained control; this fixture
does not qualify it. The caller that triggers INT3 remains a P7 exception
context obligation.

Unsupported instructions, live unbound state, unresolved external/indirect
branches and architectural stack accesses remain compile errors. Exception
records report their instruction, recovery target and type/data; jump-label
records require mutable key bindings. Those semantics remain open. There is no native fallback or synthetic
KOperation declaration. [STATUS.md](STATUS.md) records the remaining work.

The page-copy batch is reproducible with:

```sh
python3 experiments/p-asm-files/run-weights.py --pilot page \
  --lifter .build/p-asm-files/lift \
  --object .build/u-endstate-kernel/arch/x86/lib/copy_page_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-page --results results/p-asm-page-20261007
python3 experiments/p-asm-files/measure.py \
  --census .build/p-asm-files/m2-census.json \
  --emitted-graph results/p-asm-page-20261007/canonical-source-graph.tsv \
  --outcomes results/p-asm-page-20261007/m2-outcomes-snapshot.json \
  --run results/p-asm-weights-final-20261007 --run results/p-asm-page-20261007 \
  --output results/p-asm-page-20261007/closure-measurement.json
```

`native_alternatives.cpp` is oracle support, not product code. It reads resolved
Linux records linked into the native executable and applies the saved machine
features. These pilots select empty replacements; nonempty/native direct-call
patches are rejected until oracle relocation support is implemented. This keeps
the native oracle's configured instruction choice aligned with the lifter
without replacing a function. Guest execution and verifier logs are compressed
only for serial transport and restored unchanged into each raw run directory.

The SSE Blake2s batch uses `--pilot blake` with the original
`.build/u-endstate-kernel/lib/crypto/x86/blake2s-core.o`, build directory
`.build/p-asm-blake-counted` and raw directory
`results/p-asm-blake-counted-20261007`. Its driver retains the complete private
state and input arrays. `--diagnose-native-lift` additionally checks native
code generated from the lifted IR, with LLVM constant initializers retained.
`blake_review.py` is an independent bounded test, not product code.

The runner applies the C++ `ebpfos-constant-loop-counts` pass after ordinary
optimization and before BPF code generation. It expresses exact constant loop
counts from ScalarEvolution as scalar induction variables. It preserves body
effects and leaves unknown/multiple-exit loops unchanged. The soundness
argument and observed pointer-loop failure are in
[constant-loop-counts.md](../../docs/idioms/constant-loop-counts.md).
The compiler diagnostic is `python3 tools/componentizer/idioms/test_constant_loop_counts.py`.

The runner then applies LLVM complete unrolling to exact loops with at most
16 iterations (IR cost threshold 100,000), recovers integral constant pointer
offsets, and optimizes again. Constant-pointer recovery turns integer address
round trips into non-inbounds byte GEPs, including expressions nested beneath
constant GEPs. LLVM can consequently fold the original read-only permutation
table. Remaining exact loop counts are expressed again after O2. The rule and
limits are in [constant-pointer-offsets.md](../../docs/idioms/constant-pointer-offsets.md);
its diagnostic is `python3 tools/componentizer/idioms/test_constant_pointer_offsets.py`.
The successful SSE regression with this pipeline is
`results/p-asm-blake-sse-folded-20261007/`.

`--pointer-state` enables pointer-register SSA recovery, exact private-call
address projections, scaled nonzero guards, guarded narrowing identities,
pointer identities and coupled pointer/count induction. The pipeline retains
scalar-derived loop addresses with `llc -disable-lsr` and uses the existing
dynamic memory-loop expansion after optimization. Each rule has a soundness
argument in `docs/idioms/`; the compiler diagnostics are:

```sh
python3 tools/componentizer/idioms/test_pointer_register_state.py
python3 tools/componentizer/idioms/test_pointer_argument_bits.py
python3 tools/componentizer/idioms/test_scaled_nonzero_guards.py
python3 tools/componentizer/idioms/test_guarded_integer_roundtrips.py
python3 tools/componentizer/idioms/test_pointer_identities.py
python3 tools/componentizer/idioms/test_pointer_induction.py
```

The completed original copy/fill batch is reproducible with:

```sh
python3 experiments/p-asm-files/run-weights.py --pilot memory \
  --memory-alignment 256 --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-files/lift-immediate \
  --object .build/u-endstate-kernel/arch/x86/lib/memcpy_64.o \
  --set-object .build/u-endstate-kernel/arch/x86/lib/memset_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-memory-narrow-count \
  --results results/p-asm-memory-narrow-count-20261007
```

Both native and eBPF fixtures use actual aligned allocations. The data globals
retain their BTF linkage so libbpf selects a page-aligned mmapable map; the C++
allocation observer records the actual flags and rejects a missing allocation
guarantee for the requested alignment. This catches the observed static-map
allocation bug without changing the assembly body. The batch compares 512
copy and 512 fill cases, full buffers and return values, and separately loads
the BPF program in the original canonical guest. See [STATUS.md](STATUS.md)
for its scope, retained negative controls and closure remeasurement.

The original local fill entry is isolated by `--memory-set-only`. Both request
tags test it on the same 512-seed input series, retaining every destination and
source byte. Its declaration is an explicit standard C ABI test boundary; it
does not infer original caller constraints where none are observed.

```sh
python3 experiments/p-asm-files/run-weights.py --pilot memory \
  --memory-set-only --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-files/lift \
  --object .build/u-endstate-kernel/arch/x86/lib/memset_64.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-set-scaled --results results/p-asm-set-scaled-20261007
```

The success run retains original native/eBPF differential output and canonical
stock admission. It qualifies this bounded private fixture; original kernel
callers and larger lengths have separate compilation/context obligations.

The SHA-NI batch uses the same whole-function lifter and pipeline:

```sh
python3 tools/componentizer/plan/test_asm_sha256.py
python3 tools/componentizer/idioms/test_exact_loop_counts.py
python3 experiments/p-asm-files/test_sha256_review.py
python3 experiments/p-asm-files/run-weights.py --pilot sha256 \
  --scheduler source --pointer-state --diagnose-native-lift \
  --lifter .build/p-asm-sha-ni/lift \
  --object .build/u-endstate-kernel/lib/crypto/x86/sha256-ni-asm.o \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage \
  --build .build/p-asm-sha-ni-exact \
  --results results/p-asm-sha-ni-exact-20261007
```

SHA instruction opcodes lower to scalar lanes; no compression implementation
replaces the source body. `--scheduler source` selects LLVM's source-order
schedule to reduce spills. The runner applies `ebpfos-exact-loop-counts`
after pointer recovery, expressing only exact counts proved by
ScalarEvolution. The [opcode rules](../../docs/idioms/assembly-sha256.md) and
[loop proof](../../docs/idioms/exact-loop-counts.md) describe their limits.
The completed batch retains 1,024 separate native/eBPF pairs, full private
state guards and input bytes, independent numerical review and original
canonical stock admission. Counts are one or two blocks; zero blocks and
original kernel caller contexts remain unmeasured.

`--pilot blake --blake-symbol blake2s_compress_avx512` selects the other original
ELF body. It uses the same private state/input fixtures and independent test
review. The runner preserves native diagnostics even when BPF code generation
fails, and never executes a stale object from that failure. The current KVM
CPU rejects the original AVX512 oracle with an illegal instruction. The
constant-table pipeline now generates BPF within the stock stack limit and
passes a canonical stock load plus 1,024 eBPF arithmetic-review cases in
`results/p-asm-blake-avx-folded-20261007/`. When the native oracle fails, the
runner preserves these independent BPF diagnostics in `bpf-control.json`,
returns failure, and creates no qualified differential `summary.json`.

AVX/EVEX vector writes zero upper register lanes; the opcode emitter models
rotations, byte extension, extraction, permutation indices and immediate
ternary truth tables with scalar IR. Instruction definitions follow Intel's
[instruction-set reference](https://www.intel.com/content/dam/develop/external/us/en/documents/319433-024-697869.pdf),
including VPERMI2D (section 5-590) and VPTERNLOGD (section 5-883). Host EVEX
checks compare the emitted IR to bounded mathematics; native AVX2 fixtures
additionally check overlapping register writes and VZEROUPPER effects.

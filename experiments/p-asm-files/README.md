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

Unsupported instructions, live unbound state, unresolved external/indirect
branches and architectural stack accesses remain compile errors. Exception
records report their instruction, recovery target and type/data; jump-label
records require mutable key bindings. Those semantics remain open. There is no native fallback or synthetic
KOperation declaration. [STATUS.md](STATUS.md) records the remaining work.

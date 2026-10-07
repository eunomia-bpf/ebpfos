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
```

`symbols.txt` selects compilation units, one ELF symbol per line. It does not
select replacement implementations. Every accepted body comes from decoded
instructions. `--no-inline` retains subprograms for measurement; normal
compilation may inline them. Output is ordinary LLVM IR for the existing
idiom passes, component linker, BPF backend and stock admission.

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

Unsupported instructions, live unbound state, external/indirect assembly
branches, architectural stack accesses and unimplemented Linux section
semantics remain compile errors. There is no native fallback or synthetic
KOperation declaration. [STATUS.md](STATUS.md) records the remaining work.

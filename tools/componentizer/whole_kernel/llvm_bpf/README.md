This builds the upstream LLVM 18.1.3 BPF target with the native ABI patch,
against the installed LLVM 18.1 development libraries. It uses the upstream
target's SelectionDAG pipeline, register descriptions and machine emitter.
The kernel register contracts and x86 JIT must support the extended ABI before
loading its output. The whole-image compiler build uses this target by default.

Obtain `llvm/lib/Target/BPF` from
[LLVM 18.1.3](https://github.com/llvm/llvm-project/tree/llvmorg-18.1.3/llvm/lib/Target/BPF),
retaining its directory structure. Apply `native-abi.patch` at the LLVM project
root. Apply `enum-forward.patch` to encode forward enum declarations without sizes
as the empty four-byte enums used by libbpf. Complete enum sizes remain unchanged.
Apply `stack-args.patch` after the native ABI patch to add native stack arguments,
by-value records and hidden result buffers. This second patch emits BTF frame-layout tags;
ordinary global verification supports the integer forms. Native kfunc/callx
stack values and pointer-bearing value contracts remain C4 work. Run the compiler
driver:

```
python3 tools/compiler.py whole-kernel build-native-backend \
  /var/tmp/bpf-codegen PATCHED_LLVM/llvm/lib/Target/BPF /var/tmp/bpf-build 4
```

The target retains LLVM's Apache-2.0-with-LLVM-exception license. Only the BPF
target is rebuilt; the remaining LLVM libraries are unchanged. The executable
links the target and LLVM libraries statically, avoiding duplicate registration
of the stock BPF target's options.

Apply `backend-errors.patch` after `native-sequences.patch` for an explicit
source directory; `auto` applies it in that order. It keeps unimplemented custom
operations and unsupported named-register intrinsics as ordinary LLVM emission
errors, with their original diagnostic. Native x86 stack, frame and reserved
register names use the existing JIT register mapping, including the 32-bit
stack and frame aliases.
Native RBP/EBP uses the existing incoming-frame register alias, separate from
the local-frame register that the JIT can remap for stack alignment.
Residual `llvm.frameaddress` and `llvm.returnaddress` intrinsics use that same
incoming frame. Constant depths walk the original x86 frame chain, and return
addresses load its return slot. Nonzero depths retain the source requirement
for a valid frame chain. The existing source pass still selects a matching
frame KOperation first; no new operation descriptor or runtime helper is added.
The existing producer reports its body-error status, so a caller can retain the
complete native function and continue compiling other functions;
unexpected crashes and input or output failures keep their separate outcomes.

Pass `auto` as the source directory to fetch only the pinned BPF target files,
apply the compiler patches and build against the installed SDK. The source cache and
build output remain in the chosen build directory; an explicit source directory
continues to support an offline build.

`bit-counts.patch` uses LLVM's standard expansion for leading and trailing
zero counts on both legal integer widths. The defined-zero variants return
the operand width at zero; the undefined-zero variants retain their source
precondition. The target routes population count through LLVM's register-only
expansion, avoiding an unsupported constant-pool lookup. These operations use
ordinary BPF arithmetic, without a helper call or a run-time safety check.

`native-varargs.patch` lowers `va_start` for the Linux x86-64 integer-only
source ABI described by the shared source pass. It saves the remaining six
native argument registers and initializes the original SysV argument-list
record, including the overflow area after the named stack arguments. The
existing native stack-argument calling convention carries extra arguments.
Definitions without a live `va_start` need only their fixed prefix. Other
argument-list layouts reach a backend diagnostic. Full variadic BTF prototypes
are retained; their frame layout currently requires trusted preparation.

The BPF register allocator prefers the same physical register for a symbolic
address with one ordinary load use and that load's result. This is a soft
hint: LLVM still decides interference, class membership and reservation,
including 32-bit aliases. The existing x86 JIT can then emit its in-place
RIP-relative load. `--bpf-symbolic-load-hints=false` supplies an option-only
body comparison through the same compiler.

`native-call-clobbers.patch` includes the sixth native argument register in
the implicit definitions of direct and indirect calls. Register allocation
then preserves incoming values that remain in use after a call, including
32-bit aliases. The native x86 ABI places this caller-clobbered value in R9.

`native-word-memory.patch` also describes zero-offset, nonvolatile 32- and
64-bit frame transfers through LLVM's stack-slot callbacks, including their
actual byte widths, so upstream spill optimization can recognize them. Spill
loads/stores carry their actual frame object, size and alignment as machine
memory operands; narrow-slot packing updates that identity with the slot. It
keeps 16-, 32- and 64-bit scalar accesses intact
at unknown alignment. The native x86 ABI can execute those word instructions;
splitting volatile MMIO into byte accesses changes the device operation.
The original IR alignment and the verifier's access checks remain in force.

`native-sequences.patch` transports remaining source x86 inline assembly through
LLVM's x86 MC assembler after BPF register allocation. One BPF pseudo-instruction
references its complete x86 ELF fragment in `.bpf.native`, with operand bindings,
clobbers, goto targets and all emitted sections and relocations. Fixed scratch
operands use carrier registers and ordinary moves. Flag and scratch outputs are
captured on every exit, including taken asm goto edges. Memory operands retain
their selected displacement, including x86's `H` next-word modifier. Unsupported
constraints or assembler forms produce the backend's actual diagnostic.
The x86 `A` register modifier retains the native indirect-operand prefix for
every register family; source indirect calls remain inside the same sequence.
Modifiers keep the native behavior for each operand kind: `c` and `P` leave
registers unchanged, and register-width/family modifiers leave constants in
their ordinary immediate form.
The `V` modifier selects the full 64-bit GPR name without `%`, including when
the source operand has a narrow type, matching the native x86 printer.
For aligned local frames, ordinary LLVM instructions materialize memory
addresses into allocated GPRs before the sequence. Address carriers remain
live through output captures; the existing selector marks their competing
output carriers early-clobber before allocation. Ordinary frames keep their
existing constraints. The JIT still emits the native fragment unchanged.

Native non-GPR clobber names use that same x86 MC register parser. BPF has no
values allocated in those registers, so their bytes need no GPR binding or
synthetic save. Empty architectural clobbers also take the native route;
ordinary empty compiler barriers retain their existing form. Source FPU and
machine-state context obligations remain the same as in native code.

Scalar floating-point and fixed-vector asm operands use packed integer bit
carriers through LLVM's existing split/join hooks. Fixed native registers,
ties, early clobbers and repeated/equivalent inputs retain their constraints.
Wider transfers use ordinary LLVM spill space, with captures on every goto
exit. This changes neither the function-entry ABI nor the native record layout.

Coordinated constraint alternatives select one column for the whole statement,
using the actual immediate ranges and register or memory operands. The scalar `A`, `Q` and
`R` constraints use LLVM register classes for the mapped accumulator choices,
high-byte and legacy x86 registers, so allocation preserves those restrictions
before MC assembly. On x86-64, scalar `A` chooses RAX or RDX; it does not
require a register pair.

The format is [native-sequence.md](../../../../runtime/link/native-sequence.md).
The source driver marks x86 assembly with `bpf.native-asm`. Earlier BPF assembly
keeps its own form, including `bpf.asm` on narrow return-value masks. Empty
compiler barriers need no native bytes; empty architectural-register reads
still bind their source register. Native selection also runs with optimization
disabled. The target links upstream x86 MC libraries and adds no interpreter or
per-site helper. These programs require the existing trusted tier.

The object checks are in `test_native_sequences.py` and
`test_native_sequence_inputs.py`. `native_sequence_kvm.py` compiles one shared C
fixture natively and through this backend, then compares return values, memory,
callee-saved registers and interrupt state in KVM. It also exercises dynamic
jump labels, alternatives, exception recovery and arbitrary shared ELF sections.
Its input adapter preserves every function body and retargets the fixture's
scalar ABI. This is a focused compiler test; MEASURE owns coverage reporting.

X87 stack constraints use the same native sequence, including implicitly
popped/tied inputs, typed aliases and extended results. Non-power-of-two
floating values use padded integer carriers and standard SSA/CFG restoration
on every asm-goto edge. Ordinary BPF-asm carriers share that normalization.
No runtime context helper or function-entry ABI is introduced.

`constant-pools.patch` follows `backend-errors.patch` in the same target build.
With `--aot-pool-namespace=NAME`, the existing BTF emitter describes actual
read-only allocations and emits pool binding tags plus `.BPF.aot.pools` records.
The shared source permission requires address-insignificant immutable constants;
private linkage alone supplies no permission. Untyped machine allocations get
byte arrays of their exact MC extent; existing typed DATASECs are retained.
Distinct ELF allocations receive distinct section names during target section
selection. Relocatable read-only constants remain read-only for libbpf. The
Python native-data linker consumes these records without rewriting BPF or BTF.
Focused object controls and real KVM export plus native/AOT execution are
recorded in [the PoC](../../../../experiments/p-compiler/constant-pool-btf/analysis.md).

Native inline-assembly local addresses follow the BTF native-frame contract,
not only the source object's alignment. The x86 native-entry prologue may use
R12 for ordinary or packed locals too. Materialize their frame-index addresses
into allocated carriers before assembling the fragment; legacy untyped raw
fragments retain their stock frame binding. LLVM liveness keeps memory-address
carriers across hidden output captures without forcing every fixed source
output to be early-clobber. The KILL bookkeeping emits no instructions.

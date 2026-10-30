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

`native-call-clobbers.patch` includes the sixth native argument register in
the implicit definitions of direct and indirect calls. Register allocation
then preserves incoming values that remain in use after a call, including
32-bit aliases. The native x86 ABI places this caller-clobbered value in R9.

`native-word-memory.patch` keeps 16-, 32- and 64-bit scalar accesses intact
at unknown alignment. The native x86 ABI can execute those word instructions;
splitting volatile MMIO into byte accesses changes the device operation.
The original IR alignment and the verifier's access checks remain in force.

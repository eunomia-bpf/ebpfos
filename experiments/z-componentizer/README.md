# Z: pipe componentizer prototype

## Current result

`tools/componentizer/pipe_pass.cpp` is an LLVM new-pass-manager plugin loaded by
normal x86 Kbuild with `KCFLAGS=-fpass-plugin=...`. It reads IR struct types,
pointer address spaces, calls and debug locations from unmodified `fs/pipe.c`.
The Kbuild run under `results/z-componentizer-20261001/` produced 210 owned
GEPs (171 pipe, 36 buffer, three buffer-ops), 89 candidate core-object GEPs,
13 allocation candidates and 38 synchronization candidates. All owned GEPs
still use address space 0. These are IR sites, including inlined header code;
they are not unique source crossings or verified ownership decisions. E2's
exact crossings and proposed transaction families remain the boundary input.

## Codegen route

The selected route is **x86 Kbuild IR retargeted at IR level**. It preserves
the pinned kernel's real x86 configuration and headers while the pass sees the
same types as E2. The unmodified `fs/pipe.c` compiled to LLVM IR with the
saved Kbuild command (`kbuild-ir-command.txt`, `pipe.ll`). Direct BPF target
compilation with x86 Kbuild flags fails on `-mcmodel=kernel`, fentry and stack
protector options (`kbuild-bpf.log`). Removing those options reaches x86
headers and fails their word-size assertion (`kbuild-bpf-filtered.log`). A
diagnostic compile that forces the x86 word-size macro passes that assertion
but fails on x86 inline-assembly constraints such as `=@ccz` and `+a`
(`kbuild-bpf-x86defs.log`). A
plain `llc -march=bpf` on the x86 IR crashes in the BPF assembly printer at
`pipe_lock` (`llc.log`); the IR also contains x86 module and inline assembly.
This route therefore needs a semantic, architecture-independent lowering for
those constructs before BPF codegen. Deleting the assembly or casting native
heap pointers to arena pointers would change behavior, so this prototype does
neither.

## Reproduce and limits

From the repository root, build the plugin with
`sh tools/componentizer/build.sh results/z-componentizer-20261001/componentizer.so`.
The recorded Kbuild command used a separate output tree and
`Z_COMPONENTIZER_DIR=/workspaces/repository/results/z-componentizer-20261001`
with `LLVM=1` and
`KCFLAGS=-fpass-plugin=/workspaces/repository/results/z-componentizer-20261001/componentizer.so`.
The source was an archive of the pinned kernel gitlink prepared by E2;
`kbuild-pipe.log` and `pipe-inventory.tsv` are raw evidence. Compiler:
Ubuntu Clang/LLVM 18.1.3. The plugin can also run on `pipe.ll` using
`opt -load-pass-plugin <plugin.so> -passes=z-componentizer -disable-output`.

No owned object has been moved into arena address space, no E2 crossing has
become a handle import, no loop has been outlined, and no generated BPF object
or KVM verifier admission exists. The full read/write/poll/release oracle is
unmet. E1's reduced handwritten harness remains separate. Arena compat
components provide isolation, not verification.

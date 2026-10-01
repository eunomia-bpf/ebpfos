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
become a handle import, no loop has been outlined, and no KVM verifier
admission exists. The full read/write/poll/release oracle is
unmet. E1's reduced handwritten harness remains separate. Arena compat
components provide isolation, not verification.

## Out-of-tree BPF arch port (next step)

`tools/componentizer/arch/ebpf/compile.py` now compiles the same unmodified
`fs/pipe.c` to **BPF-target LLVM IR**, including the ownership pass. It builds
an overlay from upstream `asm-generic` headers plus the local arch headers,
and generates an `autoconf.h` with six selected settings: 64-bit, SMP,
thread-info-in-task, tiny RCU/SRCU, and HZ=250. This compilation uses the
pinned kernel archive and three generated headers (`bounds.h`, `rq-offsets.h`,
`timeconst.h`) from E2's x86 build. Those three are an explicit portability
dependency; their values have not been regenerated for the BPF arch.

The dependency file names every arch header reached by this translation
unit. The committed [`arch-headers.txt`](arch-headers.txt) records 49 generic
headers and 17 local overrides (311 lines of local headers). The IR passes
`opt -passes=verify`; it contains the same 210 owned and 89 candidate
foreign GEPs as the x86 inventory. `results/z-arch-20261001/` holds the
commands, IR, dependency list, inventory and compiler logs. Ubuntu Clang
18.1.3 with BPF CPU v3 rejects three `memcpy` sites in `pipe_resize_ring`
when compiling the entire translation unit.

The plugin's `Z_COMPONENT_PACKAGE=1` mode now selects the four requested
entries, follows direct calls and referenced global initializers, and asks
LLVM's `ExtractGVPass` to discard the other definitions before BPF codegen.
The same inventory and package passes ran inside normal pinned-kernel x86
Kbuild via `-fpass-plugin`, producing `fs/pipe.o` in
`results/z-kbuild-package-20261001/` (12 definitions under that config).
`compile.py --package --object` emits an eBPF ELF from the unmodified source;
the clean run is `results/z-package-clean-20261001/`. The selected closure
has ten functions and the anonymous buffer-ops table. This is a diagnostic
object, not a loadable component: it has only `.text`, no BPF program entry
section, native pointers in the four entry signatures, and 22 distinct
unresolved external calls in `.rel.text` (including page, mutex, wait, copy,
signal, and task services). The package pass also reports 52 external call
sites and 11 indirect call sites in `pipe-package.tsv`; the latter include
buffer ops, poll, and spinlock calls. Buffer-ops callbacks from other
providers remain an indirect-call boundary. The removed `pipe_resize_ring`
`memcpy` is outside the selected entry closure; its source code is unchanged.

The arch port is a **front-end scaffold**, not a valid component ABI yet.
Its task/pt_regs types are opaque placeholders, and direct core-object
pointers and several declared `ebpfos_arch_*` imports have no L1 handle
lowering or implementation. Spinlock lock/unlock declarations use E1's
`bpf_ebpfos_effect_lock/unlock`, but assigning each lock a stable handle is
still missing. The selected config also changes foreign `file`/`inode`
layouts, so all such accesses must become typed imports before admission.
The generic SMP barrier would have compiled to only a compiler barrier; an
LLVM 18 probe shows `__atomic_thread_fence` cannot be selected for BPF.
`asm/barrier.h` therefore emits an explicit, currently unavailable
`ebpfos_arch_mb` import for each full/read/write barrier. The packaged object
still compiles and exposes that missing L1 primitive rather than silently
weakening ordering.
The full translation-unit IR carries five kernel export module-asm records;
the package pass drops them with the unrelated definitions. These facts are
manual inputs and blockers, not evidence of correct pipe execution.

The pass also emits `pipe-layout.tsv` from LLVM's `DataLayout`. Under the
E2 x86 configuration versus this BPF arch configuration, `pipe_inode_info`
is 144 versus 168 bytes; `pipe_buffer` is 40 in both; core `file` is 160
versus 168 and `inode` 496 versus 528. Raw reports are in
`results/z-layout-{x86,bpf}-20261001/`. The owned pipe needs field-aware
migration rather than a byte copy. Foreign core layouts cannot be used as
an ABI; their field accesses need handles and typed imports.

## Stock-kernel guest diagnostic

`run-kvm.sh` boots the upstream Linux 7.1.8 image with four vCPUs and feeds
the packaged object to libbpf. The real guest run at
`results/z-kvm-20261001T084625Z/guest.log` stopped during object opening:
`failed to find BTF for extern 'free_uid'`, `OPEN_FAIL -2`. The verifier was
not reached. This is the first concrete native service import that needs
lowering, not a verifier rejection or a component load.

## Remaining manual input

- The route must define how its `object_id` maps to migrated arena state.
  The current call frame carries no native pipe pointer or arena offset;
  `alloc_pipe_info` is outside the selected entry closure.
- E2's seven transaction families need implemented typed handle imports for
  core file/inode/task/page state. E1's effect kfuncs cover lock, wait, copy,
  signal and fasync operations, but not `free_uid` or page ownership.
- Buffer-ops and poll indirect targets need a contract and dispatch rule;
  the 11 indirect IR calls cannot be assumed to use anonymous pipe callbacks.
- `bounds.h`, `rq-offsets.h`, and `timeconst.h` need BPF-arch generation.
  Borrowed x86 values and opaque core task types cannot define a loadable ABI.

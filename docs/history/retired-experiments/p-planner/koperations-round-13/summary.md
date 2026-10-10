# KOperation whole-tree round 13

The exact `movq %gs:${1:a}, $0` current-task form (183 inventory sites in
66 candidate classes) now lowers to a KOperation. Its vanilla eBPF proof
calls the stock `get_current_task_btf` helper, whose normal verifier path
returns a trusted `task_struct *`. The generic proof validator admits only
this read-only helper call; other calls and exits remain prohibited. The
bound native x86 emit is `movq %gs:current_task,%rax`. The IR pass checks
that the original asm operand is the `current_task` symbol.

Kernel `87dbe0a52` was pushed before the parent gitlink. The 4-vCPU KVM
probe at `results/p-kop-20261001/round-19-current-task/` found target BTF
ID 64516 and `task_struct.pid` offset 1520. The stock verifier accepted the
proof; the JIT contained the bound `%gs` load once; the program read the PID
through the returned typed pointer and matched the stock current-PID helper.
Earlier atomic, bit, barrier, trailing-zero and load32 probes passed in the
same guest. Its image SHA-256 is
`4cafda8824170c3df82a157087f1cebe8589e70af636f241b7792df87be9609b`.
The guest reported `7.1.8-00187-g793fe1a8db79-dirty`; the image was built
from a shared checkout with concurrent uncommitted kernel work, so this is
execution evidence and not a clean-source reproducibility claim.

Clang/LLVM 18.1.3 compiled all **33 ready forms** to BPF ELF in
`results/p-kop-20261001/compiler-smoke-round13/`. On the fixed 139
candidates, **34/139 reach BPF codegen, 0/139 reach the guest verifier,
0/139 take over**. The five gains are `autofs_dir_operations` and four
`fs/proc/base.c` classes; no previous ELF was lost. All 34 objects were
attempted in the real guest at
`results/p-kop-20261001/whole-tree-round-13-kvm/`. Loader stops are 30
missing external BTF, two unsupported extern sections, one missing program
type, and one no-program object. Four new objects stop at missing external
BTF; the new autofs object has an unsupported extern section. No class
differential test ran. Arena compat isolation is not verification.

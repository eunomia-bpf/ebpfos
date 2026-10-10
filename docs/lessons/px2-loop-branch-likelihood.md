# Retained likelihood weights did not change this BPF loop

[Prototype](../../experiments/proto/loop-branch-likelihood/README.md), raw
`results/proto-loop-branch-likelihood-20261010/`, LLVM 18.1.3/O2/BPF v3 and
stock Linux 7.1.8 #10 in one-vCPU KVM. Twelve small programs, no product
compiler change or WK admission credit.

No hint, likely continuation and unlikely continuation of an explicitly
bounded countdown produced identical caller bytes before relocation and
callee bytes within every mask/linkage combination. Static/global callee
pairs also matched; loaded callee bytes equaled emitted. Each program kept
71 BPF slots, a nine-slot callee and 372 JIT bytes, including the conditional
zero exit and unconditional backedge. All loaded and matched 49,152 native
cases in KVM. Verification statistics were identical across hints:
ascending static 509 processed instructions, 24 total/20 peak states,
maximum five states/instruction; descending static 480, 20/17, maximum four;
globals 442, 14/14, maximum four. All six named globals verified independently.

The hints had not disappeared from optimized IR: likely-continuation
branch weights were `(1,127)` at entry and `(127,255873)` inside the loop;
unlikely weights were `(1999,1)` and `(1,0)`. These zero-count branch tests
take the true successor to exit and false successor to enter/continue.
Each unlikely fixture matched 2,992 cases with count greater than one.
The zero-weight continuation remained in the emitted and executed operation.

Branch weights describe predicted frequency, not impossible source paths.
They cannot establish termination bounds or authorize dropping a loop edge.
Conversely, source hints and retained metadata alone do not establish a
code-layout or verification improvement. This is a negative control for
these loop forms and this toolchain, not a claim about all uses of branch
likelihood. No timing improvement or general equivalence proof is claimed.

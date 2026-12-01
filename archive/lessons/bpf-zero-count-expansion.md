# BPF zero counts need register-only expansion

The completed W4 diagnostics contain both unimplemented custom zero-count
operations and unselected 32-bit count nodes. LLVM BPF 18.1.3 marks the
64-bit operations custom without implementing their lowering. Switching the
counts directly to generic expansion exposes a second failure: the generic
trailing-zero expansion selects a De Bruijn constant-pool table when population
count is also marked for expansion. BPF cannot materialize that constant-pool
address. The failed attempts remain in the [workstream CSV](../../experiments/p-compiler/results.csv)
and `results/p-c5/bit-count-host-v1.log`.

The target now expands leading and trailing zero counts at both legal integer
widths. It routes population count through a custom-lowering entry that calls
LLVM's existing arithmetic expansion. This lets the generic trailing-zero
expander use population count without selecting its table. The arithmetic
and the choice of expansion come from the pinned
[upstream lowering](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/CodeGen/SelectionDAG/TargetLowering.cpp).
The production automatic build applies
[bit-counts.patch](../../tools/componentizer/whole_kernel/llvm_bpf/bit-counts.patch).
No helper, private table or run-time safety check is added.

Defined-zero operations return the operand width at zero. Undefined-zero
operations keep their source precondition; their native differential cases
receive nonzero operands. Include direct population counts when validating
this lowering, since its legalization route changes too. The actual KVM test
compares separately compiled native C with both BPF CPU modes over zero,
all-ones, single-bit, one-cleared-bit and random inputs. The global members
verify independently under ordinary scalar prototypes. These are focused
execution results; the whole-image admission gain remains unmeasured in the
[configuration](../../experiments/p-compiler/c5/bit-count-config.json).

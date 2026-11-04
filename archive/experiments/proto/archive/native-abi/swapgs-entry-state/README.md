# Kernel privilege does not identify the active GS base

Question added after the requested sequence: is CPL 0 sufficient to type a
GS-based entry access as belonging to the current kernel CPU?

Setup: a minimal one-vCPU ring-0 KVM guest, compiled by Clang 18, has two mapped
self-pointer slots. GS_BASE starts at 0x30000 and KERNEL_GS_BASE is set to
0x60000. The guest executes native SWAPGS instructions and reads `gs:0`.
Privilege stays CPL 0 throughout. This is a machine-state control; it injects
no actual interrupt or NMI and runs no BPF verifier.

Result: **64 swaps, zero mismatches**. At the same privilege, the first swap
read 393216, the second 196608, alternating thereafter; the original base was
restored. Nine 20,000-pair warm timing batches measured a median **48.807
virtual TSC ticks per pair**, minimum 47.163 and maximum 380.697. Each pair
preserves its starting state. These are VM timing observations, not core
cycles or product JIT costs.

What it teaches: SWAPGS toggles machine state even when privilege does not
change. “Kernel mode” alone cannot identify the active GS owner. An extra
entry-side swap can select the other, still mapped base: bounds may remain
valid while ownership is wrong. The entry contract needs active GS state,
including interrupted entry sequences, rather than inferring it solely from
CPL. Actual NMI nesting and user-to-kernel entry remain untested here.

Raw: `results/px3-swapgs-20261010-01/` (`instruction.log.gz`, compiler and
disassembly in `build.log.gz`, `commands.json`, `summary.json`). Uses the
minimal KVM host from the first prototype; no Linux image or canonical input
is copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/swapgs-entry-state/run.py --out
results/px3-swapgs-<unique-run>`.

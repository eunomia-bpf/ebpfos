# Source direction-flag analysis, 2026-10-07

The compiler can now bind the original `preempt_schedule_thunk` from the
two selected source callers, `get_task_cred` and `bpf_rcu_read_unlock`.
Its balanced register saves and restores lower to an ordinary call to
the actual `preempt_schedule` C body and a return of the incoming stack
register. The previous direction-flag failure is removed for these callers.
**This is a compiler prerequisite; the RCU read-side pilot is incomplete.**

The compiler fixture passes stock admission and **2,048 paired four-vCPU
KVM comparisons**, with zero return or forty-word state differences.
It adds no Linux function coverage. Confirmed lane totals remain **25
accepted/running functions, eight traced, 44,096 paired cases**. The
adjusted-view offset fix is complete. Neither the requested read-side nor
user-memory transfer pilot has whole-closure admission or execution.

## Compiler change

The [x86-64 C ABI](https://gitlab.com/x86-psABIs/x86-64-ABI/-/raw/master/x86-64-ABI/low-level-sys-info.tex)
requires a clear direction flag at C entry and return. The compiler starts
with that fact for ordinary source C functions, then follows actual inline
instructions through their control-flow graph. `std` sets the flag, `cld`
clears it, and decoded arithmetic instructions preserve it. Conflicting
paths, unsupported flag writes, partially decoded assembly, asm-local
branches and custom or naked entry conventions leave the flag unknown.
Loops reach a fixed point. Unreachable blocks do not supply facts.

LLVM's implicit `dirflag` clobber alone is not a decoded flag write;
[Clang adds it to inline assembly generally](https://reviews.llvm.org/D57641).
Operand constraints provide register or address syntax only for instruction
decoding. They supply no pointer, CPU, memory-region or lifetime contract.
A C call preserves an already-clear fact; it does not repair an incoming
set or unknown flag. Generated register-ABI assembly functions remain
distinct from source C prototypes and cannot supply that C-call contract.

Only an entire, unprefixed direct-call statement can be rebound to the
compiled assembly function. An entry fact cannot stand in for instructions
before a call within a larger statement. Every observed caller must agree;
the compiler retains unknown callers and rejects the thunk when they do not.
The verifier and its limits are unchanged.

## Original RCU source

The selected two source callers establish clear DF at their single thunk
calls after the existing section interpreter runs. The actual 37-byte
assembly thunk is decoded from the canonical symbol-bearing ELF. Its
source-supplied `preempt_schedule` dependency stays live. The output passes
LLVM verification; it is not submitted as a complete RCU BPF program.

Whole-source dependency selection adds only that machine body to the original
module, preserving every original C definition and internal symbol binding.
It now discovers the thunk and stops at the actual failure:

```text
LLVM ERROR: external storage dependency: __top_init_kernel_stack
```

An earlier diagnostic linked the caller projection back, which changed
references to internal C definitions into external declarations and falsely
reported `preempt_schedule_common` missing. That attempt is retained and
excluded. Isolating the thunk before linking fixes the diagnostic.
The all-source caller control also remains rejected: 170 of 1,263 sites
establish clear state and 1,093 remain unknown. Neither result permits
dropping source paths.

Current-CPU storage, scheduler execution, stack/context construction and
source RCU lifetime protection remain open. The smaller SRCU pair still
requires its genuine per-CPU owner and execution context. User transfers
still require access state, real fault/fixup behavior and their copy
alternatives. No private fixture state discharges those obligations.

## Verification and reproduction

Twenty-eight compiler controls cover C entry, explicit set/clear operations,
unknown flag writes, C calls, generated register ABIs, custom and naked
entry conventions, register intrinsics, metadata, partial parsing,
asm-local branches, multi-instruction calls, CFG joins, loops, unreachable
blocks and disagreeing callers. All pass. The previous compiler rejects
the positive C-entry control with the unbound direction-flag failure.
The saved-register regression passes 100,000 host comparisons with zero
differences and thirteen failed ABI/state controls. Twelve existing
file-assembly tests pass. Host checks are compiler diagnostics.

The KVM fixture retains all six bodies: driver, source C inline caller,
source reset export, counter update and two assembly wrappers. Inputs are
built with its own reset export. The separate native guest runs the original
assembly and C. Its inline caller has a real frame and correctly aligned
native call stack, retained in the disassembly. Stock admission processes
**103 instructions at the unchanged 1,000,000 limit**, with five total/peak
states and six JIT subprograms (641 bytes). All 2,048 paired returns and
full forty-word states agree.

```sh
clang++-18 tools/componentizer/plan/asm_file_lift.cpp \
  -o .build/v-rcu-df-final/lift \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object mc mcdisassembler x86 support transformutils analysis \
    debuginfodwarf --system-libs) -std=c++17 -O2
python3 tools/componentizer/plan/test_asm_direction_flag.py \
  --lifter .build/v-rcu-df-final/lift \
  --out results/v-rcu-df-20261007/verified-cfg-controls
python3 experiments/v-verifier/run-assembly-calls.py --source-df-caller \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lifter .build/v-rcu-df-final/lift \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-df-calls-kvm-verified-20261007 \
  --build .build/v-df-calls-kvm-verified
python3 experiments/v-verifier/run-rcu-thunk.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --lifter .build/v-rcu-df-final/lift \
  --sections-plugin .build/v-rcu-machinedeps/sections.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-rcu-df-source-verified-20261007
```

LLVM 18.1.3; source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`;
source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Execution image SHA256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`; verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Final compiler SHA256 `dfe83f36d514cd0b4b31ebb94dd934e64782a6b499b0c14cde2a8b3976a10b73`;
fixture object SHA256 `b3060c082e3e3c7b816ab5124d050d85ec030805f506da1e5659c192c4a33f51`.
Raw output retains source/compiler snapshots, all failures, commands, objects,
guest logs and the full stock-verifier log under `results/`.
All seven attempt archives have every payload read back and compared in
`results/v-rcu-df-archive-readback-20261007.json`. Final verification archives:

| Archive under `results/` | SHA256 | Files |
| --- | --- | ---: |
| `v-rcu-df-20261007.tar.gz` | `3ed8848fde23f1685fd165e2f9e39c2f43d2e207296e8fcf5adcc5e9b8b9fb68` | 1,559 |
| `v-rcu-df-source-verified-20261007.tar.gz` | `eaa07be33c40ad2f9120d4422385f1b6cb1b5b9d7003e0ae63f8f4e770e61625` | 45 |
| `v-df-calls-kvm-verified-20261007.tar.gz` | `c22d53c3f2b27a221338659c4fa8316bcf7ee1f8e59bd5e96aa847cc1bf39d4d` | 40 |

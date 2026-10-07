# Nested assembly calls retained, 2026-10-07

The file-assembly compiler now lowers a direct x86 call when the linked
source supplies a nonvariadic, nullary, void C prototype. It keeps the real
callee as an ordinary LLVM call. The original RCU scheduling thunk reaches
the direction-flag binding failure instead of the previous blanket nested-call
rejection. **The RCU read-side closure remains incomplete.**

The compiler fixture passes **100,000 native host comparisons** and
**2,048 paired four-vCPU KVM comparisons**, with zero differences. The KVM
oracle executes the original assembly and C in a separate native guest;
the eBPF guest executes their compiler output. This fixture is not Linux
RCU code and adds no configured Linux function or pilot coverage. Confirmed
lane totals remain **25 accepted/running functions, eight traced, 44,096
paired cases**. The offset-bound fix is complete; the requested RCU
read-side and user-memory transfer pilots remain unfinished.

## Compiler behavior

LLVM MC identifies `CALL64pcrel32`. ELF relocations identify the entry only
when their addend and instruction-end bias resolve to that entry, rather
than a byte offset inside it. The source module must supply the C prototype;
the compiler does not manufacture one from the symbol's spelling. Arguments,
results, custom calling conventions, indirect transfers and missing
prototypes remain unsupported by this lowering. Existing tail-transfer
selection is unchanged.

A nested call retains memory, scheduling and other effects in the original
callee. SysV caller-saved general registers, arithmetic flags and SIMD lanes
become frozen unknown values. Source instructions or stack restores must
define every subsequently observed value; live unknowns stop compilation
before LLVM optimization can choose their value. Callee-saved registers and
the abstract save stack remain. Direction-flag state must be clear at a C
call or return. There is no native call import, body replacement, verifier
change, budget increase or post-codegen bytecode rewrite.

## Original RCU retry

The frozen canonical image contains the original 37-byte
`preempt_schedule_thunk`: register saves, a call to `preempt_schedule`, restores
and return. Its configured LLVM module supplies the actual nullary void
`preempt_schedule` body. The tool observes the thunk's fixed-register ABI
from the two original inline callers. Their only input/output is RSP; their
direction-flag state is not bound. The actual retry preserves this failure:

```text
C ABI call or return requires a clear direction flag
```

The tool emits no successful thunk body. This is a compiler diagnostic, not
an admitted RCU closure or a scheduling test. A complete binding must preserve
the source ABI and its execution-context requirements, then include the real
scheduler closure. Current-CPU storage, protection, lifetime and owner
construction remain required. The smaller SRCU pair still needs genuine
current-CPU storage and domain construction. User transfers still retain
their copy alternatives, access state and fault/fixup obligations.

The symbol-bearing canonical `vmlinux` has changed since its original
manifest. For this retry its entire executable `.text` is byte-identical to
the ELF extracted from the frozen boot image: SHA256
`c200c48da8721cb7d600cbcb6a97bdba29fd0e76c1f8328ee9c64d57cc404f71`.
The source header and thunk macro are retained from source
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`. No changed image is substituted
for the frozen source identity.

## Verification

The host test lifts saved-register wrappers around a real C counter update,
compares full-width return values and counter effects with original assembly,
and exercises twelve failed controls: live caller-saved scalar, flag and SIMD
state, uncleared DF, offset and indirect calls, absent prototype, argument,
result, variadic, custom and nonreturning ABIs. The previous compiler fails
both positive wrappers with `call requires a linked register ABI`. All
eleven existing file-assembly tests pass with the new compiler.

The KVM fixture uses its own `call_reset` export to construct the counter.
Two input groups exercise different call orders, saved-register round trips,
full-width seeds and complements, and successive counter updates. The entire
five-body closure is retained: driver, reset, update and two assembly wrappers.
The unchanged stock verifier admits it with **99 processed instructions at
the 1,000,000 limit**, five total/peak states and five JIT subprograms. All
2,048 returns and forty-word states match the separate native guest.
These are compiler-fixture checks, not RCU protection or concurrency evidence.

## Reproduction and raw output

```sh
clang++-18 tools/componentizer/plan/asm_file_lift.cpp \
  -o .build/v-asm-calls/lift \
  $(llvm-config-18 --cxxflags --ldflags --libs core irreader bitwriter \
    object mc mcdisassembler x86 support transformutils analysis \
    debuginfodwarf --system-libs) -std=c++17 -O2
python3 tools/componentizer/plan/test_asm_calls.py \
  --lifter .build/v-asm-calls/lift \
  --out results/v-asm-calls-20261007/final-unit
python3 experiments/v-verifier/run-assembly-calls.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --lifter .build/v-asm-calls/lift \
  --abi-plugin .build/v-rcu-ordered-count-machinedeps/abi_debug.so \
  --closure-tool .build/v-assembly-closure/closure-tool \
  --out results/v-asm-calls-kvm-20261007 --build .build/v-asm-calls-kvm
```

LLVM 18.1.3. Execution image SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
Linux `7.1.8-00303-g48cdc9785170`. Verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Fixture object SHA256
`75ba99ecd8fdf904648d9f292aa82743fcbb2e19a753c83f245d2c5d182f0cca`.
Raw directories retain commands, source/compiler snapshots, actual failed
attempts, native and BPF objects, complete guest logs and the stock log.
Archive hashes and payload readback are in
`results/v-asm-calls-archive-readback-20261007.json`.

| Archive under `results/` | SHA256 | Files |
| --- | --- | ---: |
| `v-asm-calls-20261007.tar.gz` | `8cf85a4dea608e0e009bd9f26e0b6515d99289b78abde9fc8e908f1f27c17da2` | 453 |
| `v-asm-calls-kvm-20261007.tar.gz` | `f779a06b3019e13782ad40c8ff1c62dcf5a6b7dc7080fbffa89d62a7b2c9a5ac` | 43 |

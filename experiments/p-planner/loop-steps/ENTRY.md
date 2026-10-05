# Retry steps through the real-argument entry (2026-10-05)

Historical integration: `bf36c005` removed this Python generator. The active
C++ loop pass and fixed C test entries are described in [CPP.md](CPP.md).

`tools/componentizer/function_route/entry.py --loop-plugin loop-steps.so`
now runs `p-loop-steps` after argument binding/import lowering and before
source inlining. Inlining carries entry pointer facts into the retry body.
The generated entry rebinds the same direct arguments on each L1 invocation;
the root resumes its saved PHIs instead of rerunning its prelude.

The option currently accepts void roots with direct, in-place arguments.
It rejects output-buffer and field-staging contracts: recreating stack-backed
output storage on resume loses updates. Unsupported loop CFGs remain
unchanged and must pass ordinary stock verification. Use an image containing
the function-step services; the pinned census image predates those services.

## Checks

- Native differential: **1,000 generated-entry cases**, plus the existing
  **2,000 direct-body cases**. Full memory, canaries, one-time prelude and
  checkpoint counts agree with the original, including 63/64/65 and
  128/129-iteration boundaries.
- Real four-vCPU KVM: the generated-entry 129-iteration fixture completed
  **153 entries / 51 logical calls**, final counter 128. L1 holds the same
  invocation lease across all three steps.
- On the same image, the canonical `set_dumpable` source body behind the
  generated entry fails unchanged with `infinite loop detected at insn 36`;
  the stepped form is admitted and completes **91 logical calls**, with the
  private flags word equal to 1 and all other words unchanged.
- The production CLI emits a `set_dumpable` BPF object; a copy-in contract
  fails before object generation. The production object's native typed
  accessor is not exercised by the private-memory fixture.

Raw output: `results/p-loop-entry-20261005/{control,steps,resume,compiler}/`.
The native comparisons are in `compiler/differential.log`; production compile
and copy-in rejection are in `compiler/{production,copyin-rejection}.log`.
LLVM/Clang 18.1.3; reused Linux 7.1.8 image SHA-256
`fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
This is the prior mechanism image (LTO disabled, concurrent V pointer-tag
additions), with no new kernel build or verifier change.

Replay the KVM checks with `run-kvm.py IMAGE OUT SOURCE.bc entry [control]`,
or `run-kvm.py IMAGE OUT - entry` for the 129-iteration fixture. The source is
the prior `.build/p-loop-steps/source-optimized.bc`, derived from the pinned
linked IR. No large source IR or kernel image was copied into results.

## Count movement

The source-body pair remains **1 compiled / 0→1 admitted / +0 composed**.
Compared with the previous handcrafted checkpoint fixture, this entry
integration adds **+0 compiled / +0 admitted / +0 composed**. Its private
map memory does not establish writable access to a live native `mm_struct`,
and routing the fixture through PELT does not compose native `set_dumpable`.

Latest accumulated pinned cut, cited from M2 STATUS: **892 compiled / 222
actual program admissions** (115 source-bearing, 107 probes) / **28 composed**.
This step does not rerun or alter that selection: **+0 / +0 / +0**. The
separate route-image oracle is
`results/m2-composed-address-entry-20261005/oracle/` (26 exercised, matching
BusyBox output). Next: a matching typed writable entry for the source root,
then scalar state across multiple loop blocks and non-void exits.

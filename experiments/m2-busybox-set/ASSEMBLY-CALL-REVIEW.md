# Nested assembly calls: fixture and original scheduling dependency

## Measurement

Configured coverage remains **85/21,462 functions (0.3960%)**, scoped to
checked private-fixture caller contexts. The configured ledger remains
46 selections/75,840 paired cases/zero differences. Complete subsystem
admissions, concurrent switches and two-view KVM tests remain zero.

This review of V commit `a5856e48` separates two measured selections:

| Selection | First outcome | Configured admission credit |
| --- | --- | ---: |
| Artificial saved-register C-call fixture | Five linked bodies admitted by the canonical stock verifier; 2,048 separate native/BPF guest pairs match | 0 |
| Original `preempt_schedule_thunk` dependency | LLVM MC lifting refuses the unbound C ABI direction-flag state, exit 3 | 0 |

The thunk retry brings historical compiler selections to ten: five MC,
three BPF code-generation and two source-write-declaration failures.
The 23 historical fixture load controls are unchanged. A compiler refusal
does not count as a verifier rejection. The fixture pairs are recorded
separately in [compiler-fixture-diagnostics.json](compiler-fixture-diagnostics.json).
The original dependency attempt is in
[closure-compilation-attempts.json](closure-compilation-attempts.json).

## Reproduced fixture and admission

Rebuilding the committed C++ MC lifter and ABI-debug pass, assembling the
original fixture and recompiling its C driver/effect bodies reproduces
`calls.o`, `effect.bc`, linked `source.bc`, lifted IR, final IR and BPF object
byte-for-byte. The archived C/assembly files and relevant archived C++
sources match `a5856e48`. Read-only C++ graph output has five definitions:

```text
assembly_call_driver -> call_reset, saved_call, saved_stack_call
saved_call          -> call_effect
saved_stack_call    -> call_effect
call_reset          -> leaf
call_effect         -> leaf
```

Both assembly wrappers save registers, call the actual compiled
`call_effect` body and restore registers. The effect increments the
source private counter. The final graph has no external source callee;
fresh stock load reports all five actual FUNC bodies in the same program.
No fixture body is a configured Linux function.

Canonical four-vCPU KVM loads the exact object
`75ba99ecd8fdf904648d9f292aa82743fcbb2e19a753c83f245d2c5d182f0cca`.
The unchanged stock verifier processes **99 instructions**, limit
1,000,000, max/total/peak states **0/5/5**. The canonical image hash is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.

V's native and BPF executions use separate four-vCPU KVM guests, Linux
`7.1.8-00303-g48cdc9785170`, image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Recorded stock verifier source SHA is
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`;
libbpf archive SHA is
`cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
This review repeats canonical admission and reviews the recorded execution
guests; it does not claim a fresh pair of execution guests.

For each arm `a=0,1` and seed `s=0..1023`, let
`v = (0x9e3779b97f4a7c15*s) XOR 0xfedcba9876543210`, with unsigned
64-bit wraparound. The independent expected forty-word state is:

```text
v, v, v+a+1, v+a+2, ~v, v+a+3, followed by 34 zero words
```

Both returns equal `s`. All **81,920 reported state words per guest** and
2,048 returns agree, covering 7,168 source effect calls and 2,048 resets.
Controls reject an incomplete case bank and identical but incorrect guest
states. This is sequential private-counter/register evidence; it supplies
no concurrent shared-state, wait, lifetime, RCU or switching proof.

## Original source scheduling dependency stays open

The original 37-byte `preempt_schedule_thunk` saves registers, calls
`preempt_schedule` and restores them. The new MC lowering represents a
supported direct nullary void C call as an ordinary LLVM call with its
real callee retained. Live caller-saved registers/flags must be redefined
or restored; callee-saved state is carried through the modeled stack.

The actual inline-assembly entry bindings in the canonical IR supply RSP
without establishing clear DF. Rebuilt committed lifting reproduces:

```text
preempt_schedule_thunk:
  C ABI call or return requires a clear direction flag
  lifted=false, rebound_single_call_sites=0
compiler exit status: 3
```

The current ELF's `.text` equals the producer's saved canonical-image
text: 6,064,976 bytes, SHA
`c200c48da8721cb7d600cbcb6a97bdba29fd0e76c1f8328ee9c64d57cc404f71`.
That comparison establishes executable text for this retry only. The
persistent ELF remains different from the original matching pin, so this
review does not recount its denominator or claim matching ELF/BTF inputs.

The source `preempt_schedule` body, current-CPU preemption storage,
interrupt/call context, scheduling/wait progress, construction and
ownership/lifetime obligations remain in the complete closure. The
fixture counter establishes no source scheduler behavior. No source call
or exceptional effect is discarded. There is no RCU admission or user
transfer admission from this retry.

## Switching consequences and raw evidence

The switching protocol still requires compiled quiescent-state detection,
admission of its whole scheduler/runtime closure, typed publication and
actual frame/callback/producer drain. The formal model's 34 conditional
UNSAT queries and 23 SAT missing-premise controls remain unchanged.
See [switching design](../../docs/idioms/component-switching.md) and
[formal argument](../../docs/idioms/switching-preservation.md).

Raw review: `results/m2-assembly-calls-review-20261007.tar.gz`, with compiler
commands and snapshots, byte comparisons, numerical review, fresh canonical
guest output, actual verifier log and original-thunk refusal. Original
fixture execution archive: `results/v-asm-calls-kvm-20261007.tar.gz`, SHA
`f779a06b3019e13782ad40c8ff1c62dcf5a6b7dc7080fbffa89d62a7b2c9a5ac`.
Whole canonical IR, ELF and images stay outside the review directory.
Removed product Python generators remain absent (0/82 restored).

After unpacking the review archive:

```sh
python3 experiments/m2-busybox-set/review-assembly-calls.py \
  --raw results/m2-assembly-calls-review-20261007
python3 -m unittest discover -s experiments/m2-busybox-set \
  -p test_assembly_call_review.py
```

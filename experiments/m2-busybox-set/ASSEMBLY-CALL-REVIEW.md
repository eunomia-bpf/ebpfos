# Nested assembly calls: fixture and original scheduling dependency

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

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

Rebuilding the committed C++ MC lifter and ABI-debug pass, assembling the
original fixture and recompiling its C driver/effect bodies reproduces
`calls.o`, `effect.bc`, linked `source.bc`, lifted IR, final IR and BPF object
byte-for-byte. The archived C/assembly files and relevant archived C++
sources match `a5856e48`. Read-only C++ graph output has five definitions:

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

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded evidence: [M2 run analysis and key data](../../archive/history/data/m2-assembly-calls-review-20261007.tar.gz.md) (raw removed after publication), [results/v-asm-calls-kvm-20261007.tar.gz](../../results/v-asm-calls-kvm-20261007.tar.gz), historical run `results/m2-assembly-calls-review-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#assembly-call-review).

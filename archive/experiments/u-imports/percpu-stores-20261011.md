# Immediate GS field stores

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Decoded immediate GS MOV, 8/16/32/64 bits; original symbol, exact source field authority, existing destination/value checks | WK pending. Untouched canonical `rcu_momentary_eqs` emits; real callees remain required. | 1,024/1,024 separate native/BPF record pairs on four CPUs; returns, signed imm32→64, neighbors and guards match. |

Kernel **10cd39cd2** is pushed before the gitlink. The instruction proof uses
stock `this_cpu_ptr` plus the identical field store; the JIT emits one GS MOV
and a register-only MOV for its scalar return ABI. No split memory effect,
layout change, limit change or safety annotation (**0**). Immediate pointer
poison rejects; NULL stores retain nullable reloads. Scalar symbols remain
read-only; register stores, RMW/cmpxchg and dynamic/remote producers remain open.

Raw: `results/u-percpu-stores-20261011/`, compressed, including failed attempts.
Final `final-fields/` KVM: **5 admits / 10 required rejects**;
[every verifier message](percpu-stores-20261011-verdicts.csv),
[differential](percpu-stores-20261011-differential.csv),
[compiler](percpu-stores-20261011-compile.csv),
[host controls](percpu-stores-20261011-host.csv),
[attempts](percpu-stores-20261011-attempts.csv),
[identities](percpu-stores-20261011-identity.csv),
[actual JIT widths](percpu-stores-20261011-jit.csv).
Clang/LLVM 18.1.3, pahole 1.31; canonical config, kernel base 600dcfda3 plus
this product patch and a private per-CPU storage fixture excluded from the
gitlink. The original instruction-family source runs natively with Linux GS
selection over a private record in a separate canonical guest. The compiler
pipeline retains an independent global with its actual BTF contract, original
Linux per-CPU storage and compiler-derived field table. The caller uses the
existing call frame and stack; no BTF fallback or static-subprogram substitute.
This finite valid-record control establishes neither live RCU effects,
migration/switching correctness nor full canonical closure admission. WK alone
runs the whole image; its latest comparable completed round reports zero losses.

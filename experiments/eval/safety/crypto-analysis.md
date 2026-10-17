# Completed crypto controls preserve data and reject the faulty body

Two corrected KVM boots complete 90 cases, 180 fork/COW checks, 270 expected
access faults and 90 tampered-ciphertext refusals. All 30 protected allocations
are freed, leaving zero selected user-page mappings/locked bytes. Each mode
retains its state address and counters 4,608/9,216/13,824 across the three
payload sizes. These are bounded application/data checks, not cryptographic
security or arbitrary-state recovery proofs. [Checks](crypto-checks.csv),
[release](crypto-release.csv), [access](crypto-access.csv).

The compiled control admits 678 healthy bodies. One cold and six active loads
of the same faulty scalar-memory body reject; the active loads return
EACCES(-13), preserve selected entries/state and precede successful fresh
crypto commands. No faulty replacement executes. [Admissions](crypto-admissions.csv),
[active refusals](crypto-refusals.csv).

An earlier native guest fails: the client initializes state before calling
sodium_munlock, whose API clears that allocation. Two crypto fixed jobs and
the concurrent client return 11; controller errors are three. The repair
checks the API's zeroing first, then initializes key/nonce/counter. Both
corrected controls pass; retain the failed source/binary/raw output. This is
a client setup error, not a verifier or kernel failure. [Diagnostic](crypto-diagnostic.csv).

Linux 7.1.8 build 6, four vCPUs/2 GiB, retained context8459 image SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
TSC readbacks agree at both ends; cross-CPU clock agreement is unproved.
EV39's controller/manager and 339 source/authority pairs are reused. The
controller uses Clang/LLVM 18.1.3; the new C client GCC 13.3.0, the host-built
observer Clang 18.1.3/BPF v3, earlier complete-C bodies BPF v4. Reused libsodium
1.0.18-1ubuntu0.24.04.1 has an unknown prebuilt compiler. Healthy verifier
logs use level 1; negative controls level 2. The inherited 2,048-subprogram
ceiling differs from upstream 256; EV changes no verifier semantics or
budget, kernel, JIT, runtime or authority. Other code remains native under
the declared boundary.

Raw EV snapshot: `results/ev-eval-20261017-42/ev-handoff/`; initial failed guest: `results/ev-eval-20261017-42/diagnostic-unlock-order/`. WK owns subsequent results under `primary/`. This snapshot contains only two corrected KVM controls.

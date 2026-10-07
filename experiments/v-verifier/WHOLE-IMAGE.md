# Whole-image type rules

| Rule | Functions newly admitted in WK | Representative differential test |
|---|---|---|
| Full x86 barriers to system SC fences; late BPF exchange uses one initialized four-byte word per function (374 barriers in 223 functions) | Pending full-run comparison | Original `rcu_segcblist_init` / `rcu_segcblist_add_len`: 2,048 paired KVM cases, zero return or forty-word state differences |
| Give global BPF exports default ELF visibility so libbpf retains independent argument checking | Pending full-run comparison; interrupted-prefix diagnostic: **+545 / 4,634**, zero losses | Original core `siginfo_layout`: **4,096** paired cases in separate four-vCPU KVM boots, **zero differences**, eleven layout results |

The visibility diagnostic uses WK's interrupted `20261007T222323Z` emitted
units, core first. Its largest type rejection group was scalar pointer access
(103 functions, ten core). Hidden exports became static in libbpf. All 4,634
executable and call-relocation sections remain identical after the compiler
fix. Native visibility and local helper linkage stay intact; read-only
pointer writes still reject. Core gains: `siginfo_layout`,
`nbcon_kthreads_wake`, `rcu_exp_jiffies_till_stall_check`,
`ring_buffer_iter_empty`. **No whole-image increase is credited yet.**

Raw: `results/v-whole-fences-20261007.tar.gz` and
`results/v-wk-type-diagnosis-20261007.tar.gz` (visibility comparison:
`visibility-comparison.json.gz`; differential: `scalar-differential/comparison.json.gz`).
Canonical stock admission image: `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Separate native/BPF execution image: `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`
(the canonical image's syscall test execution previously returned `-524`).
The reusable C++ scalar driver copies the actual source body and constant
storage and supplies no callee implementations. Canonical IR/BTF/images
are referenced in place. Verifier rules and limits are unchanged.

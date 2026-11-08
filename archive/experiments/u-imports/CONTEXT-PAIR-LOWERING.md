# Typed native context-pair lowering (2026-10-05)

The C++ `u-context-pairs` pass reads pairs generated from matching-image BTF
and the cut manifest. For a single dominating acquire with the same pointer
operand as its releases, it calls the generated acquire kfunc, carries its
typed return token to each release, and leaves path pairing to the stock
verifier. Ambiguous acquires remain native imports. The generated definitions
and `KF_ACQUIRE`/`KF_RELEASE` IDs enter the kernel's existing TRACING kfunc
set; no verifier rule or limit changed.

Host evidence: Clang 18.1.3 produced an IR fixture with one matched pair and
one ambiguous double acquire. The LLVM pass, `verify`, and BPF `llc` passed.
The matched call sites use the acquire token at release; the ambiguous source
calls remain native. The BPF object contains both wrapper externs and BTF.
Kbuild compiled `kernel/ebpfos/imports-generated.o` with generated
`_raw_spin_lock`/`_raw_spin_unlock` wrapper definitions and both BTF ID
entries. Raw fixture, generated files, BPF object, Kbuild log and commands:
`results/u-context-lowering-20261005.tar.gz`.

The unified native-round driver carries both generated include files from
bootstrap into Kbuild and compares them with exact-image output on each
authority convergence pass. Its Python entry points compile and parse; no
guest round has run with this new pair table yet.

This is a compiler and kernel-object check, not guest admission. The current
published 636e image precedes BTF context tags, so no wrapper is generated
there. The latest completed 1,062-root KVM result remains **791 compiled /
21 admitted / 18 clean running**, with **263** first native-permission
failures and **zero** distinct-kfunc-limit failures. This step moves the
measured counts by **0 / 0 / 0**. A matching tagged image and unified KVM
round are needed to measure admission and composition.

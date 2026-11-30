# Direct-call frame admission in KVM (2026-10-02)

The seven-argument `sum7` fixture writes through its first pointer and
returns the sum. LLVM 18.1.3 `llc -mtriple=bpf -mcpu=v3` rejects the original
IR with `stack arguments are not supported` and `too many arguments`.
The optional LLVM 18 frame pass reports `functions=1 calls=1`; `opt` verifies
the transformed IR, and the same `llc` emits a BPF ELF with one out-of-line
call and an explicit 56-byte argument frame. The two independent builds of
that ELF are byte-identical (SHA-256
`078b80f554a298caef65b9ba661123c9176654d6b52a2743dda92d040ac3e24e`).

In a real four-vCPU KVM guest, kernel
`7.1.8-00193-g72237ebe70b9-dirty` from image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`,
libbpf loaded the `syscall` program. The stock verifier accepted 73
instructions; the JIT produced 305 bytes; `BPF_PROG_TEST_RUN` executed the
program and returned 68, which requires both the call result and the pointer
side effect to match. Guest exit was successful. This is a small bounded
fixture, not a generated subsystem component or takeover. The earlier
26-component trial still yields zero new BPF ELFs.

Reproduce with LLVM 18 `opt`/`llc`, the plugin in
`tools/componentizer/plan/call_abi_pack.cpp`, and:

```sh
opt -load-pass-plugin=<plugin.so> -passes=p-call-abi-pack,verify -S \
  archive/history/retired-experiments/p-planner/call-abi-frontier/probe.ll -o <packed.ll>
llc -mtriple=bpf -mcpu=v3 -filetype=obj <packed.ll> -o <probe.o>
sh archive/history/retired-experiments/p-planner/call-abi-frontier/run-kvm.sh \
  <results-directory> <kernel-bzImage> <probe.o>
```

Raw baseline/compiler logs, transformed IR, object, image hashes, initramfs,
and serial console: `results/p-call-abi-kvm-20261002/`.

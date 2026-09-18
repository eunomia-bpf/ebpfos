# Continuation state — 2026-09-06 (session survives route failures)

Purpose: a tiny, factual handoff removed the instant a busybox echo PASS lands
(or on the next fresh session after an API failure). Not a plan or a claim.

## v49 blocker — corrected by coordinator review (20260906-v49-blocker-review.md)

- The prior "debunk" section here was WRONG and has been deleted; read
  `docs/tmp/20260906-v49-blocker-review.md` first. r9/r1 alias `@vpanic.buf`
  (the `[1024 x i8]` global); the failing add at 140577 is
  `buf + sext32(vscnprintf_ret)`, and the required fact is exactly the
  callee return-value span `0 <= vscnprintf_ret < size` (size=1024 at this
  call site).
- Measured scope (`successor.resolved.ll`): 281 GEP sites into fixed-extent
  byte-array globals with a non-constant index; expect the failure to migrate
  to the next unproven site after the first is fixed, so the recognizer must
  be pattern-shaped (callee-clamp class), not a single-site patch.
- Chosen route (implementer decision after reading the raw IR): the pinned
  pass rewrites each provable address-offset use of a span-proven i32 callee
  return with `and i32 %ret, N-1` (identity-preserving because the span fact
  gives `0 <= ret < N` and N is a power of two: 1024). The AND lands in the
  emitted canonical eBPF naturally — the verifier then bounds the map_value
  add with no request-image insertion machinery. Sidecar records every
  rewrite; anything unproven fails closed unchanged.
- Pass file was temporarily broken by a half-written recognizer during
  recon; it is restored to its committed state (`git diff` clean on
  ebpfos_pointer_provenance_pass.cpp) before the real implementation starts.

## Where the work objectively is

- Parent `main` = `8204bd7`, clean, synced. Latest published raw gate stays
  `results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/`
  `status=failed exit=0`.
- v49 late blocker (measured, in-guest): at insn 140577, `vpanic`
  adds a callee-returned scalar to the `@vpanic.buf` map_value base
  (`buf + (s64)(s32)vscnprintf_ret`, then `buf[ret-1]=='\n'` strip). The
  verifier rejects with `value -2147483648 makes map_value pointer be out of
  bounds` because the return has no proven span.
- The pinned LLVM pass sidecar only produces a `bounded_scalar_address_offsets`
  fact for the literal `kstrdup→strlen→kmalloc→memcpy` shape, so this new
  class has no fact. This session found no reader of this file who invented a
  shortcut; the next step is a fact about the actual `vsnprintf` return span,
  taken from LLVM data flow in the pinned pass, not a name allowlist.

## Fast local loop facts (established here)

- Host `bpf(BPF_MAP_CREATE)` of the 32 MiB arena fails with EPERM in this
  jar (no CAP_BPF). Do not re-try the host-verifier shortcut; gating happens
  in the KVM guest invited from
  `.build/kernel-x86_64-selfhost-compiler-kvm/arch/x86/boot/bzImage`
  via `scripts/run-upstream-jit-compiler-kvm.sh` (already reproducible).
- Request generator `generate()` strict-input recap (matches the v49 run,
  proven by sha equality):
  - `--successor-image .build/selfhost-successor-load-image-compiler-kvm-v42`
  - `--portals .build/selfhost-successor-portals-compiler-kvm-v42`
  - `--runtime-image .build/selfhost-successor-layout-runtime-compiler-kvm-v32`
  - `--component-graph .build/selfhost-successor-component-graph`
  - `--pointer-provenance <must equal load-image sidecar sha>
     .build/selfhost-successor-load-image-compiler-kvm-v42/llvm-pointer-provenance.json`
  - `--output` must not exist.
- Regenerating the sidecar requires a new load image dir (pass changes shape),
  which changes the requested `pointer-provenance` path but nothing else in
  these invocations.
- bc-compiled artifacts that still exist and matter:
  - `.build/selfhost-successor-llvm-closure/llvm/*.ll` (516 TUs)
  - `.build/selfhost-successor-koperation-closure/inline-koperations.ll`
  - `.build/kernel-x86_64-selfhost-successor/vmlinux`
    (bpftool binary itself is NOT built anywhere — rebuild inside
     `.build/kernel-x86_64-selfhost-successor/tools/bpf/bpftool/`)
- Successor BusyBox artifacts that still exist and matter:
  - `.build/selfhost-successor-layout-runtime-compiler-kvm-v32/*`
    (successor-runtime.bin, runtime-entry-points.json, successor-executor
     probe, percpu-instances.ndjson, machine-root-table.ndjson,
     runtime-resources.ndjson, replacements, configs, ...).
  - `scripts/run-selfhost-successor-stage-qemu.sh` + publication monitor are
    the BusyBox KVM gate; BusyBox echoes live in
    `/bin/busybox echo` (already in the backend initramfs) as
    `EBPFOS_SELFHOST_SUCCESSOR_BUSYBOX_ECHO_KVM_PASS`.

## Env facts that just bit us

- Qwen Next route died with HTTP 524 (>400 backend queue). A roomy model with
  200k context is running now (GLM class).
- Sessions should grep this file FIRST, then `docs/implementation.md`
  current TODO, then raw evidence, before redoing any read.

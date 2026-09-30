RUN_ID=successor-gate-ab7bbbc2b-bridge-20260930
DATE=2026-09-30
PARENT_HEAD=3930037
KERNEL_SUBMODULE=ab7bbbc2b
OUTCOME=BRIDGE_RESCUES_CALL_FRAME_BLOCKER_DEPTH_9_TO_8
FOLLOWUP=successor-gate-ab7bbbc2b-cf9-20260930 (branch-b 9-frame classification, commit 3930037)
SUPersedes=cf9/commit-85f01a6 STOP pre-declaration (call-frame limit treated as essential)

## Purpose
Resolve the successor-gate call-frame blocker with a generator-side,
safety-preserving critical-only end-slot KOP bridge at the compiler-barrier
PSEUDO_CALL sites + a dedicated `compiler_barrier_kop_*` request channel
(zero kernel delta). The critical-set threshold is
`frame[owner] >= UPSTREAM_MAX_CALL_FRAMES - 1` (i.e. >= 7), so only the
frames that would trip the upstream 8-frame check are bridged; all other
PSEUDO_CALL sites are left untouched. Measured packed depth drops 9 -> 8
on the packed entrypoint unit.

## Method
- tools/component-gen/target_upstream_jit_request.py:
  * end-slot reservation loop: each critical PSEUDO_CALL owner reserves a
    per-site 24-byte end slot (sidecar + KOP_CALL + backedge BPF_JA)
    immediately after the owning body; the PSEUDO_CALL is rewritten in place
    to a forward BPF_JA to the slot; the backedge BPF_JA targets `site_insn + 1`
    (the resume point), not `site_insn`.
  * new top-level request channel `compiler_barrier_kop_instruction_indices`
    (v8 ABI, 512 entries) recording each KOP_CALL slot instruction; seed at
    the shared-leaf stub + one entry per per-site fill.
  * cb channel wired into validate_terminal_koperation_pairs as a 5th
    parameter with uniqueness + `in instruction_starts` validation.
  * unit-axis cb projection (aggregate default; unit-axis remap; pack).
- cmd/ebpfos-upstream-jit-compiler.c: v8 ABI (4392-byte header),
  `MAX_COMPILER_BARRIER_KOP_SITES=512`, per-site KOP_CALL sequence
  validation, completeness net over the new channel.

## Evidence
- Producer exit 0: TARGET_UPSTREAM_JIT_REQUEST_PASS components=1049
  instructions=67391 compiler_calls=2510 (producer.stdout.log, stderr empty).
- 44-file suite: 504 tests OK (skipped=16, expected failures=1).
- Unit-axis request (upstream-jit-request.bin, 543520 B = 4392 + 67391*8):
  version=8, instruction_count=67391, cb_count=7,
  cb_indices(non0)=[67381, 900, 2942, 2945, 44324, 44420, 44624],
  cb_btf_id=27632, cb_payload=1,
  unit_program_sha256=sha256:31b738f8431e4d0ce1aa80855ab855bd181a6050db63f48e2c0d68cc41492e33.
  cb_count=7 = 1 shared leaf stub (unit index 67381) + 6 per-site fills;
  the shared leaf is NOT pruned and projects into the entry-point closure.
  All 7 validated by the C compiler's own per-site sidecar+KOP_CALL checks
  (bridge-assert.py: all PASS, byte-offset cross-checks OK).
- C compiler static validation: request-abi, kfunc-relocation, terminal-kop,
  bounded-memory, compiler-barrier per-site sequence checks, and the
  terminal-kop-unlisted/bypass completeness net all PASS with zero
  compiler-barrier-kop-* / terminal-kop-* / terminal-kop-bypass failures.
- Aggregate-axis diagnostic (pre-fix vs post-fix, instruction_count=213775):
  pre-lowering stale cb_calls [207492, 3074, 7235, 7238, 180353, 180654,
  180900] had 180353 land on an LDDW continuation; post-lowering cb_calls
  [213758, 3141, 7422, 7425, 186168, 186473, 186720] are all opcode=0x85
  with a 0xb7 sidecar at <index>-1. Root cause: the new top-level list was
  missing from _PACKED_INDEX_LISTS, so remap_arena_pointer_indexes never
  advanced it after apply_arena_pointer_lowering inserted instructions;
  the one-line fix registers "compiler_barrier_kop_instruction_indices".

## Host C-compiler limit (environmental, not a defect)
`.build/ebpfos-upstream-jit-compiler` on the host container (vanilla
6.8.0-124-generic, no CAP_SYS_ADMIN/CAP_BPF) passes all static validation
then fails at the live arena-map phase:
  EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=arena-map errno=1 log=none
Host probes: `bpf(BPF_MAP_CREATE, BPF_MAP_TYPE_ARENA)` -> EPERM (errno=1);
bare `mmap(MAP_FIXED @ 0x100002000000)` -> EACCES; no 5-level paging.
The arena map + JIT relocation phase requires the BPF_ARENA-capable
successor kernel `ab7bbbc2b` (the KVM guest kernel), not the host.
Per AGENTS.md the canonical gate is `make kvm-test` on the real 4-vCPU
KVM guest; the host C-compiler run is a diagnostic and stops at arena-map.

## Artifacts
producer.stdout.log               TARGET_UPSTREAM_JIT_REQUEST_PASS line
producer.stderr.log               empty
upstream-jit-request.bin          543520 B (unit-axis, 67391 insns)
upstream-jit-request.manifest.json  48144943 B
component-verifier-unit.manifest.json  792266 B
component-verifier-unit.bpf.bin   539128 B (= 67391*8)
aggregate-program.bpf.bin         1710200 B
compiler.stdout.log               C-compiler static-validation log (arena-map host limit)

## Measurement caveat
The 9-vs-8 depth measurement is a bounded fail-closed generator check
(maximum_verifier_call_frames on the packed unit), NOT a verifier run. It
establishes the packed depth after the bridge; it is not evidence that a
frozen verifier accepted or rejected the program. The verifier evidence
comes from the KVM-gate run (SELFHOST_SUCCESSOR_ROLE_UNIT_DIR=<U> make
kvm-test), which is the next step.

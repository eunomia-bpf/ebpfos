RUN_ID=successor-gate-ab7bbbc2b-cf9-20260930
DATE=2026-09-30
PARENT_HEAD=85f01a6
KERNEL_SUBMODULE=ab7bbbc2b
OUTCOME=BRANCH_B_ESSENTIAL_SEMANTIC_CHAIN_call_frame_limit
DECISION_GATE_TRIGGER=upstream verifier call-frame limit is exceeded
FOLLOWUP=successor-gate-ab7bbbc2b-cf-20260929 (no-unit gate STOP, commit 85f01a6)

## Purpose
Read-only enumeration + labeling of the 9-frame launch-root closure that trips
the upstream `MAX_CALL_FRAMES=8` check at the entrypoint unit site
(tools/component-gen/target_upstream_jit_request.py:17319-17323). The prior
cf-20260929 run measured the depth (9 vs 8, shortfall 1) but left the frames as
opaque `component_identity` shas. This run reconstructs the full chain, labels
every frame to a source symbol, and classifies the 9th (deepest) frame against
the EXISTING generator-side reduction levers. Tool NOT modified; measurement is
a bounded fail-closed generator check (maximum_verifier_call_frames), NOT a
verifier run.

## Method
- In-process read-only probe /tmp/probe_chain.py: wraps maximum_verifier_call_frames
  + component_verifier_unit + lower_component_verifier_unit_arena_pointer_words;
  after the expected RequestError it re-walks the packed entrypoint unit with the
  tool's own constants (BPF_PSEUDO_CALL=1, target_upstream_jit_request.py:89)
  mirroring the tool's frame counting (1881-1893 walk + 1900-1914 depth, global
  reset inert because the unit check passes global_entries=None).
- Re-walk cross-check: acyclic=True, max=9, matches the tool's own
  component_unit_call_graph/component_unit_call_frames = TRUE. anomalies=[] (0
  bogus "not an entry" cases).
- Raw trip program captured (probe-unit-trip.bin) + its kfunc set
  (probe-unit-trip-kfuncs.json = [] this lane).
- Frame labels resolved: frames 2-8 via runtime-symbols.ndjson / load-symbols.ndjson
  `id`->`name`; frame 9 absent from all symbol tables (generated terminal-effect
  leaf), decoded directly from the raw trip bytes.

## The 9-frame chain (launch-root closure, kernel execve/mmap-teardown path)
frame  unit_insn  symbol                      component_identity
1      0          entry-adapter (2 insns)     entrypoint busybox_echo_launch
2      41101      kernel_execve               sha256:3fbf2404...e744a2
3      24536      alloc_bprm                  sha256:f33fbc70...11de87
4      25076      free_bprm                   sha256:ac875337...cc533f6
5      21546      mmput                       sha256:92c3ec11...cde224a8c8
6      22268      exit_mmap                   sha256:8dbcfaac...04e6329d0c
7      19653      mas_find                    sha256:4adebf03...a534a376e8
8      2729       mas_state_walk              sha256:8e3e3a70...037c36e82
9      67361      compiler-barrier-KOperation sha256:266d51fc...585945fa71
                       leaf (3 insns)

depths (tool cross-checked): 0=9, 41101=8, 24536=7, 25076=6, 21546=5,
22268=4, 19653=3, 2729=2, 67361=1  (all_max_frames_calls: call#0 aggregate
value=9 bytes=1659928 entries=2473 globals=395 caller=16307; call#1 unit
value=9 bytes=538976 entries=1022 globals=None caller=17319 = the trip)

frame 9 leaf disassembly (probe-unit-trip.bin @ insn 67361, packed=3):
  67361: mov r3, r1            (0xb7 0x31 00 00 imm=0)
  67362: call compiler-barrier (0x85 0x40 00 00 imm=27632)   [kfunc btf-id 27632]
  67363: exit                  (0x95)
The leaf is a shared terminal-effect KOperation (called by 100+ owners incl.
mas_state_walk); it is the deepest frame of the packed closure.

## 9th-frame classification vs EXISTING levers -> BRANCH (b), essential
Only generator-side frame-reduction lever = LLVM sidecar call_depth_reductions
(identity-bound-read-only-pointer-projection, <=16 insns, read-only, unique
load-use). Gate-lane sidecar active reductions = 3, ALL inode_to_bdi in the
writeback path (__mark_inode_dirty, inode_io_list_del, writeback_single_inode).
read_only_pointer_returns = 22, ALL inode_to_bdi. ZERO touch the execve chain.
Frame 9 is a terminal-effect compiler-barrier KOperation leaf (mov; call 27632;
exit) -- NOT a read-only pointer projection; dropping it would weaken the
linearization semantics of the admitted terminal effect. The 7 kernel functions
(kernel_execve..mas_state_walk) are state-mutating control-flow, not
pointer-returning projections, so neither llvm-callsite-always-inline nor
bpf_rdonly_cast fires on the chain. => 9th frame matches NO existing admissible
pattern. The launch-root closure irreducibly needs 9 frames against the upstream
MAX_CALL_FRAMES=8 (shortfall exactly 1). The 16-role package bound is NOT
reached; this is an upstream ABI limit shared by all 5 gate workloads via
/bin/busybox argv-dispatch. Do NOT bump the constant; do NOT hand-forge a unit.

## Scope impact (unchanged from cf-20260929)
All 5 gate workloads blocked: busybox-echo, busybox-cat-hello,
busybox-sh-cat-hello, busybox-sh-pipeline-wc-hello, successor-busybox-init.
Blocked downstream: with-unit M rebuild, role-unit/role-requests/role-artifacts/
role-program-set, with-unit runtime, SELFHOST_SUCCESSOR_ROLE_UNIT_DIR=<U>
make kvm-test on a real 4-vCPU KVM guest.

## Artifacts
chain-enumeration.json        labeled 9-frame chain + classification (this dir)
probe-chain-summary.json      full corrected-constant reconstruction (edges, depths, call records)
probe-chain-raw.log           raw probe stdout (PROBE-CHAIN lines)
probe-unit-trip.bin           raw packed entrypoint unit that tripped (538976 B, sha 7e25e49b...)
probe-unit-trip-kfuncs.json   unit kfunc instruction set for the trip ([] this lane)

## Measurement caveat
The 9-vs-8 result is a bounded fail-closed generator check
(maximum_verifier_call_frames on the packed unit), NOT a verifier run. It
establishes the closure's packed depth and the irreducibility of frame 9 under
existing levers; it is not evidence that a frozen verifier accepted or rejected
the program.

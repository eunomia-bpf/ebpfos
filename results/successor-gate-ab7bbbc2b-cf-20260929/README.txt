RUN_ID=successor-gate-ab7bbbc2b-cf-20260929
DATE=2026-09-29
PARENT_HEAD=513386e
KERNEL_SUBMODULE=ab7bbbc2b
OUTCOME=DECISION_GATE_STOP_upstream_verifier_call_frame_limit
DECISION_GATE_TRIGGER=upstream verifier call-frame limit is exceeded

## Gate-lane settled artifacts (.build/gate-ab7bbbc2b/, direct tool invocation, no PHONY kernel targets)
M0_load_image_manifest_sha256=c172a45975b09e74481d59b295616f2aaba2377e25535d9e184c20a9c2c85215
M0_llvm_pointer_provenance_vmlinux_sha256=sha256:3098d6f658ed980ac3987ed91230853e6e46286c1d34593a652f7cfd3dcfb5c9
M0_component_graph_manifest_sha256=sha256:fb399df9f6fabf3fcf7714e746a166a696ad66de50049571ca145ad52637f356
M0_entrypoint_role_contract=null (no-unit)
M0_continuation_edge_contract=null (no-unit)
COMPILER_VMLINUX=sha256:3098d6f658ed980ac3987ed91230853e6e46286c1d34593a652f7cfd3dcfb5c9
SUCCESSOR_VMLINUX=sha256:4d2cbd2cb437be8dd9b48586a07dc60cc875c965af8c98d76c355a8158724c95
ECHO_ROOT_SYMBOL=sha256:474041b4764ad46de7a7d46c595e852e558abc3295fefac53cf0d8318f8bcebb

## No-unit stage results (from gate-chain.log)
load-image:   TARGET_SUCCESSOR_IMAGE_PASS canonical=417 remaining=0 sections=71 symbols=72173 relocations=100086 unknown=0 native_fallback=0
portals:      TARGET_SUCCESSOR_PORTALS_PASS (portal-closure-matches-graph OK)
verifier:     TARGET_SUCCESSOR_VERIFIER_READY sections=12 instructions=661232 calls=56585 external=48660 stack_low=-1024 portals=1116 unknown=0 native_fallback=0 dataflow=PASS
executor:     TARGET_SUCCESSOR_EXECUTOR_INCOMPLETE opcodes=97 x86=6495 semantic_bindings=6495 policy_roots=0 unknown=0 native_fallback=0 relocation_application_required=1 execution_ready=0
runtime:      TARGET_SUCCESSOR_RUNTIME_INCOMPLETE bytes=24730728 segments=42 relocations=102985 portals=1116 resources=489 idt_vectors=256 mapped_pages=18111 page_table_pages=43 ... unknown=0 native_fallback=0 root_publication_required=1 execution_ready=0

runtime-manifest hard-validations checked by producer (all PASS before closure walk):
  artifact_kind=ebpfos-target-successor-runtime-image
  canonical_memset_accelerator_hash_bound=true (top-level)
  inputs.successor_image_manifest_sha256=sha256:c172a459... (= M0)

## Producer (settled lane, full-mode, launch-root closure)
INVOCATION:
python3 tools/component-gen/target_upstream_jit_request.py \
  --component-graph .build/gate-ab7bbbc2b/selfhost-successor-component-graph \
  --successor-image .build/gate-ab7bbbc2b/selfhost-successor-load-image \
  --portals .build/gate-ab7bbbc2b/selfhost-successor-portals \
  --runtime-image .build/gate-ab7bbbc2b/selfhost-successor-runtime \
  --cpu 0 \
  --root __ebpfos_successor_linux_busybox_echo_launch \
  --pointer-provenance .build/gate-ab7bbbc2b/selfhost-successor-load-image/llvm-pointer-provenance.json \
  --bounded-memset-kfunc-btf-id 27631 \
  --compiler-barrier-kfunc-btf-id 27632 \
  --component-entrypoint-identity sha256:474041b4764ad46de7a7d46c595e852e558abc3295fefac53cf0d8318f8bcebb \
  --output .build/upstream-jit-request-3098d6f6
RESULT: exit=2, runtime 9m39s, output dir NOT created
RAW_STDERR (producer.stderr.log): target-upstream-jit-request: upstream verifier call-frame limit is exceeded

## Limit (tools/component-gen/target_upstream_jit_request.py)
UPSTREAM_MAX_CALL_FRAMES = 8            (line 122)
VERIFIER_POINTER_RESULT_CALL_FRAMES = 1 (line 123)
VERIFIER_BOUNDED_SCALAR_CALL_FRAMES = 1 (line 124)
MAX_COMPONENT_CALL_DEPTH = 8 - 1 - 1 = 6  (lines 125-127)
Aggregate fail site:  line 16310-16312  maximum_verifier_call_frames(program, subprogram_entries, kfuncs, global_entries) > 8 and not independent_unit_requested
Unit fail site:       line 17319-17323  maximum_verifier_call_frames(entrypoint_unit, kernel_subprogram_entries(entrypoint_unit, unit_kfuncs), unit_kfuncs) > 8

## Depth measurement (exact counts; read-only probe, tool NOT modified)
aggregate packed program max_frames = 9 (program_len=1659928, call at line 16307)
entrypoint independent unit   max_frames = 9 (program_len=538976,  call at line 17319)
limit UPSTREAM_MAX_CALL_FRAMES = 8  ->  shortfall = 1 verifier call frame
tripped at unit site line 17323 (aggregate site 16310-16312 skipped: independent unit requested)
SEE depth-probe.txt for raw probe output and method.

## Scope impact
All 5 gate workloads (busybox-echo, busybox-cat-hello, busybox-sh-cat-hello,
busybox-sh-pipeline-wc-hello, successor-busybox-init) share the single launch-root
closure via /bin/busybox argv-dispatch -> all blocked by this limit.
Blocked downstream: with-unit M rebuild, role-unit/role-requests/role-artifacts/
role-program-set, with-unit runtime, SELFHOST_SUCCESSOR_ROLE_UNIT_DIR=<U> make kvm-test.
16-role bound (EBPFOS_PACKAGE_MAX_ENTRIES=16, cmd/ebpfos-package.h:29) NOT reached:
the call-frame check trips before any role enumeration / disk write.

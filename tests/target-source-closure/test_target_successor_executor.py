#!/usr/bin/env python3
"""Check fail-closed generation of the policy-free successor executor."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))

import target_successor_executor as EXECUTOR  # noqa: E402
import target_successor_verifier as VERIFIER  # noqa: E402
import target_koperation_closure as KOPERATIONS  # noqa: E402


def executable_harness() -> None:
    opcodes = {0x00, 0x18, 0x79, 0x7B, 0x85, 0x95, 0xB7}
    source = EXECUTOR.interpreter_source(opcodes, 2048, 16, 100000)
    tag = int(VERIFIER.RUNTIME_AUTHORITY_PROFILE.removeprefix("sha256:")[:16], 16)
    harness = source + f"""
static u64 native_add(u64 a, u64 b, u64 c, u64 d, u64 e)
{{ return a + b + c + d + e; }}

int main(void)
{{
    static u8 code[0x320] = {{
        [0x000] = 0xb7, [0x001] = 0x01, [0x004] = 5,
        [0x008] = 0xb7, [0x009] = 0x02, [0x00c] = 7,
        [0x010] = 0x85, [0x011] = 0xf0,
        [0x018] = 0x95,
        [0x100] = 0xb7, [0x101] = 0x01, [0x104] = 9,
        [0x108] = 0x7b, [0x109] = 0x1a,
        [0x10a] = 0xf8, [0x10b] = 0xff,
        [0x110] = 0x79, [0x111] = 0xa0,
        [0x112] = 0xf8, [0x113] = 0xff,
        [0x118] = 0x95,
        [0x200] = 0x85, [0x201] = 0x10, [0x204] = 1,
        [0x208] = 0x95,
        [0x210] = 0xb7, [0x214] = 42,
        [0x218] = 0x95,
        [0x220] = 0x18, [0x221] = 0xe1,
        [0x224] = 0x00, [0x225] = 0x60,
        [0x230] = 0x79, [0x231] = 0x10,
        [0x238] = 0x95,
        [0x300] = 0xb7,
        [0x308] = 0x95,
    }};
    static u8 stack[2048 * 16];
    static u8 x86_portal[7] = {{0x0f, 0x0b, 1, 0, 0, 0, 0xc3}};
    static u64 percpu_value = 77;
    struct ebpfos_successor_verifier_job jobs[1] = {{0}};
    struct ebpfos_successor_resource resources[6];
    struct ebpfos_successor_portal portals[2];
    struct ebpfos_successor_context ctx = {{0}};
    struct ebpfos_successor_invocation invocation = {{
        .arguments = {{0}}, .value = 0}};
    struct ebpfos_successor_native_frame frame = {{0}};
    u64 native = (u64)(unsigned long)&native_add;
    resources[0] = (struct ebpfos_successor_resource){{
        0x1000, sizeof(code), code, 1, RIGHT_R | RIGHT_X, RESOURCE_BPF_CODE}};
    resources[1] = (struct ebpfos_successor_resource){{
        0x3000, sizeof(x86_portal), x86_portal, 1,
        RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
    resources[2] = (struct ebpfos_successor_resource){{
        0x4000, sizeof(stack), stack, 1, RIGHT_R | RIGHT_W, RESOURCE_STACK}};
    resources[3] = (struct ebpfos_successor_resource){{
        0x5000, sizeof(jobs), (u8 *)(unsigned long)jobs, 1,
        RIGHT_R, RESOURCE_DATA}};
    resources[4] = (struct ebpfos_successor_resource){{
        0xd000, sizeof(percpu_value), (u8 *)(unsigned long)&percpu_value, 1,
        RIGHT_R | RIGHT_W, RESOURCE_DATA}};
    resources[5] = (struct ebpfos_successor_resource){{
        native, 1, (u8 *)(unsigned long)native, 1,
        RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
    portals[0] = (struct ebpfos_successor_portal){{
        native, 0, 0, PORTAL_BPF_TO_NATIVE, PORTAL_ABI_DIRECT, 0}};
    portals[1] = (struct ebpfos_successor_portal){{
        0x1100, 0, 1, PORTAL_NATIVE_TO_BPF, PORTAL_ABI_DIRECT, 0}};
    ctx.resources = resources; ctx.portals = portals;
    ctx.resource_count = 6; ctx.portal_count = 2; ctx.epoch = 1;
    ctx.runtime_authority_profile = 0x{tag:016x}ULL;
    ctx.stack_virtual_start = 0x4000; ctx.stack_bytes = sizeof(stack);
    ctx.percpu_template_start = 0x6000;
    ctx.percpu_instance_start = 0xd000; ctx.percpu_bytes = 8;
    ctx.percpu_delta = 0x7000;
    ctx.fuel = 1000;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) ||
        invocation.value != 12) return 1;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1100, &invocation) ||
        invocation.value != 9) return 2;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1200, &invocation) ||
        invocation.value != 42) return 3;
    ctx.fuel = 1000; invocation.value = 0;
    {{ int status = __ebpfos_successor_root_executor(
           &ctx, 0x1220, &invocation);
    if (status) return 80 + status; }}
    if (invocation.value != 77) return 7;
    ctx.percpu_bytes = 0; ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1220, &invocation) !=
        BAD_MEMORY) return 8;
    ctx.percpu_bytes = 8;
    ctx.fuel = 1000; frame.rip = 0x3000;
    if (__ebpfos_successor_native_portal_trap(&ctx, &frame) ||
        frame.rax != 9 || frame.rip != 0x3006) return 4;
    jobs[0].program = 0x1300; jobs[0].program_bytes = 16;
    jobs[0].portal_count = 2; jobs[0].stack_bytes = 2048;
    jobs[0].max_steps = 100000; jobs[0].max_call_depth = 16;
    jobs[0].runtime_authority_profile = 0x{tag:016x}ULL;
    __ebpfos_successor_verifier_entry = 0x1300;
    __ebpfos_successor_verifier_jobs = 0x5000;
    __ebpfos_successor_verifier_job_count = 1;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_cpu_bootstrap(&ctx, 0x1100, &invocation) ||
        invocation.value != 9) return 6;
    resources[5].kind = RESOURCE_BPF_CODE;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) !=
        BAD_PORTAL) return 5;
    return 0;
}}
"""
    with tempfile.TemporaryDirectory(prefix="ebpfos-executor-test-") as temporary:
        directory = pathlib.Path(temporary)
        source_path = directory / "executor-test.c"
        executable = directory / "executor-test"
        source_path.write_text(harness, encoding="ascii")
        build = subprocess.run(
            ["/usr/bin/clang", "-O2", "-fno-builtin", str(source_path),
             "-o", str(executable)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert build.returncode == 0, build.stderr
        run = subprocess.run([str(executable)], check=False)
        assert run.returncode == 0, run.returncode


def main() -> int:
    profile = {0x00, 0x18, 0x79, 0x7B, 0x85, 0x8D, 0x95, 0xBF}
    source = EXECUTOR.interpreter_source(profile, 32768, 16, 100000)
    for opcode in profile - {0x00}:
        assert f"case 0x{opcode:02x}:" in source
    assert "successor_resource" in source
    assert "while (low < high)" in source
    assert "for (i = 0; i < ctx->resource_count; ++i)" not in source
    assert "RIGHT_R | RIGHT_X" in source
    assert "source == 15" in source
    assert "source != 1" in source
    assert "successor_koperation_dynamic_gs_load64" in source
    assert "PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE" in source
    assert f"PERCPU_LDDW_SRC = {VERIFIER.PERCPU_LDDW_SRC_REG}" in source
    assert "percpu_lddw(ctx, value, &value)" in source
    assert "call context_for_stack" in source
    assert "wrmsr" in source
    assert "lgdtq 0(%rsp)" in source
    assert "ltr %ax" in source
    assert "MAX_EXECUTOR_STEPS = 100000" in source
    assert "__ebpfos_successor_root_executor" in source
    assert "__ebpfos_successor_native_portal_trap" in source
    assert "__ebpfos_successor_cpu_root_entry" in source
    assert "__ebpfos_successor_cpu_bootstrap" in source
    assert "__ebpfos_successor_cpu_component_probe" in source
    assert "__ebpfos_successor_component_probe_fuel" in source
    assert "__ebpfos_successor_component_probe_portal" in source
    assert "__ebpfos_successor_component_probe_idle_portal" in source
    assert "ctx->portal_invocations != 2" in source
    assert "ctx->data_loads != 1 || ctx->data_stores != 1" in source
    assert "__ebpfos_successor_component_probe_store_address" in source
    assert "__ebpfos_successor_component_probe_store_resource_index" in source
    assert "ctx->last_store_after != (ctx->last_store_before |" in source
    assert "write_gs_base(ctx->percpu_delta);" in source
    assert "write_gs_base(donor_gs);" in source
    assert "static int successor_reverify" in source
    assert "status = successor_reverify(ctx);" in source
    assert "__ebpfos_successor_handoff_preflight" in source
    assert "__ebpfos_successor_handoff_publish" in source
    assert "__ebpfos_successor_publication_cpu_flags" in source
    assert '"call __ebpfos_successor_cpu_component_probe\\n"' in source
    assert '"movq $2, (%rdx,%rdi,8)\\n"' in source
    assert '"movq $1, (%rax,%rdi,8)\\n"' in source
    assert '"jmpq *%r9\\n"' in source
    assert '"movq %rsp, %r10\\n"' in source
    assert '"movq %rsi, %cr3\\n"' in source
    assert '"movq %rdx, %rsp\\n"' in source
    assert '"subq $128, %rsp\\n"' in source
    assert '"sidtq 0(%rsp)\\n"' in source
    assert '"sidtq 88(%rsp)\\n"' in source
    assert '"lidtq 16(%rsp)\\n"' in source
    assert '"movl $0xc0000082, %ecx\\n"' in source
    assert '"wrmsr\\n"' in source
    assert '"callq *72(%rsp)\\n"' in source
    assert '"cmpl $-8, %eax\\n"' in source
    assert '"movq %r11, %cr3\\n"' in source
    assert '"movq %r10, %rsp\\n"' in source
    assert "0x45425046484f4631" in source
    portal = {
        "direction": "bpf-to-native",
        "semantic_descriptor": {
            "abi": "direct", "signature": "i64(ptr)",
            "template": "movq %gs:${1:a}, $0",
            "constraints": "=r,i,~{dirflag},~{fpsr},~{flags}",
            "arguments": [{
                "llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
                "value_kind": "dynamic",
            }],
        },
    }
    assert EXECUTOR.portal_abi(portal) == \
        EXECUTOR.PORTAL_ABI_DYNAMIC_GS_LOAD64
    portal["semantic_descriptor"] = {
        "abi": "direct", "signature": "i64(ptr)",
        "template": "movq %gs:$1, $0",
        "constraints": "=r,*m,~{dirflag},~{fpsr},~{flags}",
        "arguments": [{
            "llvm_prefix": "ptr elementtype(i64)", "type": "ptr",
            "value": "dynamic", "value_kind": "dynamic",
        }],
    }
    assert EXECUTOR.portal_abi(portal) == \
        EXECUTOR.PORTAL_ABI_DYNAMIC_GS_LOAD64
    portal["semantic_descriptor"] = {
        "abi": "direct", "signature": "i64(ptr)",
        "template": "leaq ${1:c}(%rip), $0",
        "constraints": "=r,i,~{dirflag},~{fpsr},~{flags}",
        "arguments": [{
            "llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
            "value_kind": "dynamic",
        }],
    }
    assert EXECUTOR.portal_abi(portal) == \
        EXECUTOR.PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "operation": "read", "register": "rsp",
            "value_type": "i64",
        },
    }) == EXECUTOR.PORTAL_ABI_DIRECT
    lidt = KOPERATIONS.decode_system_instruction(
        bytes.fromhex("0f015c2410"), "lidt")
    sidt = KOPERATIONS.decode_system_instruction(
        bytes.fromhex("0f014c2438"), "sidt")
    assert lidt is not None and lidt["operations"] == [{
        "op": "system.load-idtr", "source": {
            "address": {"base": 4, "displacement": 16,
                        "has_base": True, "has_index": False, "index": 0,
                        "rip_relative": False, "scale_log2": 0,
                        "segment": "flat"},
            "kind": "memory", "width": 80}}]
    assert sidt is not None and sidt["operations"] == [{
        "destination": {
            "address": {"base": 4, "displacement": 56,
                        "has_base": True, "has_index": False, "index": 0,
                        "rip_relative": False, "scale_log2": 0,
                        "segment": "flat"},
            "kind": "memory", "width": 80},
        "op": "system.store-idtr"}]
    try:
        EXECUTOR.interpreter_source({0x95, 0xFF}, 32768, 16, 100000)
    except EXECUTOR.ExecutorError:
        pass
    else:
        raise AssertionError("unknown opcode did not close executor generation")
    executable_harness()
    print("TARGET_SUCCESSOR_EXECUTOR_PASS generated_profile=PASS "
          "resource_authority=PASS interpreter_execution=PASS "
          "cross_isa_portals=PASS policy_roots=0 native_fallback=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
    opcodes = {0x00, 0x07, 0x18, 0x79, 0x7B, 0x85, 0x95, 0xB4, 0xB7, 0xBC, 0xBF, 0xC4, 0xDE}
    source = EXECUTOR.interpreter_source(
        opcodes, 2048, 16, 100000, 0, 0x123456789abcdef0,
        0xaabbccddeeff0011,
        portal_trampoline_runtime_offset=0x12d0,
        portal_trampoline_indices=[0])
    tag = int(VERIFIER.RUNTIME_AUTHORITY_PROFILE.removeprefix("sha256:")[:16], 16)
    harness = source + f"""
static u64 native_add(u64 a, u64 b, u64 c, u64 d, u64 e)
{{ return a + b + c + d + e; }}

static unsigned int native_jit(const void *program_ctx,
                               const struct bpf_insn *insnsi)
{{ return *(const u32 *)program_ctx + *(const u8 *)insnsi; }}

static unsigned int native_jit_noarg(const void *program_ctx,
                                     const struct bpf_insn *insnsi)
{{ return program_ctx ? 0 : 40 + *(const u8 *)insnsi; }}

int main(void)
{{
    static u8 code[0x380] = {{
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
        [0x2a0] = 0xb7, [0x2a1] = 0x01,
        [0x2a8] = 0x85, [0x2a9] = 0xf0, [0x2ac] = 6,
        [0x2b0] = 0x95,
        [0x2c0] = 0x85, [0x2c1] = 0x10, [0x2c4] = 1,
        [0x2c8] = 0x95,
        [0x2d0] = 0x85, [0x2d1] = 0xf0,
        [0x2d8] = 0x95,
        [0x300] = 0xb7,
        [0x308] = 0x95,
    }};
    static u8 stack[2048 * 16];
    static u8 x86_portal[96] = {{
        [0] = 0x0f, [1] = 0x0b, [2] = 1, [6] = 0xc3,
        [16] = 0x48, [17] = 0x89, [18] = 0xfc, [19] = 0xe8,
        [20] = 0x18, [24] = 0x48, [25] = 0x89, [26] = 0xe0,
        [27] = 0xc3,
        [48] = 0x55, [49] = 0x48, [50] = 0x89, [51] = 0xe5,
        [52] = 0x57, [53] = 0x56, [54] = 0x52, [55] = 0x51,
        [56] = 0x50, [57] = 0x41, [58] = 0x50, [59] = 0x41,
        [60] = 0x51, [61] = 0x41, [62] = 0x52, [63] = 0x41,
        [64] = 0x53, [65] = 0xe8, [66] = 0xba, [67] = 0xff,
        [68] = 0xff, [69] = 0xff, [70] = 0x41, [71] = 0x5b,
        [72] = 0x41, [73] = 0x5a, [74] = 0x41, [75] = 0x59,
        [76] = 0x41, [77] = 0x58, [78] = 0x58, [79] = 0x59,
        [80] = 0x5a, [81] = 0x5e, [82] = 0x5f, [83] = 0x5d,
        [84] = 0xc3}};
    static u64 percpu_value = 77;
    struct ebpfos_successor_verifier_job jobs[1] = {{0}};
    struct ebpfos_successor_resource resources[6];
    struct ebpfos_successor_portal portals[8];
    struct ebpfos_successor_context ctx = {{0}};
    struct ebpfos_successor_invocation invocation = {{
        .arguments = {{0}}, .value = 0}};
    struct ebpfos_successor_native_frame frame = {{0}};
    u64 irq_regs[11] = {{0}};
    u64 accelerated_regs[11] = {{0}};
    u64 copied_regs[11] = {{0}};
    u64 accelerated_pc;
    u64 copied_pc;
    u64 cached_value;
    u64 *irq_frame = (u64 *)(unsigned long)(stack + 0x700);
    u64 native = (u64)(unsigned long)&native_add;
    resources[0] = (struct ebpfos_successor_resource){{
        0x1000, sizeof(code), code, 1, RIGHT_R | RIGHT_X, RESOURCE_BPF_CODE}};
    resources[1] = (struct ebpfos_successor_resource){{
        0x3000, sizeof(x86_portal), x86_portal, 1,
        RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
    resources[2] = (struct ebpfos_successor_resource){{
        0x4000, sizeof(stack), stack, 1, RIGHT_R | RIGHT_W, RESOURCE_STACK}};
    resources[3] = (struct ebpfos_successor_resource){{
        0xc000, sizeof(jobs), (u8 *)(unsigned long)jobs, 1,
        RIGHT_R, RESOURCE_DATA}};
    resources[4] = (struct ebpfos_successor_resource){{
        0xd000, sizeof(percpu_value), (u8 *)(unsigned long)&percpu_value, 1,
        RIGHT_R | RIGHT_W, RESOURCE_DATA}};
    resources[5] = (struct ebpfos_successor_resource){{
        native, 1, (u8 *)(unsigned long)native, 1,
        RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
    portals[0] = (struct ebpfos_successor_portal){{
        native, 0, 0, 0, 0, PORTAL_BPF_TO_NATIVE, PORTAL_ABI_DIRECT, 5}};
    portals[1] = (struct ebpfos_successor_portal){{
        0x1100, 0, 0, 0, 1, PORTAL_NATIVE_TO_BPF, PORTAL_ABI_DIRECT, 0}};
    portals[2] = (struct ebpfos_successor_portal){{
        native, 0, 0, 0, 2, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_STACK_POINTER_READ, 5}};
    portals[3] = (struct ebpfos_successor_portal){{
        native, 0, 0, 0, 3, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_STACK_POINTER_WRITE, 5}};
    portals[4] = (struct ebpfos_successor_portal){{
        0x3010, 0, 0, 0, 4, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_STACK_CALL, 1}};
    portals[5] = (struct ebpfos_successor_portal){{
        native, 0, 0x1300, 0x1300, 5, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_IRQ_STACK_CALL, 5}};
    portals[6] = (struct ebpfos_successor_portal){{
        native, 0, 0, 8, 6, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_DYNAMIC_GS_LOAD64, 5}};
    portals[7] = (struct ebpfos_successor_portal){{
        native, 0, 0, 0, 7, PORTAL_BPF_TO_NATIVE,
        PORTAL_ABI_PAGE_CLEAR, 5}};
    ctx.resources = resources; ctx.portals = portals;
    ctx.resource_count = 6; ctx.portal_count = 8; ctx.epoch = 1;
    ctx.runtime_authority_profile = 0x{tag:016x}ULL;
    ctx.stack_virtual_start = 0x4000; ctx.stack_bytes = sizeof(stack);
    ctx.percpu_template_start = 0x6000;
    ctx.percpu_instance_start = 0xd000; ctx.percpu_bytes = 8;
    ctx.percpu_delta = 0x7000;
    ctx.fault_address = 0xdead; ctx.fault_bytes = 0xbeef;
    ctx.fuel = 1;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) !=
            OUT_OF_FUEL || ctx.fault_pc != 0x1000 || ctx.fault_address ||
        ctx.fault_bytes || ctx.fuel || ctx.executed_steps != 1) return 32;
    if (load(&ctx, 0x4000, 0, &cached_value, 8) ||
        ctx.load_resource_cache[data_resource_cache_slot(0x4000)] != 2)
        return 26;
    ctx.load_resource_cache[data_resource_cache_slot(0x4040)] = (u64)-1;
    if (bpf_load(&ctx, 0x4040, 0, &cached_value, 8) ||
        ctx.load_resource_cache[data_resource_cache_slot(0x4040)] != 2 ||
        load(&ctx, 0xd000, 0, &cached_value, 8) || cached_value != 77 ||
        ctx.load_resource_cache[data_resource_cache_slot(0xd000)] != 4)
        return 26;
    resources[4].rights = RIGHT_W;
    if (load(&ctx, 0xd000, 0, &cached_value, 8) != BAD_MEMORY) return 27;
    resources[4].rights = RIGHT_R | RIGHT_W;
    if (store(&ctx, 0xd000, 0, 88, 8) || percpu_value != 88 ||
        ctx.store_resource_cache[data_resource_cache_slot(0xd000)] != 4)
        return 28;
    resources[4].rights = RIGHT_R;
    if (store(&ctx, 0xd000, 0, 77, 8) != BAD_MEMORY) return 29;
    resources[4].rights = RIGHT_R | RIGHT_W;
    percpu_value = 77;
    if (store(&ctx, 0x4000, 0, 0, 8)) return 30;
    ctx.store_resource_cache[data_resource_cache_slot(0x4040)] = (u64)-1;
    if (bpf_store(&ctx, 0x4040, 0, 0, 8) ||
        ctx.store_resource_cache[data_resource_cache_slot(0x4040)] != 2)
        return 31;
    for (u32 clear_index = 0; clear_index != 4096; ++clear_index)
        stack[0x1000 + clear_index] = 0xa5;
    irq_regs[1] = 0x4700; irq_regs[2] = 0; irq_regs[3] = 4096;
    irq_regs[4] = 0x5000; irq_regs[5] = 0x4800; irq_regs[10] = 0x4800;
    if (invoke_portal(&ctx, irq_regs, 7)) return 19;
    for (u32 clear_index = 0; clear_index != 4096; ++clear_index)
        if (stack[0x1000 + clear_index]) return 20;
    if (irq_frame[0] || irq_frame[1] != 0x6000 ||
        irq_frame[2] != 0x4800) return 21;
    __ebpfos_successor_memset_component = 0x1100;
    __ebpfos_successor_memset_component_identity_low =
        MEMSET_ACCELERATOR_IDENTITY_LOW;
    __ebpfos_successor_memcpy_component = 0x1200;
    __ebpfos_successor_memcpy_component_identity_low =
        MEMCPY_ACCELERATOR_IDENTITY_LOW;
    for (u32 copied_index = 0; copied_index != 17; ++copied_index)
        stack[0x500 + copied_index] = (u8)(copied_index + 1);
    copied_regs[1] = 0x4600;
    copied_regs[2] = 0x4500;
    copied_regs[3] = 17;
    copied_pc = 0x1000;
    if (call_instruction(&ctx, copied_regs, &copied_pc, 1, 63) ||
        copied_pc != 0x1008) return 22;
    for (u32 copied_index = 0; copied_index != 17; ++copied_index)
        if (stack[0x600 + copied_index] != (u8)(copied_index + 1)) return 23;
    __ebpfos_successor_memcpy_component_identity_low ^= 1;
    copied_pc = 0x1000;
    if (call_instruction(&ctx, copied_regs, &copied_pc, 1, 63) ||
        copied_pc != 0x1200) return 24;
    __ebpfos_successor_memcpy_component_identity_low =
        MEMCPY_ACCELERATOR_IDENTITY_LOW;
    accelerated_regs[1] = 0x4500;
    accelerated_regs[2] = 0x5a;
    accelerated_regs[3] = 17;
    accelerated_pc = 0x1000;
    if (call_instruction(&ctx, accelerated_regs, &accelerated_pc, 1, 31) ||
        accelerated_pc != 0x1008) return 15;
    for (u32 accelerated_index = 0; accelerated_index != 17;
         ++accelerated_index)
        if (stack[0x500 + accelerated_index] != 0x5a) return 16;
    __ebpfos_successor_memset_component_identity_low ^= 1;
    accelerated_pc = 0x1000;
    if (call_instruction(&ctx, accelerated_regs, &accelerated_pc, 1, 31) ||
        accelerated_pc != 0x1100) return 17;
    ctx.depth = 0;
    __ebpfos_successor_memset_component_identity_low =
        MEMSET_ACCELERATOR_IDENTITY_LOW;
    ctx.fuel = 1000;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) ||
        invocation.value != 12) return 1;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1100, &invocation) ||
        invocation.value != 9) return 2;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1200, &invocation) ||
        invocation.value != 42) return 3;
    code[0x240] = 0x85; code[0x241] = 0xf0; code[0x244] = 2;
    code[0x248] = 0x95;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1240, &invocation) ||
        invocation.value != 0x4800) return 9;
    code[0x250] = 0xbf; code[0x251] = 0xa1;
    code[0x258] = 0x07; code[0x259] = 0x01;
    code[0x25c] = 0xf0; code[0x25d] = 0xff;
    code[0x25e] = 0xff; code[0x25f] = 0xff;
    code[0x260] = 0x85; code[0x261] = 0xf0; code[0x264] = 3;
    code[0x268] = 0xbf; code[0x269] = 0xa0;
    code[0x270] = 0x95;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1250, &invocation) ||
        invocation.value != 0x47f0) return 10;
    code[0x280] = 0xbf; code[0x281] = 0xa1;
    code[0x288] = 0x85; code[0x289] = 0xf0; code[0x28c] = 4;
    code[0x290] = 0x95;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1280, &invocation) ||
        invocation.value != 0x4800) return 11;
    irq_regs[1] = 0x4700; irq_regs[10] = 0x4800;
    irq_frame[2] = 0x1100; irq_frame[3] = 0x4800;
    irq_frame[4] = 0x4700; irq_frame[5] = 0x4800;
    irq_frame[6] = 0x4800; ctx.fuel = 1000;
    if (invoke_portal(&ctx, irq_regs, 5) || irq_frame[0] ||
        irq_frame[1] != 0x4800) return 12;
    ctx.fuel = 1000; invocation.value = 0;
    {{ int status = __ebpfos_successor_root_executor(
           &ctx, 0x1220, &invocation);
    if (status) return 80 + status; }}
    if (invocation.value != 77) return 7;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x12a0, &invocation) ||
        invocation.value != 77) return 13;
    stack[2048] = 0xa5;
    ctx.fuel = 1000; invocation.value = 0;
    invocation.arguments[0] = 5; invocation.arguments[1] = 7;
    if (__ebpfos_successor_root_executor(&ctx, 0x12c0, &invocation) ||
        invocation.value != 12 || stack[2048] != 0xa5 || ctx.depth)
        return 30;
    ctx.percpu_bytes = 0; ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1220, &invocation) !=
        BAD_MEMORY) return 8;
    ctx.percpu_bytes = 8;
    ctx.fuel = 1000; frame.rip = 0x3000;
    if (__ebpfos_successor_native_portal_trap(&ctx, &frame) ||
        frame.rax != 9 || frame.rip != 0x3006) return 4;
    /* A nested native-to-BPF portal owns a full invocation budget and must
     * preserve the interrupted outer invocation's remaining fuel. */
    ctx.active = 1; ctx.fuel = 1; frame.rip = 0x3000;
    if (__ebpfos_successor_native_portal_trap(&ctx, &frame) ||
        frame.rax != 9 || frame.rip != 0x3006 || ctx.fuel != 1)
        return 33;
    ctx.active = 0;
    __ebpfos_successor_cpu_contexts[2] = (u64)(unsigned long)&ctx;
    __ebpfos_successor_publication_cpu_flags[2] = 2;
    if (__ebpfos_successor_record_native_portal_failure(
            &frame, BAD_MEMORY, &ctx) != BAD_MEMORY ||
        __ebpfos_successor_publication_cpu_flags[2] != 2 ||
        __ebpfos_successor_publication_cpu_failures[2] != BAD_MEMORY)
        return 34;
    __ebpfos_successor_publication_cpu_flags[2] = 2;
    if (__ebpfos_successor_record_native_portal_failure(
            &frame, NOT_PORTAL, &ctx) != NOT_PORTAL ||
        __ebpfos_successor_publication_cpu_flags[2] != 2)
        return 35;
    jobs[0].program = 0x1300; jobs[0].program_bytes = 16;
    jobs[0].portal_count = 8; jobs[0].stack_bytes = 2048;
    jobs[0].max_steps = 100000; jobs[0].max_call_depth = 16;
    jobs[0].runtime_authority_profile = 0x{tag:016x}ULL;
    __ebpfos_successor_verifier_entry = 0x1300;
    __ebpfos_successor_verifier_jobs = 0xc000;
    __ebpfos_successor_verifier_job_count = 1;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_cpu_bootstrap(&ctx, 0x1100, &invocation) ||
        invocation.value != 9) return 6;
    __ebpfos_successor_cpu_transaction_contexts[2] =
        (u64)(unsigned long)&ctx;
    if (owned_context_for_stack(0x47f0, (u32 *)0) != &ctx ||
        context_for_stack(0x47f0) != &ctx ||
        cpu_for_stack(0x47f0) != 2) return 14;
    resources[5].kind = RESOURCE_BPF_CODE;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) !=
        BAD_PORTAL) return 5;
    resources[5].kind = RESOURCE_NATIVE_CODE;
    portals[0].target_resource_index = 4;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1000, &invocation) !=
        BAD_PORTAL) return 18;
    code[0x320] = 0xb4; code[0x321] = 0x01;
    code[0x324] = 0xff; code[0x325] = 0xff;
    code[0x326] = 0xff; code[0x327] = 0xff;
    code[0x328] = 0xb4; code[0x329] = 0x02; code[0x32c] = 2;
    code[0x330] = 0xde; code[0x331] = 0x21; code[0x332] = 2;
    code[0x338] = 0xb7; code[0x33c] = 99;
    code[0x340] = 0x95;
    code[0x348] = 0xb7; code[0x34c] = 1;
    code[0x350] = 0x95;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1320, &invocation) ||
        invocation.value != 1) return 36;
    code[0x360] = 0xb4; code[0x361] = 0x01;
    code[0x364] = 0xfe; code[0x365] = 0xff;
    code[0x366] = 0xff; code[0x367] = 0xff;
    code[0x368] = 0xc4; code[0x369] = 0x01; code[0x36c] = 1;
    code[0x370] = 0xbc; code[0x371] = 0x10;
    code[0x378] = 0x95;
    ctx.fuel = 1000; invocation.value = 0;
    if (__ebpfos_successor_root_executor(&ctx, 0x1360, &invocation) ||
        invocation.value != 0xffffffffULL) return 37;
    {{
        u32 input = 40, jit_result = 0;
        u8 translated[8] = {{2}};
        u64 entry = (u64)(unsigned long)&native_jit;
        resources[4] = (struct ebpfos_successor_resource){{
            0xe000, sizeof(translated), translated, 1, RIGHT_R, RESOURCE_DATA}};
        resources[5] = (struct ebpfos_successor_resource){{
            entry, 1, (u8 *)(unsigned long)entry, 1,
            RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
        if (__ebpfos_successor_invoke_upstream_jit(
                &ctx, entry, 0xe000, &input, &jit_result) ||
            jit_result != 42) return 38;
        if (__ebpfos_successor_invoke_upstream_jit(
                &ctx, 0x1000, 0xe000, &input, &jit_result) != BAD_EXEC)
            return 39;
        __ebpfos_successor_jit_program_count = 1;
        __ebpfos_successor_jit_programs[0].entry = entry;
        __ebpfos_successor_jit_programs[0].insnsi = 0xe000;
        if (__ebpfos_successor_invoke_published_jit(
                &ctx, 0, &input, &jit_result) || jit_result != 42) return 40;
        if (__ebpfos_successor_invoke_published_jit(
                &ctx, 1, &input, &jit_result) != BAD_EXEC) return 41;
    }}
    {{
        u8 launch_insnsi[8] = {{2}};
        u64 entry = (u64)(unsigned long)&native_jit_noarg;
        u32 cpu;
        resources[4] = (struct ebpfos_successor_resource){{
            0xe000, sizeof(launch_insnsi), launch_insnsi, 1,
            RIGHT_R, RESOURCE_DATA}};
        resources[5] = (struct ebpfos_successor_resource){{
            entry, 1, (u8 *)(unsigned long)entry, 1,
            RIGHT_R | RIGHT_X, RESOURCE_NATIVE_CODE}};
        for (cpu = 0; cpu < 4; ++cpu)
            __ebpfos_successor_publication_cpu_flags[cpu] = 2;
        __ebpfos_successor_cpu_transaction_contexts[0] =
            (u64)(unsigned long)&ctx;
        __ebpfos_successor_launch_entry = 0x1300;
        __ebpfos_successor_launch_state = 0;
        __ebpfos_successor_launch_jit_entry = entry;
        __ebpfos_successor_launch_jit_insnsi = 0xe000;
        ctx.active = 0; ctx.depth = 0;
        if (successor_launch_if_ready(0) != 42 ||
            __ebpfos_successor_launch_result != 42 ||
            __ebpfos_successor_launch_state != 2) return 45;
    }}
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
    stack_code = bytes.fromhex(
        "7b1af8ff00000000"  # direct [r10-8] store
        "bfa1000000000000"  # derived r10 pointer
        "9500000000000000")  # no stack access
    stack_symbols = [
        {"arena": "successor-code", "symbol_type": 2,
         "arena_offset": index * 8, "bytes": 8, "name": f"stack_{index}"}
        for index in range(3)]
    stack_slots, stack_probes, stack_extents = \
        EXECUTOR.successor_stack_extent_table(
            stack_code, stack_symbols, 2048,
            additional_runtime_extents={24: 0})
    assert stack_extents == {0: 8, 8: 2048, 16: 0}
    assert len(stack_slots) == 8 and 0 <= stack_probes < len(stack_slots)
    assert sum(value is not None for value in stack_slots) == 4
    profile = {0x00, 0x18, 0x79, 0x7B, 0x85, 0x8D, 0x95, 0xBF}
    source = EXECUTOR.interpreter_source(
        profile, 32768, 16, 100000, 175, 0x5489b5af890bde14,
        portal_trampoline_runtime_offset=0x12d0,
        portal_trampoline_indices=[0])
    for opcode in profile - {0x00}:
        assert f"case 0x{opcode:02x}:" in source
    assert "successor_resource" in source
    assert "while (low < high)" in source
    assert "for (i = 0; i < ctx->resource_count; ++i)" not in source
    assert "RIGHT_R | RIGHT_X" in source
    assert "RESOURCE_BPF_CODE,\n                         " \
           "&ctx->fetch_resource_index" in source
    assert "RESOURCE_STACK,\n        &ctx->stack_resource_index" in source
    assert "if (!STACK_EXTENT_TABLE_ENTRIES) return STACK_FRAME_BYTES;" \
           in source
    assert "clear_bytes = stack_clear_bytes(target);" in source
    assert "clear_stack_frame(ctx, base_depth, STACK_FRAME_BYTES)" in source
    assert "source == 15" in source
    assert "source != 1" in source
    assert "PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE" in source
    assert f"PERCPU_LDDW_SRC = {VERIFIER.PERCPU_LDDW_SRC_REG}" in source
    assert "percpu_lddw(ctx, value, &value)" in source
    assert "percpu_gs_address(ctx, r[1], portal->semantic_target1" in source
    assert "load(ctx, address, 0, &r[0]," in source
    assert "ctx->fuel <= __ebpfos_successor_component_probe_fuel" in source
    assert "operand < ctx->percpu_bytes" in source
    assert "call context_for_stack" in source
    assert "static struct ebpfos_successor_context *owned_context_for_stack" \
           in source
    assert "address - ctx->stack_virtual_start < ctx->stack_bytes" in source
    assert "static u32 cpu_for_stack" in source
    assert "__ebpfos_successor_cpu_portal_contexts[cpu]" in source
    assert "INTERRUPT_ENABLE_PORTAL = 175" in source
    assert "portal->descriptor_identity_low != " \
           "INTERRUPT_ENABLE_IDENTITY_LOW" in source
    assert "successor_quiesce_inherited_lapic_timer" in source
    assert "successor_enable_interrupts(ctx)" in source
    assert "__ebpfos_successor_cpu_transaction_contexts[cpu]" in source
    assert "successor_launch_if_ready(u64 cpu)" in source
    assert "ctx = (struct ebpfos_successor_context *)(unsigned long)\n        __ebpfos_successor_cpu_transaction_contexts[cpu];" in source
    assert "successor_launch_if_ready(cpu, ctx)" not in source
    assert "__ebpfos_successor_exec_pt_regs" in source
    assert "__ebpfos_successor_application_resume(application);" in source
    cpu_executor = source[source.index(
        "int __ebpfos_successor_cpu_component_executor(u64 cpu)"):]
    quiesce = cpu_executor.index(
        "status = successor_quiesce_inherited_lapic_timer(ctx);")
    published = cpu_executor.index(
        "__ebpfos_successor_publication_cpu_flags[cpu] = 2;", quiesce)
    enable = cpu_executor.index("status = successor_enable_interrupts(ctx);")
    first_launch = cpu_executor.index("status = successor_launch_if_ready(cpu);")
    assert quiesce < published < first_launch < enable
    launch = source[source.index("static int successor_launch_if_ready(u64 cpu)"):]
    run_launch = launch.index("status = __ebpfos_successor_invoke_upstream_jit(")
    resume = launch.index("__ebpfos_successor_application_resume(application);")
    assert "successor_enable_interrupts(" not in launch[:resume]
    assert run_launch < resume
    assert "run(ctx, __ebpfos_successor_launch_entry" not in launch
    assert "volatile s64 __ebpfos_successor_publication_cpu_failures[4];" in source
    assert ("__ebpfos_successor_publication_cpu_failures[cpu] = status;" in
            source)
    assert "return -40;" not in source
    assert "nested = ctx->active != 0;" in source
    assert "volatile u32 depth;" in source
    assert "volatile u32 active;" in source
    assert source.count('__asm__ __volatile__("" ::: "memory");') == 6
    assert "ctx->fuel = MAX_EXECUTOR_STEPS;" in source
    assert "if (!nested) ctx->fuel = MAX_EXECUTOR_STEPS;" not in source
    assert "ctx->fuel = saved_fuel;" in source
    assert "u64 pc = entry, fault_pc = entry" in source
    loop_start = source.index("while (fuel)")
    loop_end = source.index("status = OUT_OF_FUEL;", loop_start)
    assert "writes_register" not in source
    assert "dst > 10" not in source[loop_start:loop_end]
    assert "--fuel;" in source[loop_start:loop_end]
    assert "--ctx->fuel;" not in source[loop_start:loop_end]
    assert "accelerate_verified_block(" in source[loop_start:loop_end]
    assert "raw = get64(fetch_host_start + (pc - fetch_virtual_start));" in \
        source
    assert "ctx->fuel = fuel; status = call_instruction" in \
        source[loop_start:loop_end]
    assert "++ctx->executed_steps;" not in source
    assert "ctx->executed_steps += fuel_start - fuel;" in source
    assert "fault_pc = pc;" in source[loop_start:loop_end]
    assert "ctx->fault_pc" not in source[loop_start:loop_end]
    assert "ctx->executed_steps += fuel_start - fuel;\n" \
           "    ctx->fault_pc = fault_pc;" in source
    assert "ctx->fault_pc = pc;\n        ctx->fault_address" not in \
           source[loop_start:loop_end]
    assert "ctx->fault_address = address;" in source
    assert "ctx->native_entry_portal = index;" in source
    assert "__ebpfos_successor_publication_cpu_failures[cpu] = status" in source
    assert "__ebpfos_successor_publication_cpu_flags[cpu] = (u64)(s64)status" not in source
    assert '"cmpl $-9, %eax\\n"' in source
    assert '"cmpl $-8, %eax\\n"' in source
    assert "__ebpfos_successor_record_native_portal_failure" in source
    assert "wrmsr" in source
    assert "lgdtq 0(%rsp)" in source
    assert "ltr %ax" in source
    assert "__ebpfos_successor_cpu_cr4_shadow_addresses" in source
    assert "__ebpfos_successor_user_clear_tail" in source
    assert '"movq %rsp, %r8\\n"' in source
    assert '"jmpq *%r11\\n"' in source
    assert '"movq %cr4, %r8\\n"' in source
    assert '"movq %r8, (%r9)\\n"' in source
    assert "MAX_EXECUTOR_STEPS = 100000" in source
    assert "__ebpfos_successor_root_executor" in source
    assert "__ebpfos_successor_native_portal_trap" in source
    assert "__ebpfos_successor_cpu_root_entry" in source
    assert "__ebpfos_successor_cpu_bootstrap" in source
    assert "__ebpfos_successor_cpu_component_probe" in source
    assert "__ebpfos_successor_cpu_component_executor" in source
    assert "struct ebpfos_successor_machine" in source
    assert "machine->valid = 1" in source
    assert "__ebpfos_successor_component_probe_fuel" in source
    assert "accelerate_memset(ctx, r[1], (u8)r[2], r[3])" in source
    assert "MEMSET_ACCELERATOR_IDENTITY_LOW" in source
    assert "accelerate_memcpy(ctx, r[1], r[2], r[3])" in source
    assert "MEMCPY_ACCELERATOR_IDENTITY_LOW" in source
    assert "pc <= fetch_virtual_end - 16" in source
    assert "pc + 8 - fetch_virtual_start" in source
    assert "accelerate_portal_trampoline(ctx, r, target, pc)" in source
    assert "static __attribute__((noinline)) int invoke_portal_slow(" in source
    assert "return invoke_portal_slow(ctx, r, index);" in source
    slow_start = source.index("static __attribute__((noinline)) int "
                              "invoke_portal_slow(")
    invoke_start = source.index("static int invoke_portal(", slow_start)
    assert "PORTAL_ABI_DYNAMIC_GS_LOAD64" not in \
           source[slow_start:invoke_start]
    assert "portal->abi == PORTAL_ABI_DYNAMIC_GS_LOAD64 ||" in \
           source[invoke_start:]
    hot_source = EXECUTOR.interpreter_source(
        {0x05, 0xbf}, 2048, 16, 100000, 1, 0x1234,
        opcode_counts={0xbf: 2, 0x05: 1})
    assert hot_source.index("case 0xbf") < hot_source.index("case 0x05")
    assert "ctx->fuel > __ebpfos_successor_component_probe_fuel" in source
    assert "BPF_PORTAL_TRAMPOLINE_COUNT" in source
    assert "successor_bpf_portal_indices[relative / 16]" in source
    accelerate_start = source.index("static int accelerate_portal_trampoline(")
    accelerate_end = source.index("static int call_instruction(",
                                  accelerate_start)
    assert "encoding[0]" not in source[accelerate_start:accelerate_end]
    assert "u64 resource_index = " \
           "ctx->portal_trampoline_resource_index;" in source
    assert "ctx->portal_trampoline_resource_index = resource_index;" in source
    assert "for (argument = 1; argument <= 5; ++argument)" in source
    assert "data_resource_cache_hit(" in source
    assert "inline int bpf_load(" in source
    assert "inline int bpf_store(" in source
    assert "return load(ctx, base, offset, value, bytes);" in source
    assert "return store(ctx, base, offset, value, bytes);" in source
    load_start = source.index("inline int bpf_load(")
    load_probe = source.index("if (ctx->fuel <=", load_start)
    assert source.index(
        "ctx->last_load_resource_index = resource_index;", load_start
    ) < load_probe
    store_start = source.index("inline int bpf_store(")
    store_probe = source.index("if (ctx->fuel <=", store_start)
    assert source.index(
        "ctx->last_store_resource_index = resource_index;", store_start
    ) < store_probe
    assert "__ebpfos_successor_component_probe_portal" in source
    assert "__ebpfos_successor_component_probe_idle_portal" in source
    assert "ctx->portal_invocations != 2" in source
    assert ("ctx->data_loads != __ebpfos_successor_component_probe_data_loads"
            in source)
    assert ("ctx->data_stores != __ebpfos_successor_component_probe_data_stores"
            in source)
    assert ("invocation.arguments[0] = __ebpfos_successor_cpu_entry_argument"
            in source)
    assert "__ebpfos_successor_component_probe_store_address" in source
    assert "__ebpfos_successor_component_probe_store_resource_index" in source
    assert "ctx->last_store_after != (ctx->last_store_before |" in source
    assert "write_gs_base(ctx->percpu_delta);" in source
    assert "write_gs_base(donor_gs);" in source
    assert "static int successor_reverify" in source
    assert "status = successor_reverify(ctx);" in source
    assert "__ebpfos_successor_handoff_preflight" in source
    assert "__ebpfos_successor_handoff_publish" in source
    assert "volatile u64 __ebpfos_successor_publication_cpu_flags[4]" in source
    assert '"call __ebpfos_successor_cpu_component_executor\\n"' in source
    assert "__ebpfos_successor_publication_cpu_flags[cpu] = 2" in source
    assert "status = successor_transaction_step(cpu);" in source
    assert "TRANSACTION_REPLACEMENT = 2" in source
    assert "TRANSACTION_ROLLED_BACK = 3" in source
    assert "state->target = state->replacement_target;" in source
    assert "state->target = state->source_target;" in source
    assert "state->exact_rollback = 1;" in source
    assert "RESOURCE_ROOT_GRAPH = 10" in source
    assert '"movslq %eax, %rax\\n"' in source
    assert '"movq %rax, (%rdx,%rdi,8)\\n"' in source
    assert '"movq $-1, (%rdx,%rdi,8)\\n"' not in source
    assert '"movq $1, (%rax,%rdi,8)\\n"' in source
    assert '"jmpq *%r9\\n"' in source
    cpu_executor_start = source.index(
        "int __ebpfos_successor_cpu_component_executor(u64 cpu)")
    cpu_executor_end = source.index(
        "int __ebpfos_successor_cpu_bootstrap(", cpu_executor_start)
    cpu_executor = source[cpu_executor_start:cpu_executor_end]
    assert "status = run(ctx, __ebpfos_successor_cpu_entry_target" not in \
        cpu_executor
    assert "__ebpfos_successor_publication_cpu_flags[cpu] != 1" in \
        cpu_executor
    assert "machine->valid" not in cpu_executor
    assert "successor-owned secondary continuation" in cpu_executor
    trap_start = source.index("int __ebpfos_successor_native_portal_trap(")
    trap_source = source[trap_start:]
    assert "ctx->fuel = MAX_EXECUTOR_STEPS;" in trap_source
    assert "if (!nested) ctx->fuel = MAX_EXECUTOR_STEPS;" not in trap_source
    assert "ctx->fuel = saved_fuel;" in trap_source
    assert "composition remains bounded by MAX_CALL_DEPTH" in trap_source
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
    load32 = {
        "abi": "direct", "signature": "i32(ptr)",
        "template": "movl %gs:$1, $0",
        "constraints": "=r,*m,~{dirflag},~{fpsr},~{flags}",
        "arguments": [{
            "llvm_prefix": "ptr elementtype(i32)", "type": "ptr",
            "value": "dynamic", "value_kind": "dynamic",
        }],
    }
    assert EXECUTOR.dynamic_gs_access(load32) == ("load", 4)
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": load32,
    }) == EXECUTOR.PORTAL_ABI_DYNAMIC_GS_LOAD64
    store8 = {
        "abi": "direct", "signature": "void(ptr,i8)",
        "template": "movb $1, %gs:$0",
        "constraints": "=*m,qi,~{dirflag},~{fpsr},~{flags}",
        "arguments": [
            {"llvm_prefix": "ptr elementtype(i8)", "type": "ptr",
             "value": "dynamic", "value_kind": "dynamic"},
            {"llvm_prefix": "i8", "type": "i8", "value": "dynamic",
             "value_kind": "dynamic"},
        ],
    }
    assert EXECUTOR.dynamic_gs_access(store8) == ("store", 1)
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": store8,
    }) == EXECUTOR.PORTAL_ABI_DYNAMIC_GS_STORE
    pointer_slot = dict(portal)
    pointer_slot["semantic_descriptor"] = dict(portal["semantic_descriptor"])
    pointer_slot["semantic_descriptor"]["template"] = "movq %gs:$1, $0"
    pointer_slot["semantic_descriptor"]["constraints"] = \
        "=r,*m,~{dirflag},~{fpsr},~{flags}"
    pointer_slot["semantic_descriptor"]["arguments"] = [{
        "llvm_prefix": "ptr elementtype(ptr)", "type": "ptr",
        "value": "dynamic", "value_kind": "dynamic",
    }]
    assert EXECUTOR.portal_abi(pointer_slot) == \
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
            "abi": "direct", "signature": "branch:void(i16,i32,ptr)/3",
            "branch_destinations": 3, "template": "relocation-bound labels",
            "constraints": "i,i,i,!i,!i,~{flags}",
            "arguments": [
                {"type": "i16", "value": "686", "value_kind": "constant"},
                {"type": "i32", "value": "64", "value_kind": "constant"},
                {"type": "ptr", "value": "dynamic",
                 "value_kind": "dynamic"},
            ],
        },
    }) == EXECUTOR.PORTAL_ABI_DIRECT
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "operation": "read", "register": "rsp",
            "value_type": "i64",
        },
    }) == EXECUTOR.PORTAL_ABI_STACK_POINTER_READ
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "operation": "write", "register": "rsp",
            "value_type": "i64",
        },
    }) == EXECUTOR.PORTAL_ABI_STACK_POINTER_WRITE
    for instruction, expected in (
            ("stac", EXECUTOR.PORTAL_ABI_USER_ACCESS_ENABLE),
            ("clac", EXECUTOR.PORTAL_ABI_USER_ACCESS_DISABLE)):
        assert EXECUTOR.portal_abi({
            "direction": "bpf-to-native", "semantic_descriptor": {
                "abi": "direct", "signature": "void()",
                "template": EXECUTOR.USER_ACCESS_ALT_TEMPLATE.format(
                    instruction=instruction),
                "constraints": "~{memory},~{dirflag},~{fpsr},~{flags}",
                "arguments": [],
            },
        }) == expected
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct",
            "signature": "sret:{ i64, ptr, ptr, i64 }(i64,ptr,ptr,i64)",
            "template": EXECUTOR.USER_COPY_STRING_TEMPLATE,
            "constraints": EXECUTOR.USER_COPY_STRING_CONSTRAINTS,
            "arguments": EXECUTOR.USER_COPY_STRING_ARGUMENTS,
        },
    }) == EXECUTOR.PORTAL_ABI_USER_COPY_STRING
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "signature": "i64(i64)",
            "template": "call preempt_schedule_thunk",
            "constraints": "={rsp},{rsp},~{dirflag},~{fpsr},~{flags}",
            "arguments": [{
                "llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                "value_kind": "dynamic",
            }],
        },
    }) == EXECUTOR.PORTAL_ABI_STACK_CALL
    stack_passthrough = {
        "abi": "direct", "qualifiers": "",
        "signature": "sret:{ i64, i64 }(i64,i64)",
        "template": "# ALT: oldinstr\\0A771:\\0A\\09call semantic_leaf\\0A"
                    "772:\\0A# ALT: padding\\0A..."
                    "# ALT: replacement\\0Apopcntq $2, $0\\0A",
        "constraints":
            "={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags}",
        "arguments": [
            {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
             "value_kind": "dynamic"},
            {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
             "value_kind": "dynamic"},
        ],
    }
    assert EXECUTOR.stack_passthrough_unary_call(stack_passthrough) == \
        ("semantic_leaf", 8)
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native",
        "semantic_descriptor": stack_passthrough,
    }) == EXECUTOR.PORTAL_ABI_STACK_PASSTHROUGH_UNARY_CALL
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "typed-frame",
            "signature": "sret:{ ptr, i64 }(ptr,ptr,ptr,ptr,i64)",
            "template": EXECUTOR.IRQ_STACK_CALL_TEMPLATE,
            "constraints": EXECUTOR.IRQ_STACK_CALL_CONSTRAINTS,
            "arguments": EXECUTOR.IRQ_STACK_CALL_ARGUMENTS,
        },
    }) == EXECUTOR.PORTAL_ABI_IRQ_STACK_CALL
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "qualifiers": "sideeffect",
            "signature": "sret:{ i64, ptr, i64 }(i32,i64,ptr,i64)",
            "template": EXECUTOR.PAGE_CLEAR_TEMPLATE,
            "constraints": EXECUTOR.PAGE_CLEAR_CONSTRAINTS,
            "arguments": EXECUTOR.PAGE_CLEAR_ARGUMENTS,
        },
    }) == EXECUTOR.PORTAL_ABI_PAGE_CLEAR
    assert EXECUTOR.portal_abi({
        "direction": "bpf-to-native", "semantic_descriptor": {
            "abi": "direct", "qualifiers": "sideeffect",
            "signature": "sret:{ i64, ptr, i64 }(i32,i64,ptr,i64)",
            "template": EXECUTOR.USER_CLEAR_TEMPLATE,
            "constraints": EXECUTOR.USER_CLEAR_CONSTRAINTS,
            "arguments": [
                {"llvm_prefix": "i32", "type": "i32", "value": "0",
                 "value_kind": "constant"},
                {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                 "value_kind": "dynamic"},
                {"llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
                 "value_kind": "dynamic"},
                {"llvm_prefix": "i64", "type": "i64", "value": "dynamic",
                 "value_kind": "dynamic"},
            ],
        },
    }) == EXECUTOR.PORTAL_ABI_USER_CLEAR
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
        EXECUTOR.interpreter_source(
            {0x95, 0xFF}, 32768, 16, 100000, 175,
            0x5489b5af890bde14)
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

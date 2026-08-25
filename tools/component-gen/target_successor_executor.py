#!/usr/bin/env python3
"""Generate and semantically close the policy-free successor BPF executor.

The executor is a bootstrap mechanism, not an OS implementation.  Its opcode
surface is generated from the authenticated tinyconfig BPF image.  All memory,
indirect-control and native-portal operations are checked against successor
owned resource/portal tables at run time; policy remains in canonical BPF.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence

import source_component
import target_component_graph
import target_koperation_closure
import target_source_closure
import target_successor_verifier
import whole_image
import whole_image_pages


FORMAT_VERSION = 1
RIGHT_READ = 1
RIGHT_WRITE = 2
RIGHT_EXECUTE = 4
PORTAL_ABI_DIRECT = 0
PORTAL_ABI_DYNAMIC_GS_LOAD64 = 1
PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE = 2


class ExecutorError(ValueError):
    pass


def fail(message: str) -> None:
    raise ExecutorError(message)


def authenticated_input(directory: pathlib.Path, name: str, kind: str) \
        -> tuple[dict[str, Any], str]:
    path = directory / name
    manifest = target_source_closure.load_canonical(path)
    if (manifest.get("artifact_kind") != kind or
            manifest.get("format_version") != FORMAT_VERSION or
            manifest.get("counts", {}).get("unknown") != 0 or
            manifest.get("counts", {}).get("native_fallback") != 0):
        fail(f"authenticated input is incomplete: {name}")
    return manifest, source_component.sha256_file(path)


def portal_records(directory: pathlib.Path,
                   manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    path = directory / "portal-table.ndjson"
    artifact = manifest.get("artifacts", {}).get(path.name)
    if (not isinstance(artifact, dict) or artifact.get("file") != path.name or
            artifact.get("sha256") != source_component.sha256_file(path) or
            artifact.get("bytes") != path.stat().st_size):
        fail("executor portal table identity differs")
    return target_component_graph.load_records(path, artifact.get("records"))


def portal_abi(portal: Mapping[str, Any]) -> int:
    descriptor = portal.get("semantic_descriptor")
    if portal.get("direction") != "bpf-to-native" or descriptor is None:
        return PORTAL_ABI_DIRECT
    if not isinstance(descriptor, Mapping):
        fail("portal semantic descriptor is malformed")
    arguments = descriptor.get("arguments")
    constraints = descriptor.get("constraints")
    if (arguments is None and constraints is None and
            descriptor.get("template") is None):
        return PORTAL_ABI_DIRECT
    if (not isinstance(arguments, list) or
            not all(isinstance(argument, dict) for argument in arguments) or
            not isinstance(constraints, str)):
        fail("portal semantic descriptor is malformed")
    consuming = target_koperation_closure.inline_consuming_constraints(
        constraints)
    if len(consuming) != len(arguments):
        fail("portal semantic descriptor constraint arity differs")
    if (descriptor.get("abi") == "direct" and
            descriptor.get("signature") == "i64(ptr)" and
            ((descriptor.get("template") == "movq %gs:${1:a}, $0" and
              constraints == "=r,i,~{dirflag},~{fpsr},~{flags}" and
              arguments == [{
                "llvm_prefix": "ptr", "type": "ptr", "value": "dynamic",
                "value_kind": "dynamic",
              }]) or
             (descriptor.get("template") == "movq %gs:$1, $0" and
              constraints == "=r,*m,~{dirflag},~{fpsr},~{flags}" and
              arguments == [{
                "llvm_prefix": "ptr elementtype(i64)", "type": "ptr",
                "value": "dynamic", "value_kind": "dynamic",
              }]))):
        return PORTAL_ABI_DYNAMIC_GS_LOAD64
    dynamic_immediate = any(
        argument.get("value_kind") == "dynamic" and constraint == "i"
        for argument, constraint in zip(arguments, consuming))
    if not dynamic_immediate:
        return PORTAL_ABI_DIRECT
    return PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE


def observed_opcodes(profile: Mapping[str, Any]) -> set[int]:
    values = profile.get("opcodes")
    if not isinstance(values, dict) or not values:
        fail("verifier opcode profile is absent")
    result: set[int] = set()
    for key, count in values.items():
        if (not isinstance(key, str) or not key.startswith("0x") or
                not isinstance(count, int) or count <= 0):
            fail("verifier opcode profile is malformed")
        try:
            opcode = int(key, 16)
        except ValueError:
            fail("verifier opcode profile contains a malformed opcode")
        if not 0 <= opcode <= 255 or opcode in result:
            fail("verifier opcode profile contains a duplicate opcode")
        result.add(opcode)
    return result


def interpreter_source(opcodes: set[int], stack_bytes: int,
                       max_call_depth: int, max_steps: int) -> str:
    if stack_bytes < 512 or stack_bytes & 7:
        fail("successor executor stack frame size is invalid")
    if not 1 <= max_call_depth <= 64 or max_steps < 1:
        fail("successor executor bounds are invalid")
    authority_tag = int(
        target_successor_verifier.RUNTIME_AUTHORITY_PROFILE.removeprefix(
            "sha256:")[:16], 16)

    cases = {
        0x05: "pc = branch(pc, off);",
        0x07: "r[dst] += (u64)(s64)imm; pc += 8;",
        0x0F: "r[dst] += r[src]; pc += 8;",
        0x15: "pc = r[dst] == (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x18: "if (fetch(ctx, pc + 8, next)) return BAD_EXEC; value = (u32)imm | ((u64)get32(next + 4) << 32); if (src == PERCPU_LDDW_SRC) { if (percpu_lddw(ctx, value, &value)) FAIL(BAD_MEMORY); } else if (src != 0) FAIL(BAD_OPCODE); r[dst] = value; pc += 16;",
        0x1D: "pc = r[dst] == r[src] ? branch(pc, off) : pc + 8;",
        0x1F: "r[dst] -= r[src]; pc += 8;",
        0x25: "pc = r[dst] > (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x27: "r[dst] *= (u64)(s64)imm; pc += 8;",
        0x2D: "pc = r[dst] > r[src] ? branch(pc, off) : pc + 8;",
        0x2F: "r[dst] *= r[src]; pc += 8;",
        0x37: "value = (u64)(s64)imm; if (!value) return BAD_DIVIDE; r[dst] /= value; pc += 8;",
        0x3D: "pc = r[dst] >= r[src] ? branch(pc, off) : pc + 8;",
        0x3F: "if (!r[src]) return BAD_DIVIDE; r[dst] /= r[src]; pc += 8;",
        0x47: "r[dst] |= (u64)(s64)imm; pc += 8;",
        0x4F: "r[dst] |= r[src]; pc += 8;",
        0x55: "pc = r[dst] != (u64)(s64)imm ? branch(pc, off) : pc + 8;",
        0x57: "r[dst] &= (u64)(s64)imm; pc += 8;",
        0x5D: "pc = r[dst] != r[src] ? branch(pc, off) : pc + 8;",
        0x5F: "r[dst] &= r[src]; pc += 8;",
        0x61: "if (load(ctx, r[src], off, &value, 4)) return BAD_MEMORY; r[dst] = (u32)value; pc += 8;",
        0x63: "value = (u32)r[src]; if (store(ctx, r[dst], off, value, 4)) return BAD_MEMORY; pc += 8;",
        0x65: "pc = (s64)r[dst] > (s64)imm ? branch(pc, off) : pc + 8;",
        0x67: "r[dst] <<= (u32)imm & 63; pc += 8;",
        0x69: "if (load(ctx, r[src], off, &value, 2)) return BAD_MEMORY; r[dst] = (u16)value; pc += 8;",
        0x6B: "value = (u16)r[src]; if (store(ctx, r[dst], off, value, 2)) return BAD_MEMORY; pc += 8;",
        0x6D: "pc = (s64)r[dst] > (s64)r[src] ? branch(pc, off) : pc + 8;",
        0x6F: "r[dst] <<= r[src] & 63; pc += 8;",
        0x71: "if (load(ctx, r[src], off, &value, 1)) return BAD_MEMORY; r[dst] = (u8)value; pc += 8;",
        0x73: "value = (u8)r[src]; if (store(ctx, r[dst], off, value, 1)) return BAD_MEMORY; pc += 8;",
        0x77: "r[dst] >>= (u32)imm & 63; pc += 8;",
        0x79: "if (load(ctx, r[src], off, &value, 8)) return BAD_MEMORY; r[dst] = value; pc += 8;",
        0x7B: "if (store(ctx, r[dst], off, r[src], 8)) return BAD_MEMORY; pc += 8;",
        0x7D: "pc = (s64)r[dst] >= (s64)r[src] ? branch(pc, off) : pc + 8;",
        0x7F: "r[dst] >>= r[src] & 63; pc += 8;",
        0x85: "status = call_instruction(ctx, r, &pc, src, imm); if (status) goto done;",
        0x87: "r[dst] = (u64)-(s64)r[dst]; pc += 8;",
        0x8D: "if (imm < 0 || imm > 9) FAIL(BAD_CALL); status = enter(ctx, r, &pc, r[(u32)imm]); if (status) goto done;",
        0x95: "status = leave(ctx, r, &pc, base_depth); if (status == FINISHED) { out->value = r[0]; status = OK; goto done; } if (status) goto done;",
        0x97: "value = (u64)(s64)imm; if (!value) return BAD_DIVIDE; r[dst] %= value; pc += 8;",
        0x9F: "if (!r[src]) return BAD_DIVIDE; r[dst] %= r[src]; pc += 8;",
        0xA7: "r[dst] ^= (u64)(s64)imm; pc += 8;",
        0xAF: "r[dst] ^= r[src]; pc += 8;",
        0xB7: "r[dst] = (u64)(s64)imm; pc += 8;",
        0xBF: "r[dst] = r[src]; pc += 8;",
        0xC7: "r[dst] = (u64)((s64)r[dst] >> ((u32)imm & 63)); pc += 8;",
        0xCF: "r[dst] = (u64)((s64)r[dst] >> (r[src] & 63)); pc += 8;",
        0xDC: "if (imm == 16) r[dst] = swap16((u16)r[dst]); else if (imm == 32) r[dst] = swap32((u32)r[dst]); else if (imm == 64) r[dst] = swap64(r[dst]); else return BAD_OPCODE; pc += 8;",
    }
    unsupported = opcodes - set(cases) - {0x00}
    if unsupported:
        fail("successor executor lacks observed opcode semantics: " +
             ",".join(f"0x{value:02x}" for value in sorted(unsupported)))
    if 0x00 in opcodes and 0x18 not in opcodes:
        fail("BPF continuation opcode exists without LDDW")
    for opcode, body in tuple(cases.items()):
        for error in ("BAD_EXEC", "BAD_MEMORY", "BAD_OPCODE", "BAD_CALL",
                      "BAD_PORTAL", "BAD_DIVIDE"):
            body = body.replace(f"return {error};", f"FAIL({error});")
        cases[opcode] = body
    emitted = "\n".join(
        f"        case 0x{opcode:02x}: {cases[opcode]} break;"
        for opcode in sorted(opcodes - {0x00}))
    register_write_opcodes = opcodes & target_successor_verifier.REGISTER_WRITES
    write_cases = "\n".join(
        f"    case 0x{opcode:02x}:" for opcode in sorted(register_write_opcodes))
    return f"""\
/* Generated from the authenticated tinyconfig canonical-BPF opcode profile. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef long long s64;

enum {{ RIGHT_R = {RIGHT_READ}, RIGHT_W = {RIGHT_WRITE}, RIGHT_X = {RIGHT_EXECUTE} }};
enum {{ RESOURCE_ANY = 0, RESOURCE_BPF_CODE = 1, RESOURCE_NATIVE_CODE = 2,
        RESOURCE_DATA = 3, RESOURCE_STACK = 4, RESOURCE_PORTAL_TABLE = 5,
        RESOURCE_CONTEXT = 6, RESOURCE_PAGE_TABLE = 7,
        RESOURCE_ALLOCATOR_STATE = 8, RESOURCE_FREE_PAGE = 9 }};
enum {{ OK = 0, FINISHED = 1, BAD_ARGUMENT = -1, BAD_EXEC = -2,
        BAD_MEMORY = -3, BAD_OPCODE = -4, BAD_CALL = -5,
        BAD_PORTAL = -6, BAD_DIVIDE = -7, OUT_OF_FUEL = -8 }};
enum {{ PORTAL_BPF_TO_NATIVE = 1, PORTAL_NATIVE_TO_BPF = 2 }};
enum {{ PORTAL_ABI_DIRECT = {PORTAL_ABI_DIRECT},
        PORTAL_ABI_DYNAMIC_GS_LOAD64 = {PORTAL_ABI_DYNAMIC_GS_LOAD64},
        PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE =
            {PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE} }};
enum {{ STACK_FRAME_BYTES = {stack_bytes}, MAX_CALL_DEPTH = {max_call_depth},
        MAX_EXECUTOR_STEPS = {max_steps},
        PERCPU_LDDW_SRC = {target_successor_verifier.PERCPU_LDDW_SRC_REG} }};

struct ebpfos_successor_resource {{
    u64 virtual_start;
    u64 bytes;
    u8 *host_start;
    u64 epoch;
    u32 rights;
    u32 kind;
}};

struct ebpfos_successor_portal {{
    u64 target;
    u64 descriptor_identity_low;
    u32 index;
    u32 direction;
    u32 abi;
    u32 reserved;
}};

struct ebpfos_successor_call_frame {{
    u64 return_pc;
    u64 r6;
    u64 r7;
    u64 r8;
    u64 r9;
    u64 r10;
}};

struct ebpfos_successor_context {{
    struct ebpfos_successor_resource *resources;
    struct ebpfos_successor_portal *portals;
    u64 resource_count;
    u64 portal_count;
    u64 epoch;
    u64 runtime_authority_profile;
    u64 stack_virtual_start;
    u64 stack_bytes;
    u64 fuel;
    u32 depth;
    u32 active;
    u64 percpu_template_start;
    u64 percpu_instance_start;
    u64 percpu_bytes;
    u64 percpu_delta;
    u64 gdt_address;
    u64 tss_address;
    u64 gdt_limit;
    u64 tss_selector;
    u64 executed_steps;
    u64 portal_invocations;
    u64 last_portal;
    u64 last_portal_identity_low;
    u64 data_loads;
    u64 data_stores;
    u64 last_load_address;
    u64 last_load_resource_index;
    u64 last_load_bytes;
    u64 last_store_address;
    u64 last_store_resource_index;
    u64 last_store_before;
    u64 last_store_after;
    u64 last_store_bytes;
    struct ebpfos_successor_call_frame calls[MAX_CALL_DEPTH];
}};

struct ebpfos_successor_invocation {{ u64 arguments[5]; u64 value; }};
struct ebpfos_successor_native_frame {{
    u64 rax, rdi, rsi, rdx, rcx, r8, r9, rip;
}};

struct ebpfos_successor_verifier_job {{
    u64 program;
    u64 program_bytes;
    u64 portal_count;
    u64 stack_bytes;
    u64 max_steps;
    u32 max_call_depth;
    u32 reserved;
    u64 runtime_authority_profile;
    u64 percpu_template_start;
    u64 percpu_bytes;
}};

static u16 get16(const u8 *p) {{ return (u16)p[0] | (u16)p[1] << 8; }}
static u32 get32(const u8 *p) {{
    return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}}
static u64 branch(u64 pc, short off) {{ return pc + 8 + (s64)off * 8; }}
static u16 swap16(u16 x) {{ return (u16)((x << 8) | (x >> 8)); }}
static u32 swap32(u32 x) {{ return __builtin_bswap32(x); }}
static u64 swap64(u64 x) {{ return __builtin_bswap64(x); }}

static int writes_register(u8 code)
{{
    switch (code) {{
{write_cases}
        return 1;
    default:
        return 0;
    }}
}}

static u8 *resolve_with_index(struct ebpfos_successor_context *ctx,
                              u64 address, u64 bytes, u32 rights, u32 kind,
                              u64 *resource_index)
{{
    u64 low = 0;
    u64 high = ctx->resource_count;
    if (!bytes || address + bytes < address)
        return (u8 *)0;
    while (low < high) {{
        u64 middle = low + (high - low) / 2;
        struct ebpfos_successor_resource *r = &ctx->resources[middle];
        u64 offset;
        if (address < r->virtual_start) {{
            high = middle;
            continue;
        }}
        offset = address - r->virtual_start;
        if (offset >= r->bytes) {{
            low = middle + 1;
            continue;
        }}
        if (bytes > r->bytes - offset || r->epoch != ctx->epoch ||
            (r->rights & rights) != rights ||
            (kind != RESOURCE_ANY && r->kind != kind))
            return (u8 *)0;
        if (resource_index) *resource_index = middle;
        return r->host_start + offset;
    }}
    return (u8 *)0;
}}

static u8 *resolve(struct ebpfos_successor_context *ctx, u64 address,
                   u64 bytes, u32 rights, u32 kind)
{{
    return resolve_with_index(ctx, address, bytes, rights, kind, (u64 *)0);
}}

static int percpu_lddw(struct ebpfos_successor_context *ctx, u64 template,
                       u64 *instance)
{{
    u64 offset;
    if (!ctx->percpu_bytes || template < ctx->percpu_template_start)
        return BAD_MEMORY;
    offset = template - ctx->percpu_template_start;
    if (offset >= ctx->percpu_bytes ||
        ctx->percpu_instance_start + offset < ctx->percpu_instance_start)
        return BAD_MEMORY;
    *instance = ctx->percpu_instance_start + offset;
    return OK;
}}

static int fetch(struct ebpfos_successor_context *ctx, u64 pc, u8 out[8])
{{
    u8 *source = resolve(
        ctx, pc, 8, RIGHT_R | RIGHT_X, RESOURCE_BPF_CODE);
    u32 i;
    if (!source || (pc & 7)) return BAD_EXEC;
    for (i = 0; i != 8; ++i) out[i] = source[i];
    return OK;
}}

static int load(struct ebpfos_successor_context *ctx, u64 base, short offset,
                u64 *value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index;
    u8 *source;
    u32 i;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    source = resolve_with_index(ctx, address, bytes, RIGHT_R, RESOURCE_ANY,
                                &resource_index);
    if (!source) return BAD_MEMORY;
    *value = 0;
    for (i = 0; i != bytes; ++i) *value |= (u64)source[i] << (8 * i);
    ++ctx->data_loads;
    ctx->last_load_address = address;
    ctx->last_load_resource_index = resource_index;
    ctx->last_load_bytes = bytes;
    return OK;
}}

static int store(struct ebpfos_successor_context *ctx, u64 base, short offset,
                 u64 value, u32 bytes)
{{
    u64 address = base + (s64)offset;
    u64 resource_index, before = 0, after = 0;
    u8 *destination;
    u32 i;
    if (((s64)offset < 0 && address > base) ||
        ((s64)offset >= 0 && address < base)) return BAD_MEMORY;
    destination = resolve_with_index(ctx, address, bytes, RIGHT_W,
                                     RESOURCE_ANY, &resource_index);
    if (!destination) return BAD_MEMORY;
    for (i = 0; i != bytes; ++i)
        before |= (u64)destination[i] << (8 * i);
    for (i = 0; i != bytes; ++i) destination[i] = (u8)(value >> (8 * i));
    for (i = 0; i != bytes; ++i)
        after |= (u64)destination[i] << (8 * i);
    ++ctx->data_stores;
    ctx->last_store_address = address;
    ctx->last_store_resource_index = resource_index;
    ctx->last_store_before = before;
    ctx->last_store_after = after;
    ctx->last_store_bytes = bytes;
    return OK;
}}

static int bpf_executable(struct ebpfos_successor_context *ctx, u64 target)
{{ return resolve(ctx, target, 8, RIGHT_R | RIGHT_X,
                  RESOURCE_BPF_CODE) ? OK : BAD_EXEC; }}

static int native_executable(struct ebpfos_successor_context *ctx, u64 target)
{{ return resolve(ctx, target, 1, RIGHT_R | RIGHT_X,
                  RESOURCE_NATIVE_CODE) ? OK : BAD_EXEC; }}

static int clear_stack_frame(struct ebpfos_successor_context *ctx, u32 frame)
{{
    u8 *destination = resolve(
        ctx, ctx->stack_virtual_start + (u64)frame * STACK_FRAME_BYTES,
        STACK_FRAME_BYTES, RIGHT_R | RIGHT_W, RESOURCE_STACK);
    u32 i;
    if (!destination) return BAD_MEMORY;
    for (i = 0; i != STACK_FRAME_BYTES; ++i) destination[i] = 0;
    return OK;
}}

static int enter(struct ebpfos_successor_context *ctx, u64 r[11], u64 *pc,
                 u64 target)
{{
    struct ebpfos_successor_call_frame *frame;
    if (ctx->depth >= MAX_CALL_DEPTH || bpf_executable(ctx, target) ||
        (u64)(ctx->depth + 2) * STACK_FRAME_BYTES > ctx->stack_bytes)
        return BAD_CALL;
    if (clear_stack_frame(ctx, ctx->depth + 1)) return BAD_MEMORY;
    frame = &ctx->calls[ctx->depth];
    frame->return_pc = *pc + 8;
    frame->r6 = r[6]; frame->r7 = r[7]; frame->r8 = r[8];
    frame->r9 = r[9]; frame->r10 = r[10];
    ++ctx->depth;
    r[10] = ctx->stack_virtual_start +
            (u64)(ctx->depth + 1) * STACK_FRAME_BYTES;
    *pc = target;
    return OK;
}}

static int leave(struct ebpfos_successor_context *ctx, u64 r[11], u64 *pc,
                 u32 base_depth)
{{
    struct ebpfos_successor_call_frame *frame;
    u32 i;
    if (ctx->depth == base_depth) return FINISHED;
    frame = &ctx->calls[--ctx->depth];
    *pc = frame->return_pc;
    r[6] = frame->r6; r[7] = frame->r7; r[8] = frame->r8;
    r[9] = frame->r9; r[10] = frame->r10;
    for (i = 1; i <= 5; ++i) r[i] = 0;
    return OK;
}}

typedef u64 (*native_portal_fn)(u64, u64, u64, u64, u64);

__attribute__((section(".text.successor.executor"), used))
static u64 successor_koperation_dynamic_gs_load64(u64 template_address)
{{
    u64 value;
    __asm__("movq %%gs:(%1), %0"
            : "=r"(value) : "r"(template_address));
    return value;
}}

static int invoke_portal(struct ebpfos_successor_context *ctx, u64 r[11],
                         u32 index)
{{
    struct ebpfos_successor_portal *portal;
    native_portal_fn invoke;
    u64 offset, template_address;
    if (index >= ctx->portal_count) return BAD_PORTAL;
    portal = &ctx->portals[index];
    if (portal->index != index || portal->direction != PORTAL_BPF_TO_NATIVE ||
        portal->reserved || native_executable(ctx, portal->target))
        return BAD_PORTAL;
    if (portal->abi == PORTAL_ABI_DIRECT) {{
        invoke = (native_portal_fn)(unsigned long)portal->target;
        r[0] = invoke(r[1], r[2], r[3], r[4], r[5]);
    }} else if (portal->abi == PORTAL_ABI_DYNAMIC_GS_LOAD64) {{
        if (ctx->percpu_bytes < 8 || r[1] < ctx->percpu_instance_start ||
            r[1] - ctx->percpu_instance_start > ctx->percpu_bytes - 8 ||
            !resolve(ctx, r[1], 8, RIGHT_R, RESOURCE_ANY))
            return BAD_MEMORY;
        offset = r[1] - ctx->percpu_instance_start;
        template_address = ctx->percpu_template_start + offset;
        if (template_address < ctx->percpu_template_start ||
            template_address + ctx->percpu_delta < template_address ||
            template_address + ctx->percpu_delta != r[1])
            return BAD_MEMORY;
        r[0] = successor_koperation_dynamic_gs_load64(template_address);
    }} else {{
        return BAD_PORTAL;
    }}
    ++ctx->portal_invocations;
    ctx->last_portal = index;
    ctx->last_portal_identity_low = portal->descriptor_identity_low;
    return OK;
}}

static int call_instruction(struct ebpfos_successor_context *ctx, u64 r[11],
                            u64 *pc, u8 source, int immediate)
{{
    int status;
    if (source == 15) {{
        if (immediate < 0) return BAD_PORTAL;
        status = invoke_portal(ctx, r, (u32)immediate);
        if (!status) *pc += 8;
        return status;
    }}
    if (source != 1) return BAD_CALL;
    return enter(ctx, r, pc, *pc + 8 + (s64)immediate * 8);
}}

static int run(struct ebpfos_successor_context *ctx, u64 entry,
               struct ebpfos_successor_invocation *out, u32 nested)
{{
    u64 r[11] = {{0}};
    u64 pc = entry, value = 0;
    u8 instruction[8], next[8];
    u32 i, base_depth, saved_depth;
    int status;
    if (!ctx || !out || (!nested && ctx->active) ||
        ctx->active >= MAX_CALL_DEPTH || !ctx->resources || !ctx->portals ||
        ctx->runtime_authority_profile != 0x{authority_tag:016x}ULL ||
        !ctx->fuel || ctx->fuel > MAX_EXECUTOR_STEPS ||
        (u64)(ctx->depth + 1 + (nested != 0)) * STACK_FRAME_BYTES >
            ctx->stack_bytes ||
        !resolve(ctx, ctx->stack_virtual_start, ctx->stack_bytes,
                 RIGHT_R | RIGHT_W, RESOURCE_STACK)) return BAD_ARGUMENT;
    saved_depth = ctx->depth;
    if (nested) ++ctx->depth;
    base_depth = ctx->depth;
    if (clear_stack_frame(ctx, base_depth)) {{
        ctx->depth = saved_depth;
        return BAD_MEMORY;
    }}
    ++ctx->active;
    for (i = 0; i != 5; ++i) r[i + 1] = out->arguments[i];
    r[10] = ctx->stack_virtual_start +
            (u64)(base_depth + 1) * STACK_FRAME_BYTES;
    while (ctx->fuel--) {{
        u8 code, registers, dst, src;
        short off;
        int imm;
        if (fetch(ctx, pc, instruction)) {{ status = BAD_EXEC; goto done; }}
        code = instruction[0]; registers = instruction[1];
        dst = registers & 15; src = registers >> 4;
        off = (short)get16(instruction + 2); imm = (int)get32(instruction + 4);
        if (dst > 10 || src > 15 || (dst == 10 && writes_register(code))) {{
            status = BAD_OPCODE; goto done;
        }}
        ++ctx->executed_steps;
#define FAIL(error) do {{ status = (error); goto done; }} while (0)
        switch (code) {{
{emitted}
        default: status = BAD_OPCODE; goto done;
        }}
#undef FAIL
    }}
    status = OUT_OF_FUEL;
done:
    ctx->depth = saved_depth;
    --ctx->active;
    return status;
}}

__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_context_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_ud_fallback_pointer;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_entry_target;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_contexts[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_stack_lows[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_cpu_stack_highs[4];
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_entry;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_jobs;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_verifier_job_count;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_fuel;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_portal;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_descriptor_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_idle_portal;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_idle_descriptor_identity_low;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_address;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_resource_index;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_bytes;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_component_probe_store_or_mask;
__attribute__((section(".data.successor.executor"), used))
u64 __ebpfos_successor_publication_cpu_flags[4];

__asm__(
".pushsection .text.successor.root,\\042ax\\042,@progbits\\n"
".balign 16\\n"
".globl __ebpfos_successor_ud_root_entry\\n"
".type __ebpfos_successor_ud_root_entry,@function\\n"
"__ebpfos_successor_ud_root_entry:\\n"
"cld\\n"
"pushq %r9\\n"
"pushq %r8\\n"
"pushq %rcx\\n"
"pushq %rdx\\n"
"pushq %rsi\\n"
"pushq %rdi\\n"
"pushq %rax\\n"
"xorq %rdi, %rdi\\n"
"movq %rsp, %rsi\\n"
"call __ebpfos_successor_native_portal_trap\\n"
"testl %eax, %eax\\n"
"jne 1f\\n"
"popq %rax\\n"
"popq %rdi\\n"
"popq %rsi\\n"
"popq %rdx\\n"
"popq %rcx\\n"
"popq %r8\\n"
"popq %r9\\n"
"iretq\\n"
"1:\\n"
"popq %rax\\n"
"popq %rdi\\n"
"popq %rsi\\n"
"popq %rdx\\n"
"popq %rcx\\n"
"popq %r8\\n"
"popq %r9\\n"
"jmpq *__ebpfos_successor_ud_fallback_pointer(%rip)\\n"
".size __ebpfos_successor_ud_root_entry, .-__ebpfos_successor_ud_root_entry\\n"
".balign 16\\n"
".globl __ebpfos_successor_cpu_root_entry\\n"
".type __ebpfos_successor_cpu_root_entry,@function\\n"
"__ebpfos_successor_cpu_root_entry:\\n"
"cld\\n"
"subq $64, %rsp\\n"
"movq %rdi, 16(%rsp)\\n"
"movq %rsp, %rdi\\n"
"call context_for_stack\\n"
"testq %rax, %rax\\n"
"jz 9f\\n"
"movq %rax, %rdi\\n"
"movq 128(%rdi), %r9\\n"
"movw %r9w, 0(%rsp)\\n"
"movq 112(%rdi), %r8\\n"
"movq %r8, 2(%rsp)\\n"
"lgdtq 0(%rsp)\\n"
"movq 136(%rdi), %rax\\n"
"ltr %ax\\n"
"movq 104(%rdi), %r8\\n"
"movl $0xc0000101, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"movq 16(%rsp), %rdi\\n"
"call __ebpfos_successor_cpu_component_probe\\n"
"movq 16(%rsp), %rdi\\n"
"leaq __ebpfos_successor_publication_cpu_flags(%rip), %rdx\\n"
"cmpl $-8, %eax\\n"
"jne 8f\\n"
"movq $2, (%rdx,%rdi,8)\\n"
"jmp 7f\\n"
"8: movq $-1, (%rdx,%rdi,8)\\n"
"7:\\n"
"addq $64, %rsp\\n"
"9: hlt\\n"
"jmp 9b\\n"
".size __ebpfos_successor_cpu_root_entry, .-__ebpfos_successor_cpu_root_entry\\n"
".popsection\\n");

/* This one-page bridge is emitted from the same authenticated semantic unit as
 * the universal executor.  The donor may execute its direct-map alias before
 * handoff; the successor maps the same physical page at the same alias. */
__asm__(
".pushsection .text.successor.handoff,\\042ax\\042,@progbits\\n"
".balign 16\\n"
".globl __ebpfos_successor_handoff_preflight\\n"
".type __ebpfos_successor_handoff_preflight,@function\\n"
"__ebpfos_successor_handoff_preflight:\\n"
"movq %rsp, %r10\\n"
"movq %cr3, %r11\\n"
"movq %rsi, %cr3\\n"
"movq %rdx, %rsp\\n"
"subq $128, %rsp\\n"
"sidtq 0(%rsp)\\n"
"movw $4095, 16(%rsp)\\n"
"movq %rcx, 18(%rsp)\\n"
"movq %r8, 32(%rsp)\\n"
"movq %rdx, 40(%rsp)\\n"
"movq %r10, 56(%rsp)\\n"
"movq %r11, 64(%rsp)\\n"
"movq %r9, 72(%rsp)\\n"
"movq %rdi, 80(%rsp)\\n"
"movl $0xc0000082, %ecx\\n"
"rdmsr\\n"
"movl %eax, 48(%rsp)\\n"
"movl %edx, 52(%rsp)\\n"
"lidtq 16(%rsp)\\n"
"movq 32(%rsp), %r9\\n"
"movl %r9d, %eax\\n"
"shrq $32, %r9\\n"
"movl %r9d, %edx\\n"
"wrmsr\\n"
"movq %cr3, %rax\\n"
"cmpq %rsi, %rax\\n"
"jne 1f\\n"
"sidtq 88(%rsp)\\n"
"cmpw $4095, 88(%rsp)\\n"
"jne 1f\\n"
"movq 18(%rsp), %r9\\n"
"cmpq %r9, 90(%rsp)\\n"
"jne 1f\\n"
"rdmsr\\n"
"shlq $32, %rdx\\n"
"orq %rdx, %rax\\n"
"cmpq 32(%rsp), %rax\\n"
"jne 1f\\n"
"leaq 80(%rsp), %rax\\n"
"addq $48, %rax\\n"
"cmpq 40(%rsp), %rax\\n"
"jne 1f\\n"
"movq 80(%rsp), %rdi\\n"
"callq *72(%rsp)\\n"
"cmpl $-8, %eax\\n"
"je 3f\\n"
"movslq %eax, %r9\\n"
"jmp 2f\\n"
"3:\\n"
"movabsq $0x45425046484f4631, %r9\\n"
"xorq 80(%rsp), %r9\\n"
"jmp 2f\\n"
"1: xorq %r9, %r9\\n"
"2: movl 48(%rsp), %eax\\n"
"movl 52(%rsp), %edx\\n"
"movl $0xc0000082, %ecx\\n"
"wrmsr\\n"
"lidtq 0(%rsp)\\n"
"movq 64(%rsp), %r11\\n"
"movq 56(%rsp), %r10\\n"
"movq %r11, %cr3\\n"
"movq %r10, %rsp\\n"
"movq %r9, %rax\\n"
"retq\\n"
".size __ebpfos_successor_handoff_preflight, .-__ebpfos_successor_handoff_preflight\\n"
".balign 16\\n"
".globl __ebpfos_successor_handoff_publish\\n"
".type __ebpfos_successor_handoff_publish,@function\\n"
"__ebpfos_successor_handoff_publish:\\n"
"cli\\n"
"movq %rsi, %cr3\\n"
"movq %rdx, %rsp\\n"
"subq $32, %rsp\\n"
"movw $4095, 0(%rsp)\\n"
"movq %rcx, 2(%rsp)\\n"
"lidtq 0(%rsp)\\n"
"addq $32, %rsp\\n"
"movl $0xc0000082, %ecx\\n"
"movl %r8d, %eax\\n"
"shrq $32, %r8\\n"
"movl %r8d, %edx\\n"
"wrmsr\\n"
"leaq __ebpfos_successor_publication_cpu_flags(%rip), %rax\\n"
"movq $1, (%rax,%rdi,8)\\n"
"jmpq *%r9\\n"
".size __ebpfos_successor_handoff_publish, .-__ebpfos_successor_handoff_publish\\n"
".popsection\\n");

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_root_executor(struct ebpfos_successor_context *ctx,
                                     u64 entry,
                                     struct ebpfos_successor_invocation *out)
{{ return run(ctx, entry, out, 0); }}

static int successor_reverify(struct ebpfos_successor_context *ctx)
{{
    struct ebpfos_successor_verifier_job *jobs;
    struct ebpfos_successor_invocation verification = {{ {{0}}, 0 }};
    u64 index;
    int status;
    if (!ctx || !__ebpfos_successor_verifier_job_count)
        return BAD_ARGUMENT;
    jobs = (struct ebpfos_successor_verifier_job *)resolve(
        ctx, __ebpfos_successor_verifier_jobs,
        __ebpfos_successor_verifier_job_count * sizeof(*jobs),
        RIGHT_R, RESOURCE_DATA);
    if (!jobs) return BAD_MEMORY;
    for (index = 0; index < __ebpfos_successor_verifier_job_count; ++index) {{
        ctx->fuel = MAX_EXECUTOR_STEPS;
        verification.arguments[0] =
            __ebpfos_successor_verifier_jobs + index * sizeof(*jobs);
        verification.value = 0;
        status = run(ctx, __ebpfos_successor_verifier_entry,
                     &verification, 0);
        if (status || verification.value) return status ? status : BAD_EXEC;
    }}
    return OK;
}}

static u64 read_gs_base(void)
{{
    u32 low, high;
    __asm__ volatile("rdmsr" : "=a"(low), "=d"(high) : "c"(0xc0000101U));
    return (u64)low | (u64)high << 32;
}}

static void write_gs_base(u64 value)
{{
    u32 low = (u32)value, high = (u32)(value >> 32);
    __asm__ volatile("wrmsr" : : "c"(0xc0000101U), "a"(low), "d"(high)
                     : "memory");
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_cpu_component_probe(u64 cpu)
{{
    struct ebpfos_successor_invocation invocation = {{ {{0}}, 0 }};
    struct ebpfos_successor_context *ctx;
    u64 donor_gs;
    int status;
    if (cpu >= 4) return BAD_ARGUMENT;
    ctx = (struct ebpfos_successor_context *)(unsigned long)
        __ebpfos_successor_cpu_contexts[cpu];
    if (!ctx || ctx->active || ctx->depth) return BAD_ARGUMENT;
    status = successor_reverify(ctx);
    if (status) return status;
    if (!__ebpfos_successor_component_probe_fuel ||
        __ebpfos_successor_component_probe_fuel > MAX_EXECUTOR_STEPS ||
        __ebpfos_successor_component_probe_portal >= ctx->portal_count ||
        __ebpfos_successor_component_probe_idle_portal >= ctx->portal_count ||
        __ebpfos_successor_component_probe_idle_portal ==
            __ebpfos_successor_component_probe_portal ||
        !__ebpfos_successor_component_probe_store_address ||
        __ebpfos_successor_component_probe_store_resource_index >=
            ctx->resource_count ||
        (__ebpfos_successor_component_probe_store_bytes != 1 &&
         __ebpfos_successor_component_probe_store_bytes != 2 &&
         __ebpfos_successor_component_probe_store_bytes != 4 &&
         __ebpfos_successor_component_probe_store_bytes != 8) ||
        !__ebpfos_successor_component_probe_store_or_mask ||
        (__ebpfos_successor_component_probe_store_bytes != 8 &&
         __ebpfos_successor_component_probe_store_or_mask >=
            (1ULL << (8 *
             __ebpfos_successor_component_probe_store_bytes))))
        return BAD_ARGUMENT;
    ctx->executed_steps = 0;
    ctx->portal_invocations = 0;
    ctx->last_portal = (u64)-1;
    ctx->last_portal_identity_low = 0;
    ctx->data_loads = 0;
    ctx->data_stores = 0;
    ctx->last_load_address = 0;
    ctx->last_load_resource_index = (u64)-1;
    ctx->last_load_bytes = 0;
    ctx->last_store_address = 0;
    ctx->last_store_resource_index = (u64)-1;
    ctx->last_store_before = 0;
    ctx->last_store_after = 0;
    ctx->last_store_bytes = 0;
    donor_gs = read_gs_base();
    write_gs_base(ctx->percpu_delta);
    ctx->fuel = __ebpfos_successor_component_probe_fuel;
    status = run(ctx, __ebpfos_successor_cpu_entry_target, &invocation, 0);
    write_gs_base(donor_gs);
    if (status != OUT_OF_FUEL) return status;
    if (ctx->executed_steps != __ebpfos_successor_component_probe_fuel)
        return -20;
    if (ctx->portal_invocations != 2) return -21;
    if (ctx->last_portal != __ebpfos_successor_component_probe_idle_portal)
        return -22;
    if (ctx->last_portal_identity_low !=
        __ebpfos_successor_component_probe_idle_descriptor_identity_low)
        return -23;
    if (ctx->data_loads != 1 || ctx->data_stores != 1) return -24;
    if (ctx->last_load_address !=
        __ebpfos_successor_component_probe_store_address) return -25;
    if (ctx->last_store_address !=
        __ebpfos_successor_component_probe_store_address) return -26;
    if (ctx->last_load_resource_index !=
        __ebpfos_successor_component_probe_store_resource_index) return -27;
    if (ctx->last_store_resource_index !=
        __ebpfos_successor_component_probe_store_resource_index) return -28;
    if (ctx->last_load_bytes !=
        __ebpfos_successor_component_probe_store_bytes) return -29;
    if (ctx->last_store_bytes !=
        __ebpfos_successor_component_probe_store_bytes) return -30;
    if (ctx->last_store_after != (ctx->last_store_before |
        __ebpfos_successor_component_probe_store_or_mask)) return -31;
    return OUT_OF_FUEL;
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_cpu_bootstrap(struct ebpfos_successor_context *ctx,
                                    u64 entry,
                                    struct ebpfos_successor_invocation *out)
{{
    int status;
    if (!out) return BAD_ARGUMENT;
    status = successor_reverify(ctx);
    if (status) return status;
    ctx->fuel = MAX_EXECUTOR_STEPS;
    return run(ctx, entry, out, 0);
}}

__attribute__((section(".text.successor.executor"), used, noinline))
static struct ebpfos_successor_context *context_for_stack(u64 address)
{{
    u32 cpu;
    for (cpu = 0; cpu < 4; ++cpu)
        if (address >= __ebpfos_successor_cpu_stack_lows[cpu] &&
            address < __ebpfos_successor_cpu_stack_highs[cpu])
            return (struct ebpfos_successor_context *)(unsigned long)
                __ebpfos_successor_cpu_contexts[cpu];
    return (struct ebpfos_successor_context *)0;
}}

__attribute__((section(".text.successor.executor"), used))
int __ebpfos_successor_native_portal_trap(
        struct ebpfos_successor_context *ctx,
        struct ebpfos_successor_native_frame *frame)
{{
    struct ebpfos_successor_invocation invocation;
    struct ebpfos_successor_portal *portal;
    u8 *encoding;
    u32 index;
    int status;
    if (!frame) return BAD_ARGUMENT;
    if (!ctx) ctx = context_for_stack((u64)(unsigned long)frame);
    if (!ctx) return BAD_ARGUMENT;
    encoding = resolve(ctx, frame->rip, 6, RIGHT_R | RIGHT_X,
                       RESOURCE_NATIVE_CODE);
    if (!encoding || encoding[0] != 0x0f || encoding[1] != 0x0b)
        return BAD_PORTAL;
    index = get32(encoding + 2);
    if (index >= ctx->portal_count) return BAD_PORTAL;
    portal = &ctx->portals[index];
    if (portal->index != index || portal->direction != PORTAL_NATIVE_TO_BPF ||
        portal->abi != PORTAL_ABI_DIRECT || portal->reserved)
        return BAD_PORTAL;
    invocation.arguments[0] = frame->rdi;
    invocation.arguments[1] = frame->rsi;
    invocation.arguments[2] = frame->rdx;
    invocation.arguments[3] = frame->rcx;
    invocation.arguments[4] = frame->r8;
    invocation.value = 0;
    status = run(ctx, portal->target, &invocation, 1);
    if (status) return status;
    frame->rax = invocation.value;
    frame->rip += 6;
    return OK;
}}
"""


def semantic_families(semantics_path: pathlib.Path,
                      extension_paths: Sequence[pathlib.Path]) \
        -> tuple[list[dict[str, Any]], set[str]]:
    base = whole_image_pages.semantics(semantics_path)
    extension: list[dict[str, Any]] = []
    target_ids: set[str] = set()
    for path in extension_paths:
        values, identities = target_koperation_closure.target_semantics(
            path, {"families": [*base["families"], *extension]})
        extension.extend(values)
        target_ids.update(identities)
    return [*base["families"], *extension], target_ids


def generate(args: argparse.Namespace) -> dict[str, Any]:
    image_dir = pathlib.Path(args.successor_image).resolve()
    portal_dir = pathlib.Path(args.portals).resolve()
    verifier_dir = pathlib.Path(args.verifier).resolve()
    output = pathlib.Path(args.output).resolve()
    semantics_path = pathlib.Path(args.semantics).resolve()
    extension_paths = [pathlib.Path(value).resolve()
                       for value in args.semantic_extension]
    objdump = pathlib.Path(args.objdump).resolve()
    clang = source_component.tool(args.clang_x86)
    if not output.parent.is_dir() or output.exists():
        fail("executor output boundary is invalid")
    image, image_sha = authenticated_input(
        image_dir, "successor-load-image.manifest.json",
        "ebpfos-target-successor-load-image")
    portals, portal_sha = authenticated_input(
        portal_dir, "portal-closure.manifest.json",
        "ebpfos-target-successor-portal-closure")
    verifier, verifier_sha = authenticated_input(
        verifier_dir, "verifier-closure.manifest.json",
        "ebpfos-target-successor-verifier-closure")
    if (portals.get("inputs", {}).get("successor_image_manifest_sha256") !=
            image_sha or
            verifier.get("inputs", {}).get("successor_image_manifest_sha256") !=
            image_sha or
            verifier.get("inputs", {}).get("portal_manifest_sha256") != portal_sha):
        fail("executor inputs do not share one authenticated successor image")
    if (verifier.get("successor_reverification_ready") is not True or
            verifier.get("whole_image_fixed_profile_dataflow_verification_complete")
            is not True or
            verifier.get("runtime_authority_profile") !=
            target_successor_verifier.RUNTIME_AUTHORITY_PROFILE):
        fail("successor verifier has not closed the executor authority profile")
    portal_table = portal_records(portal_dir, portals)
    portal_abis = [portal_abi(value) for value in portal_table]
    profile_path = verifier_dir / "verifier-profile.json"
    artifact = verifier.get("artifacts", {}).get(profile_path.name)
    if (not isinstance(artifact, dict) or
            artifact.get("sha256") != source_component.sha256_file(profile_path) or
            artifact.get("bytes") != profile_path.stat().st_size):
        fail("executor verifier profile identity differs")
    profile = target_source_closure.load_canonical(profile_path)
    opcodes = observed_opcodes(profile)
    stack_low = profile.get("stack_low_watermark")
    if (not isinstance(stack_low, int) or stack_low >= 0 or
            -stack_low > args.successor_stack_frame_bytes):
        fail("executor stack frame does not cover the verified BPF stack profile")
    source_text = interpreter_source(
        opcodes, args.successor_stack_frame_bytes,
        args.max_call_depth, args.max_steps)
    families, target_ids = semantic_families(semantics_path, extension_paths)
    stage = pathlib.Path(tempfile.mkdtemp(
        prefix=".target-successor-executor-", dir=output.parent))
    try:
        source = stage / "successor-executor.c"
        object_path = stage / "successor-executor.o"
        source.write_text(source_text, encoding="ascii")
        ok, detail = target_source_closure.invoke([
            str(clang), "-target", "x86_64-linux-gnu", "-O2",
            "-ffreestanding", "-fno-builtin", "-fno-stack-protector",
            "-fno-pic", "-mno-red-zone", "-fno-asynchronous-unwind-tables",
            "-fno-unwind-tables", "-fno-vectorize", "-fno-slp-vectorize",
            "-mno-sse", "-mno-sse2", "-mno-mmx",
            "-c", str(source), "-o", str(object_path),
        ], stage)
        if not ok:
            fail(f"successor executor native emission failed: {detail[:4096]}")
        unit = {
            "id": source_component.stable_id(
                "tinyconfig-successor-root-executor-v1",
                source_component.sha256_bytes(source_text.encode("ascii")),
                *(f"{value:02x}" for value in sorted(opcodes))),
            "member": "generated/successor-executor.o",
            "source": "generated/successor-executor.c",
            "source_sha256": source_component.sha256_file(source),
            "object_sha256": source_component.sha256_file(object_path),
            "origin_kind": "generated-policy-free-successor-root-executor",
            "inventory_audit": False,
        }
        semantic_unit, instructions = \
            target_koperation_closure.compile_semantic_object(
                unit, object_path, objdump, families, target_ids)
        unresolved = [value for value in instructions
                      if value["proof_status"] != "semantic-binding-complete"]
        if unresolved:
            detail = ", ".join(
                f"{value['encoding']}:{value['mnemonic']}:"
                f"{value['unresolved_reason']}"
                for value in unresolved[:24])
            fail(f"successor executor x86 semantic closure is incomplete: {detail}")
        expected_symbols = {
            "__ebpfos_successor_root_executor",
            "__ebpfos_successor_native_portal_trap",
            "__ebpfos_successor_ud_root_entry",
            "__ebpfos_successor_cpu_root_entry",
            "__ebpfos_successor_cpu_bootstrap",
            "__ebpfos_successor_cpu_component_probe",
            "__ebpfos_successor_handoff_preflight",
            "__ebpfos_successor_handoff_publish",
        }
        actual_symbols = {alias for value in semantic_unit["functions"]
                          for alias in value["aliases"]}
        if not expected_symbols <= actual_symbols:
            fail("successor executor object lacks its universal entry symbols")
        (stage / "executor-instructions.ndjson").write_bytes(b"".join(
            source_component.canonical(value) for value in instructions))
        (stage / "executor-semantic-unit.json").write_bytes(
            source_component.canonical(semantic_unit))
        executor_profile = {
            "observed_opcodes": [f"0x{value:02x}" for value in sorted(opcodes)],
            "handled_opcodes": [f"0x{value:02x}" for value in sorted(opcodes)],
            "memory_authority": "successor-epoch-resource-table-runtime-check",
            "runtime_authority_profile":
                target_successor_verifier.RUNTIME_AUTHORITY_PROFILE,
            "loop_bound": "successor-owned-fuel",
            "call_bound": "successor-owned-fixed-call-frame-array",
            "indirect_control": "successor-executable-resource-check",
            "native_portals": "authenticated-index-and-executable-resource-check",
            "portal_abi": "generated-descriptor-profile-fail-closed-dispatch",
            "root_entries": sorted(expected_symbols),
            "policy_surface": 0,
            "donor_resource": False,
        }
        (stage / "executor-profile.json").write_bytes(
            source_component.canonical(executor_profile))
        artifacts = {}
        for name, records in (
                (source.name, None), (object_path.name, None),
                ("executor-instructions.ndjson", len(instructions)),
                ("executor-semantic-unit.json", None),
                ("executor-profile.json", None)):
            path = stage / name
            artifacts[name] = {
                "file": name, "bytes": path.stat().st_size,
                "sha256": source_component.sha256_file(path),
            }
            if records is not None:
                artifacts[name]["records"] = records
        manifest = {
            "artifact_kind": "ebpfos-target-successor-executor-closure",
            "format_version": FORMAT_VERSION,
            "inputs": {
                "generator_sha256": source_component.sha256_file(
                    pathlib.Path(__file__).resolve()),
                "successor_image_manifest_sha256": image_sha,
                "portal_manifest_sha256": portal_sha,
                "verifier_manifest_sha256": verifier_sha,
                "semantics_sha256": source_component.sha256_file(semantics_path),
                "semantic_extensions": [
                    {"file": path.name,
                     "sha256": source_component.sha256_file(path)}
                    for path in extension_paths],
                "clang_x86_sha256": source_component.sha256_file(clang),
                "objdump_sha256": source_component.sha256_file(objdump),
                "stack_frame_bytes": args.successor_stack_frame_bytes,
                "verified_stack_low_watermark": stack_low,
                "max_call_depth": args.max_call_depth,
                "max_steps": args.max_steps,
            },
            "counts": {
                "observed_opcodes": len(opcodes),
                "handled_opcodes": len(opcodes),
                "x86_instructions": len(instructions),
                "x86_semantic_bindings": len(instructions),
                "unresolved_semantics": 0,
                "policy_roots": 0,
                "universal_root_entries": len(expected_symbols),
                "dynamic_gs_load64_portals": portal_abis.count(
                    PORTAL_ABI_DYNAMIC_GS_LOAD64),
                "unbound_dynamic_immediate_portals": portal_abis.count(
                    PORTAL_ABI_UNBOUND_DYNAMIC_IMMEDIATE),
                "unknown": 0, "native_fallback": 0,
            },
            "artifacts": artifacts,
            "opcode_profile_complete": True,
            "successor_memory_authority_enforced": True,
            "successor_loop_and_call_bounds_enforced": True,
            "policy_free_universal_executor_complete": True,
            "native_instruction_semantic_closure_complete": True,
            "dynamic_portal_abi_fail_closed": True,
            "relocation_application_required": True,
            "root_publication_required": True,
            "publication_ready": False,
            "execution_ready": False,
            "boundary": {
                "executor": "mechanism only; all OS policy remains canonical BPF",
                "resources": "only current-epoch successor resource table entries are reachable",
                "native_fallback": "forbidden",
            },
        }
        (stage / "executor-closure.manifest.json").write_bytes(
            source_component.canonical(manifest))
        stage.rename(output)
        return manifest
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--successor-image", required=True)
    parser.add_argument("--portals", required=True)
    parser.add_argument("--verifier", required=True)
    parser.add_argument("--semantics", required=True)
    parser.add_argument("--semantic-extension", required=True, action="append")
    parser.add_argument("--output", required=True)
    parser.add_argument("--clang-x86", default="/usr/bin/clang")
    parser.add_argument("--objdump", default="/usr/bin/objdump")
    parser.add_argument("--successor-stack-frame-bytes", type=int, required=True)
    parser.add_argument("--max-call-depth", type=int, default=16)
    parser.add_argument("--max-steps", type=int, default=100000000)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    try:
        manifest = generate(parse_args(sys.argv[1:] if argv is None else argv))
    except (ExecutorError, target_source_closure.ClosureError,
            target_koperation_closure.KOperationClosureError,
            whole_image.WholeImageError, whole_image_pages.PageError,
            OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"target-successor-executor: {error}", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print("TARGET_SUCCESSOR_EXECUTOR_INCOMPLETE opcodes=%d x86=%d "
          "semantic_bindings=%d policy_roots=0 unknown=0 native_fallback=0 "
          "relocation_application_required=1 execution_ready=0" % (
              counts["observed_opcodes"], counts["x86_instructions"],
              counts["x86_semantic_bindings"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

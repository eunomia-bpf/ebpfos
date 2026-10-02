"""Emit canonical call-frame adapters from resolved ops methods."""

FRAME = '''// SPDX-License-Identifier: GPL-2.0
/* Generated from BTF and an ops-table package plan. */
#define SEC(name) __attribute__((section(name), used))
#define __ksym __attribute__((section(".ksyms")))
typedef unsigned int u32;
typedef unsigned long long u64;
typedef long long s64;
typedef int s32;
struct frame {
    u32 version, flags;
    u64 method_id, object_id, epoch;
    u32 input_size, output_capacity;
    unsigned char input[128];
    s32 status;
    u32 output_size;
    unsigned char output[128];
};
'''


def net_wrapper(plan, advanced=False):
    methods = {item["method_id"]: item for item in plan["methods"]}
    declarations = []
    cases = []
    for method_id, item in sorted(methods.items()):
        target = item["target"]
        name = item["name"]
        if name == "ndo_start_xmit":
            declarations.append(f"extern int {target}(void *, void *);")
            body = f"""if (frame->input_size != sizeof(u64)) return 22;
        frame->status = {target}(handle, handle);"""
            if advanced:
                body = f"""if (frame->input_size != sizeof(u64)) return 22;
        s64 mode = bpf_ebpfos_effect_net_peer_rx_mode(frame->object_id);
        if (mode < 0) frame->status = (s32)mode;
        else if (mode) frame->status = bpf_ebpfos_effect_net_native_xmit(frame->object_id);
        else {{ int result = {target}(handle, handle);
               frame->status = result == 0 || result == 1 ? 0 : result; }}"""
        elif name == "ndo_validate_addr":
            body = "if (frame->input_size) return 22;\n        frame->status = bpf_ebpfos_effect_net_validate_addr(frame->object_id);"
        elif name == "ndo_set_rx_mode_async":
            declarations.append(f"extern void {target}(void *, void *, void *);")
            body = f"if (frame->input_size) return 22;\n        {target}(handle, 0, 0);\n        frame->status = 0;"
        elif name == "ndo_set_mac_address":
            body = "if (frame->input_size != 16) return 22;\n        frame->status = bpf_ebpfos_effect_net_set_mac_addr(frame->object_id);"
        elif name == "ndo_get_stats64":
            declarations.append(f"extern void {target}(void *, void *);")
            body = f"if (frame->input_size) return 22;\n        {target}(handle, 0);\n        frame->status = 0;"
        elif name == "ndo_change_carrier":
            declarations.append(f"extern int {target}(void *, _Bool);")
            body = f"if (frame->input_size != 1 || frame->input[0] > 1) return 22;\n        frame->status = {target}(handle, frame->input[0]);"
        elif name == "ndo_get_iflink":
            declarations.append(f"extern int {target}(void *);")
            body = f"if (frame->input_size) return 22;\n        frame->status = {target}(handle);"
        else:
            raise ValueError(f"no canonical net frame mapping for {name}")
        cases.append(f"    case {method_id}:\n        {body}\n        break;")
    effect_decls = []
    for name, result, args in (
        ("validate_addr", "int", "u64"), ("set_mac_addr", "int", "u64"),
        ("peer_rx_mode", "s64", "u64"), ("native_xmit", "int", "u64")):
        if name in "\n".join(cases):
            effect_decls.append(f"extern {result} bpf_ebpfos_effect_net_{name}({args}) __ksym;")
    return FRAME + "\n".join(sorted(set(declarations + effect_decls))) + f'''
SEC("syscall/ebpfos_component_call")
int ops_provider(struct frame *frame)
{{
    void *handle;
    if (frame->version != 1 || !frame->object_id) return 22;
    handle = (void *)(unsigned long)frame->object_id;
    switch (frame->method_id) {{
{chr(10).join(cases)}
    default: return 95;
    }}
    frame->output_size = 0;
    return 0;
}}
char LICENSE[] SEC("license") = "GPL";
'''


def block_wrapper(plan):
    """Adapters for the two published block route frame layouts."""
    ops_type = plan["ops_type"]
    if ops_type == "block_device_operations":
        member, result, args, input_size = "submit_bio", "void", "void *", 16
        statement = "{target}(handle);\n        frame->status = 0;"
    elif ops_type == "blk_mq_ops":
        member, result, args, input_size = "queue_rq", "unsigned char", "void *, void *", 24
        statement = "frame->status = {target}(handle, handle);"
    else:
        raise ValueError(f"no block frame ABI for {ops_type}")
    methods = plan["methods"]
    if len(methods) != 1 or methods[0]["name"] != member:
        raise ValueError(f"expected one {ops_type}.{member} route method")
    target = methods[0]["target"]
    return FRAME + f'''extern {result} {target}({args});
SEC("syscall/ebpfos_component_call")
int ops_provider(struct frame *frame)
{{
    if (frame->version != 1 || !frame->object_id ||
        frame->method_id != {methods[0]['method_id']} ||
        frame->input_size != {input_size}) return 22;
    void *handle = (void *)(unsigned long)frame->object_id;
    {statement.format(target=target)}
    frame->output_size = 0;
    return 0;
}}
char LICENSE[] SEC("license") = "GPL";
'''


def file_wrapper(plans, handle_base):
    """One provider dispatches a contiguous group of file-class handles."""
    by_id = {}
    for index, plan in enumerate(plans):
        for item in plan["methods"]:
            if item["name"] not in ("read_iter", "write_iter", "read", "write", "llseek"):
                raise ValueError(f"no canonical file frame mapping for {item['name']}")
            by_id.setdefault(item["method_id"], []).append((index, item))
    declarations = []
    cases = []
    for method_id, entries in sorted(by_id.items()):
        branches = []
        for index, item in entries:
            target, name = item["target"], item["name"]
            if name.endswith("_iter"):
                declarations.append(f"extern s64 {target}(void *, void *);")
                invocation = f"{target}(iocb_storage, &iter)"
            elif name in ("read", "write"):
                declarations.append(f"extern s64 {target}(void *, char *, u64, s64 *);")
                invocation = f"{target}(0, (char *)(unsigned long)address, count, 0)"
            else:
                declarations.append(f"extern s64 {target}(void *, s64, int);")
                invocation = f"{target}(file_storage, offset, whence)"
            branches.append(f"{'' if not branches else 'else '}if (frame->object_id == {handle_base + index}ULL) result = {invocation};")
        branches.append("else return 95;")
        dispatch = "\n        ".join(branches)
        name = entries[0][1]["name"]
        if name.endswith("_iter"):
            body = f'''if (frame->input_size != 8) return 22;
        unsigned char iocb_storage[64] = {{}};
        struct iter_state iter = {{.steps = {16 if name == "read_iter" else 1}}};
        u32 flags = frame->flags ? 8 : 0;
        __builtin_memcpy(&iter.remaining, frame->input, 8);
        if (iter.remaining > 65536) iter.remaining = 65536;
        __builtin_memcpy(iocb_storage + 32, &flags, 4);
        s64 result;
        {dispatch}
        u64 count = result < 0 ? 0 : (u64)result;
        frame->status = result < 0 ? (s32)result : 0;
        __builtin_memcpy(frame->output, &count, 8);
        frame->output_size = 8;'''
        elif name in ("read", "write"):
            body = f'''if (frame->input_size != 24) return 22;
        u64 count, address, position;
        __builtin_memcpy(&count, frame->input, 8);
        __builtin_memcpy(&address, frame->input + 8, 8);
        __builtin_memcpy(&position, frame->input + 16, 8);
        if (count > 65536) count = 65536;
        s64 result;
        {dispatch}
        if (result < 0) {{ frame->status = (s32)result; frame->output_size = 0; }}
        else {{ frame->status = 0;
               __builtin_memcpy(frame->output, &result, 8);
               __builtin_memcpy(frame->output + 8, &position, 8);
               frame->output_size = 16; }}'''
        else:
            body = f'''if (frame->input_size != 12) return 22;
        unsigned char file_storage[256] = {{}};
        s64 offset, result;
        s32 whence;
        __builtin_memcpy(&offset, frame->input, 8);
        __builtin_memcpy(&whence, frame->input + 8, 4);
        {dispatch}
        if (result < 0) {{ frame->status = (s32)result; frame->output_size = 0; }}
        else {{ frame->status = 0;
               __builtin_memcpy(frame->output, &result, 8);
               frame->output_size = 8; }}'''
        cases.append(f"    case {method_id}: {{\n        {body}\n        return 0;\n    }}")
    return FRAME + "struct iter_state { u64 remaining, steps; };\n" + \
        "\n".join(sorted(set(declarations))) + f'''
SEC("syscall/ebpfos_component_call")
int ops_provider(struct frame *frame)
{{
    if (frame->version != 1 || frame->object_id < {handle_base}ULL ||
        frame->object_id >= {handle_base + len(plans)}ULL) return 22;
    switch (frame->method_id) {{
{chr(10).join(cases)}
    default: return 95;
    }}
}}
char LICENSE[] SEC("license") = "GPL";
'''

#!/usr/bin/env python3
"""Add optional ordered-TSC probes to an OWNED kernel source snapshot.

No verifier, native body, BPF body or production source is modified. Run after
refreshing the L1 sources and header and regenerating the BTF stubs. The
fixture uses stock inline static calls, patched to NOPs when disabled.
Argument setup and call-clobber layout may remain. Legacy restoration controls
are opt-in; --legacy-controls is for the older pre-inline root snapshot. Never profile the cost samples.
"""
import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def patch(path, edits):
    text = path.read_text()
    if 'stage-profile.h' in text:
        raise ValueError(f'{path}: already instrumented; refresh source first')
    text = '#include "' + str(HERE / 'stage-profile.h') + '"\n' + text
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError(f'{path}: expected one insertion point: {old!r}')
        text = text.replace(old, new)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('--symbol', default='__accumulate_pelt_segments')
    ap.add_argument('--lean', action='store_true', default=True, help='use lean probes (default)')
    ap.add_argument('--legacy-controls', dest='lean', action='store_false',
                    help='restore historical controls on a pre-inline root snapshot')
    args = ap.parse_args()
    base = args.source / 'kernel/ebpfos'
    changes = {}
    if not args.lean:
        # Same-image control for the former additional waitq barrier, confined
        # to the owned experiment snapshot. Both modes retain the atomic loops.
        changes[base / 'component_graph.c'] = patch(base / 'component_graph.c', [
            ('\tif (!((state - EBPFOS_GATE_ACQUIRED) & ~EBPFOS_GATE_DRAINING) &&\n',
             '\tif (!((state - EBPFOS_GATE_ACQUIRED) & ~EBPFOS_GATE_DRAINING) && s_gate_mb)\n\t\tsmp_mb();\n\tif (!((state - EBPFOS_GATE_ACQUIRED) & ~EBPFOS_GATE_DRAINING) &&\n'),
        ])
        irq_call = '\terror = ebpfos_irq_route_call_slot_rcu(slot,\n\t\tREAD_ONCE(route->role_type), frame, &epoch, &provider, &value);'
        irq_control = '\tif (s_outline_irq) {\n' + irq_call.replace('ebpfos_irq_route_call_slot_rcu(', 'ebpfos_irq_route_call_slot(') + '\n\t} else {\n' + irq_call + '\n\t}'
        changes[base / 'function_route.c'] = patch(base / 'function_route.c', [
            (irq_call, irq_control),
            ('struct ebpfos_function_counters {', '#include "component_graph.h"\n\nstruct ebpfos_function_counters {'),
            ('\tstruct ftrace_ops fops;', '\tstruct ftrace_ops fops;\n\tstruct ebpfos_component_gate gate;'),
            ('\troute->fops.func = ebpfos_function_ftrace;',
             '\tebpfos_component_gate_init(&route->gate);\n\troute->fops.func = ebpfos_function_ftrace;'),
            ('\tscope.written = false;', '\tif (s_zero_scope) {\n\t\tmemset(&scope, 0, sizeof(scope));\n\t\tmemset(before, 0, sizeof(before));\n\t}\n\tscope.written = false;'),
            ('\t/* Disable drains the entire call, including output commit, via RCU. */',
             '\ts_stage_mark(2);\n\t/* Disable drains the entire call, including output commit, via RCU. */'),
            ('\tif (!smp_load_acquire(&route->enabled))\n\t\tgoto fallback;',
             '\tif (!smp_load_acquire(&route->enabled) ||\n\t    (s_front_count && !ebpfos_component_gate_try_enter(&route->gate)))\n\t\tgoto s_unentered;'),
            ('\tif (writeback_size && (writeback_arg', '\ts_stage_mark(3);\n\tif (writeback_size && (writeback_arg'),
            ('\tslot = READ_ONCE(route->root_slot);',
             '\ts_stage_mark(4);\n\tslot = s_root_lookup ? NULL : READ_ONCE(route->root_slot);'),
            ('\tif (!error && require_full_output && !scope.written)',
             '\tstatic_call_cond(s_scope_probe)(route->symbol);\n\tif (!error && require_full_output && !scope.written)'),
            ('\tif (!error) {\n\t\trcu_read_unlock();\n\t\treturn true;',
             '\tif (!error) {\n\t\tif (s_front_count) ebpfos_component_gate_exit(&route->gate);\n\t\trcu_read_unlock();\n\t\ts_stage_mark(11);\n\t\treturn true;'),
            ('fallback:\n\trcu_read_unlock();',
             'fallback:\n\tif (s_front_count) ebpfos_component_gate_exit(&route->gate);\ns_unentered:\n\trcu_read_unlock();'),
        ])
        scope_source = changes[base / 'function_route.c']
        scope_source = scope_source.replace('if (field_size)\n', 'if (s_all_scope_fields || field_size)\n')
        scope_source = scope_source.replace('if (field_size) {\n', 'if (s_all_scope_fields || field_size) {\n')
        scope_source = scope_source.replace('if (writeback_size)\n', 'if (s_all_scope_fields || writeback_size)\n')
        changes[base / 'function_route.c'] = scope_source
        # Restore the former nine-argument C call boundary as a same-image
        # control. Inlined entry wrappers can fold their constant interface
        # fields; this direct noinline wrapper keeps every field dynamic.
        control_signature = '''static noinline bool s_outline_scope_call(
        struct ebpfos_function_route *route, u64 args[12], bool full,
        u32 arg, u32 size, bool copyin, u32 offset, u32 field_size, u64 *result)
    {
        return ebpfos_function_route_call_inner(route, args, full, arg, size,
                                              copyin, offset, field_size, result);
    }
    '''
        scope_source = changes[base / 'function_route.c']
        calls = re.findall(r'\treturn ebpfos_function_route_call_inner\([^;]+;\n', scope_source)
        if len(calls) != 4:
            raise ValueError('expected four generic scope entry shapes')
        for call in calls:
            restored = call.replace('ebpfos_function_route_call_inner', 's_outline_scope_call')
            scope_source = scope_source.replace(call, '\tif (s_outline_scope)\n\t' + restored + call, 1)
        scope_source = scope_source.replace('\nbool ebpfos_function_route_call(',
            '\n' + control_signature + '\nbool ebpfos_function_route_call(', 1)
        changes[base / 'function_route.c'] = scope_source
        changes[base / 'irq_route_dispatch.h'] = patch(base / 'irq_route_dispatch.h', [
            ('\tif (!frame || !epoch || !provider_id || !status)',
             '\tif (s_zero_scope) memset(&lease, 0, sizeof(lease));\n\tif (!frame || !epoch || !provider_id || !status)'),
            ('\tbinding = lease.binding;', '\ts_stage_mark(5);\n\tbinding = lease.binding;'),
            ('\tstart = binding->prog_enter(provider, &run_ctx);',
             '\ts_stage_mark(6);\n\tstart = (s_runtime_select ? bpf_trampoline_enter(provider) : binding->prog_enter)(provider, &run_ctx);'),
            ('\t*status = bpf_prog_run(provider, frame);', '\ts_stage_mark(7);\n\t*status = bpf_prog_run(provider, frame);\n\ts_stage_mark(8);'),
            ('out:\n\tif (!rcu_borrowed)', 'out:\n\ts_stage_mark(9);\n\tif (!rcu_borrowed)'),
            ('\t\tebpfos_executor_root_lease_end(&lease);\n\treturn error;',
             '\t\tebpfos_executor_root_lease_end(&lease);\n\ts_stage_mark(10);\n\treturn error;'),
        ])
        changes[base / 'irq_route_dispatch.h'] = changes[base / 'irq_route_dispatch.h'].replace(
            'binding->prog_exit(provider,',
            '(s_runtime_select ? bpf_trampoline_exit(provider) : binding->prog_exit)(provider,')
        changes[base / 'irq_route_dispatch.h'] = changes[base / 'irq_route_dispatch.h'].replace(
            'provider_id, status, true);',
            'provider_id, status, !s_nested_root && !s_binding_refs && !s_root_count);')
        changes[base / 'executor_root.c'] = patch(base / 'executor_root.c', [
            ('\t/* Only a successful acquisition makes lease_end own anything. */',
             '\tif (s_zero_scope) memset(lease, 0, sizeof(*lease));\n\t/* Only a successful acquisition makes lease_end own anything. */'),
            ('slot, role_type, &lease->epoch, snapshot, false);',
             'slot, role_type, &lease->epoch, snapshot, s_binding_refs && !borrowed);'),
            ('\t/*\n\t * This lease cannot sleep',
             '\tif (s_root_count && !borrowed && !ebpfos_component_gate_try_enter(&slot->gate)) {\n\t\trcu_read_unlock();\n\t\treturn -EAGAIN;\n\t}\n\t/*\n\t * This lease cannot sleep'),
            ('if (atomic_long_read_acquire(&slot->gate.state) & EBPFOS_GATE_DRAINING)',
             'if ((!s_root_count || borrowed) && (atomic_long_read_acquire(&slot->gate.state) & EBPFOS_GATE_DRAINING))'),
            ('\t\tif (!borrowed)\n\t\t\trcu_read_unlock();\n\t\treturn -ENOENT;',
             '\t\tif (!borrowed)\n\t\t\trcu_read_unlock();\n\t\tif (s_root_count && !borrowed) ebpfos_component_gate_exit(&slot->gate);\n\t\treturn -ENOENT;'),
            ('\t} else if (!lease->rcu_borrowed) {\n\t\trcu_read_unlock();\n\t}\n\tlease->slot = NULL;',
             '\t} else if (!lease->rcu_borrowed) {\n\t\tif (s_binding_refs) ebpfos_binding_put(lease->binding);\n\t\tif (s_root_count) ebpfos_component_gate_exit(&lease->slot->gate);\n\t\trcu_read_unlock();\n\t}\n\tif (s_zero_scope) memset(lease, 0, sizeof(*lease));\n\tlease->slot = NULL;'),
        ])
    else:
        # Profile only: preserve the exact product path except an optional
        # root-acquisition call control and stock-patchable probe sites.
        changes = {}
        changes[base / 'function_route.c'] = patch(base / 'function_route.c', [
            ('\t/* Disable drains the entire call, including output commit, via RCU. */',
             '\ts_stage_mark(2);\n\t/* Disable drains the entire call, including output commit, via RCU. */'),
            ('\tif (writeback_size && (writeback_arg', '\ts_stage_mark(3);\n\tif (writeback_size && (writeback_arg'),
            ('\tslot = READ_ONCE(route->root_slot);', '\ts_stage_mark(4);\n\tslot = READ_ONCE(route->root_slot);'),
            ('\tif (!error && require_full_output && !scope.written)',
             '\tstatic_call_cond(s_scope_probe)(route->symbol);\n\tif (!error && require_full_output && !scope.written)'),
            ('\tif (!error) {\n\t\trcu_read_unlock();\n\t\treturn true;',
             '\tif (!error) {\n\t\trcu_read_unlock();\n\t\ts_stage_mark(11);\n\t\treturn true;'),
        ])
        changes[base / 'irq_route_dispatch.h'] = patch(base / 'irq_route_dispatch.h', [
            ('\tif (rcu_borrowed)\n\t\terror = ebpfos_executor_root_lease_try_begin_slot_inner(slot, role,\n\t\t\t&lease, &snapshot, true);\n\telse',
             '\tif (rcu_borrowed) {\n\t\tif (s_outline_root)\n\t\t\terror = ebpfos_executor_root_lease_try_begin_slot_rcu(slot, role, &lease, &snapshot);\n\t\telse\n\t\t\terror = ebpfos_executor_root_lease_try_begin_slot_inner(slot, role, &lease, &snapshot, true);\n\t} else'),
            ('\tbinding = lease.binding;', '\ts_stage_mark(5);\n\tbinding = lease.binding;'),
            ('\tstart = binding->prog_enter(provider, &run_ctx);',
             '\ts_stage_mark(6);\n\tstart = binding->prog_enter(provider, &run_ctx);'),
            ('\t*status = bpf_prog_run(provider, frame);', '\ts_stage_mark(7);\n\t*status = bpf_prog_run(provider, frame);\n\ts_stage_mark(8);'),
            ('out:\n\tif (!rcu_borrowed)', 'out:\n\ts_stage_mark(9);\n\tif (!rcu_borrowed)'),
            ('\t\tebpfos_executor_root_lease_end(&lease);\n\treturn error;',
             '\t\tebpfos_executor_root_lease_end(&lease);\n\ts_stage_mark(10);\n\treturn error;'),
        ])
    # Only the timer target stub is instrumented: ordinary BusyBox and nested
    # calls do not overwrite the sampled entry/return stamps.
    stubs = base / 'function_stubs_generated.c'
    source = stubs.read_text()
    found = re.search(r'ebpfos_function_route_register\("' + re.escape(args.symbol) +
                      r'", stub_(\d+),', source)
    if not found:
        raise ValueError(f'{args.symbol}: no generated BTF entry')
    index = found[1]
    body = re.search(r'static noinline notrace __aligned\(16\) [^\n]+ stub_' + index +
                     r'\([^\n]+\)\n\{\n(?P<frame>\tu64 args\[12\] = [^\n]+)', source)
    branch = re.search(r'\tif \(ebpfos_function_route_call\(route_' + index +
                       r', args, (?:false|true), &result\)\)\n(?P<ret>\t\treturn [^\n]+)', source)
    if not body or not branch:
        raise ValueError('timer requires a generated scalar-return stub')
    changes[stubs] = patch(stubs, [
        (body[0], body[0].replace(body['frame'], '\ts_stage_mark(1);\n' + body['frame'])),
        (branch[0], branch[0].split('\n')[0] + ' {\n\t\ts_stage_mark(12);\n' + branch['ret'] + '\n\t}'),
    ])
    for path, text in changes.items():
        path.write_text(text)


if __name__ == '__main__':
    main()

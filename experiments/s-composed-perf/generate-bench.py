#!/usr/bin/env python3
"""Generate a kernel call timer using the route generator's scalar BTF ABI.

This is experiment instrumentation. It calls unchanged kernel functions via
their native address, so ftrace redirection applies when a route is enabled.
No native or compiled function body is generated or rewritten here.
"""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/componentizer/function_route'))
from generate import parse_btf, signature  # noqa: E402


def generate(types, symbols):
    out = ['// SPDX-License-Identifier: GPL-2.0-only',
           '/* Generated experiment instrumentation from vmlinux BTF. */',
           '#include <linux/init.h>', '#include <linux/kallsyms.h>',
           '#include <linux/ktime.h>', '#include <linux/miscdevice.h>',
           '#include <linux/fs.h>', '#include <linux/sched.h>',
           '#include <linux/uaccess.h>', '#include "bench.h"',
           '#include <linux/moduleparam.h>',
           f'#include "{ROOT}/experiments/s-composed-perf/stage-profile.h"',
           '#include "lease-probe.h"',
           '#include "scope-probe.h"',
           'DEFINE_STATIC_CALL_NULL(s_stage_probe, s_stage_observe);',
           'DEFINE_PER_CPU(struct s_stage_sample *, s_stage_current);',
           'void noinline __preserve_most s_stage_observe(unsigned int stage)', '{',
           '\tstruct s_stage_sample *sample = this_cpu_read(s_stage_current);',
           '\tif (sample && !sample->stamp[stage])',
           '\t\tsample->stamp[stage] = rdtsc_ordered();', '}', '']
    out += ['bool s_binding_refs;', 'core_param(s_binding_refs, s_binding_refs, bool, 0444);', '']
    out += ['bool s_root_lookup;', 'core_param(s_root_lookup, s_root_lookup, bool, 0444);', '']
    out += ['bool s_zero_scope;', 'core_param(s_zero_scope, s_zero_scope, bool, 0444);', '']
    out += ['bool s_gate_mb;', 'core_param(s_gate_mb, s_gate_mb, bool, 0444);', '']
    out += ['bool s_root_count;', 'core_param(s_root_count, s_root_count, bool, 0444);', '']
    out += ['bool s_outline_scope;', 'core_param(s_outline_scope, s_outline_scope, bool, 0444);', '']
    out += ['bool s_runtime_select;', 'core_param(s_runtime_select, s_runtime_select, bool, 0444);', '']
    out += ['bool s_front_count;', 'core_param(s_front_count, s_front_count, bool, 0444);', '']
    out += ['bool s_all_scope_fields;', 'core_param(s_all_scope_fields, s_all_scope_fields, bool, 0444);', '']
    out += ['bool s_borrowed_lease_probe;', 'core_param(s_borrowed_lease_probe, s_borrowed_lease_probe, bool, 0444);', '']
    out += ['bool s_nested_root;', 'core_param(s_nested_root, s_nested_root, bool, 0444);', '']
    out += ['bool s_outline_irq;', 'core_param(s_outline_irq, s_outline_irq, bool, 0444);', '']
    out += ['bool s_outline_root;', 'core_param(s_outline_root, s_outline_root, bool, 0444);', '']
    for index, symbol in enumerate(symbols):
        ret, args = signature(types, symbol)
        if ret not in {f'{sign}{bits}' for sign in ('u', 's') for bits in (8, 16, 32, 64)}:
            raise ValueError(f'{symbol}: timer needs an integer return of at most 64 bits')
        unsigned_ret = 'u' + ret[1:]
        prototype = ', '.join(args) or 'void'
        values = ', '.join(f'({arg})request->args[{i}]' for i, arg in enumerate(args))
        out += [f'static {ret} (*target_{index})({prototype});',
                f'static noinline notrace void profile_{index}(struct s_bench_request *request)',
                '{', '\tu64 checksum = 0, result = 0, start;',
                '\tu32 i, j;', '\tif (request->profile) static_call_update(s_stage_probe, s_stage_observe);',
                '\trequest->tsc_khz = tsc_khz;', '\tstart = ktime_get_ns();',
                '\tfor (i = 0; i < request->calls; i++) {',
                '\t\tstruct s_stage_sample stages;',
                '\t\tif (request->profile) {',
                '\t\t\tmemset(&stages, 0, sizeof(stages));',
                '\t\t\tpreempt_disable();',
                '\t\t\tthis_cpu_write(s_stage_current, &stages);',
                '\t\t\ts_stage_mark(0); s_stage_mark(1);',
                '\t\t\trequest->stamp_cycles += stages.stamp[1] - stages.stamp[0];',
                '\t\t\tmemset(&stages, 0, sizeof(stages));',
                '\t\t\ts_stage_mark(0);', '\t\t}',
                f'\t\tresult = ({unsigned_ret})target_{index}({values});',
                '\t\tif (request->profile) {',
                '\t\t\ts_stage_mark(13);',
                '\t\t\tthis_cpu_write(s_stage_current, NULL);',
                '\t\t\tpreempt_enable();',
                '\t\t\tfor (j = 0; j < 14; j++)',
                '\t\t\t\tif (!stages.stamp[j]) { request->profile = 2; break; }',
                '\t\t\tif (j == 14)',
                '\t\t\t\tfor (j = 0; j < 13; j++)',
                '\t\t\t\t\trequest->stage_cycles[j] += stages.stamp[j+1] - stages.stamp[j];',
                '\t\t}',
                '\t\tchecksum += result;',
                '\t\tif (!(i & 4095)) cond_resched();', '\t}',
                '\trequest->elapsed_ns = ktime_get_ns() - start;',
                '\tif (request->profile) static_call_update(s_stage_probe, NULL);',
                '\trequest->checksum = checksum;', '\trequest->result = result;', '}', '']
        out += [f'static noinline notrace void sample_{index}(struct s_bench_request *request)',
                '{', '\tu64 checksum = 0, result = 0, start;', '\tu32 i;',
                f'\tif (request->profile) {{ profile_{index}(request); return; }}',
                '\tstart = ktime_get_ns();', '\tfor (i = 0; i < request->calls; i++) {',
                f'\t\tresult = ({unsigned_ret})target_{index}({values});',
                '\t\tchecksum += result;',
                '\t\tif (!(i & 4095)) cond_resched();', '\t}',
                '\trequest->elapsed_ns = ktime_get_ns() - start;',
                '\trequest->checksum = checksum;', '\trequest->result = result;', '}', '']
    out += ['static void s_probe_sites(void)', '{',
            '\textern struct static_call_site __start_static_call_sites[], __stop_static_call_sites[];',
            '\tstruct static_call_site *site;',
            '\tfor (site = __start_static_call_sites; site < __stop_static_call_sites; site++) {',
            '\t\tunsigned long key = ((unsigned long)&site->key + site->key) & ~STATIC_CALL_SITE_FLAGS;',
            '\t\tunsigned char *code = (void *)((unsigned long)&site->addr + site->addr);',
            '\t\tif (key == (unsigned long)&STATIC_CALL_KEY(s_stage_probe) ||',
            '\t\t    key == (unsigned long)&STATIC_CALL_KEY(s_scope_probe))',
            '\t\t\tpr_info("S_PROBE_SITE disabled=1 key=%s site=%ps code=%5phN\\n",',
            '\t\t\t\tkey == (unsigned long)&STATIC_CALL_KEY(s_stage_probe) ? "stage" : "scope", code, code);',
            '\t}', '}', '']
    out += ['static long s_bench_ioctl(struct file *file, unsigned int command, unsigned long arg)',
            '{', '\tstruct s_bench_request request;',
            '\tvoid __user *user = (void __user *)arg;',
            '\tif (command == S_LEASE_HOLD || command == S_LEASE_STATE)',
            '\t\treturn s_lease_probe_ioctl(command, user);',
            '\tif (command == S_SCOPE_STATE) return s_scope_state_ioctl(user);',
            '\tif (command != S_BENCH_CALL && command != S_SCOPE_HOLD) return -ENOTTY;',
            '\tif (copy_from_user(&request, user, sizeof(request))) return -EFAULT;',
            '\tif (!request.calls || request.calls > 65536) return -EINVAL;',
            '\tswitch (request.target) {']
    for index, _ in enumerate(symbols):
        out += [f'\tcase {index}:', '\t\tif (command == S_SCOPE_HOLD) {',
                '\t\t\tint error;', '\t\t\tif (request.calls != 1 || request.profile) return -EINVAL;',
                f'\t\t\terror = s_scope_arm("{symbols[index]}");',
                '\t\t\tif (error) return error;',
                f'\t\t\tsample_{index}(&request);',
                '\t\t\terror = s_scope_finish();', '\t\t\tif (error) return error;',
                '\t\t} else {', f'\t\t\tsample_{index}(&request);', '\t\t}', '\t\tbreak;']
    out += ['\tdefault: return -EINVAL;', '\t}',
            '\treturn copy_to_user(user, &request, sizeof(request)) ? -EFAULT : 0;', '}',
            'static const struct file_operations s_bench_ops = { .unlocked_ioctl = s_bench_ioctl };',
            'static struct miscdevice s_bench_device = {',
            '\t.minor = MISC_DYNAMIC_MINOR, .name = "s-composed-bench",',
            '\t.fops = &s_bench_ops, .mode = 0600,', '};',
            'static int __init s_bench_init(void)', '{']
    for index, symbol in enumerate(symbols):
        out += [f'\ttarget_{index} = (void *)kallsyms_lookup_name("{symbol}");',
                f'\tif (!target_{index}) return -ENOENT;']
    out += ['\ts_probe_sites();', '\treturn misc_register(&s_bench_device);', '}',
            'late_initcall(s_bench_init);', '']
    return '\n'.join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vmlinux', type=Path, required=True)
    parser.add_argument('--bpftool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('symbols', nargs='+')
    args = parser.parse_args()
    raw = subprocess.check_output([str(args.bpftool), 'btf', 'dump', 'file',
                                   str(args.vmlinux), 'format', 'raw'], text=True)
    args.out.write_text(generate(parse_btf(raw), args.symbols))


if __name__ == '__main__':
    main()

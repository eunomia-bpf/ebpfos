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
           '#include <linux/uaccess.h>', '#include "bench.h"', '']
    for index, symbol in enumerate(symbols):
        ret, args = signature(types, symbol)
        if ret not in {f'{sign}{bits}' for sign in ('u', 's') for bits in (8, 16, 32, 64)}:
            raise ValueError(f'{symbol}: timer needs an integer return of at most 64 bits')
        unsigned_ret = 'u' + ret[1:]
        prototype = ', '.join(args) or 'void'
        values = ', '.join(f'({arg})request->args[{i}]' for i, arg in enumerate(args))
        out += [f'static {ret} (*target_{index})({prototype});',
                f'static noinline notrace void sample_{index}(struct s_bench_request *request)',
                '{', '\tu64 checksum = 0, result = 0, start = ktime_get_ns();',
                '\tu32 i;', '\tfor (i = 0; i < request->calls; i++) {',
                f'\t\tresult = ({unsigned_ret})target_{index}({values});',
                '\t\tchecksum += result;',
                '\t\tif (!(i & 4095)) cond_resched();', '\t}',
                '\trequest->elapsed_ns = ktime_get_ns() - start;',
                '\trequest->checksum = checksum;', '\trequest->result = result;', '}', '']
    out += ['static long s_bench_ioctl(struct file *file, unsigned int command, unsigned long arg)',
            '{', '\tstruct s_bench_request request;',
            '\tvoid __user *user = (void __user *)arg;',
            '\tif (command != S_BENCH_CALL) return -ENOTTY;',
            '\tif (copy_from_user(&request, user, sizeof(request))) return -EFAULT;',
            '\tif (!request.calls || request.calls > 65536) return -EINVAL;',
            '\tswitch (request.target) {']
    for index, _ in enumerate(symbols):
        out += [f'\tcase {index}: sample_{index}(&request); break;']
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
    out += ['\treturn misc_register(&s_bench_device);', '}',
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

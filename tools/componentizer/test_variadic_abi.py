#!/usr/bin/env python3
"""Native SysV va_list differentials, including GP overflow and va_copy."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def run(*args):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


SOURCE = '''#include <stdarg.h>
struct node { unsigned long value; };
__attribute__((noinline)) unsigned long consume(unsigned n, va_list ap) {
  unsigned long sum = 0;
  for (unsigned i = 0; i < n; ++i) {
    switch (i % 3) {
    case 0: sum ^= (unsigned long)va_arg(ap, int) * (i + 1); break;
    case 1: { struct node *p = va_arg(ap, struct node *);
              p->value += i; sum += p->value; break; }
    case 2: sum += va_arg(ap, unsigned long) ^ i; break;
    }
  }
  return sum;
}
__attribute__((noinline)) unsigned long collect(unsigned n, ...) {
  va_list ap, copy;
  va_start(ap, n); va_copy(copy, ap);
  unsigned long result = consume(n, ap) ^ (consume(n, copy) << 1);
  va_end(copy); va_end(ap); return result;
}
__attribute__((noinline)) unsigned long collect6(
    unsigned long a, unsigned b, unsigned long c, struct node *p,
    unsigned long d, unsigned n, ...) {
  va_list ap; va_start(ap, n);
  unsigned long result = consume(n, ap) + a + b + c + p->value + d;
  va_end(ap); return result;
}
__attribute__((noinline)) unsigned long collect8(
    unsigned long a, unsigned b, unsigned long c, struct node *p,
    unsigned long d, unsigned e, unsigned long f, unsigned n, ...) {
  va_list ap; va_start(ap, n);
  unsigned long result = consume(n, ap) + a + b + c + p->value + d + e + f;
  va_end(ap); return result;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='variadic-abi-') as directory:
        out = Path(directory)
        calls = []
        for count in (0, 1, 3, 5, 6, 9, 14):
            values = [('-(int)(x & 65535) - ' + str(i)) if i % 3 == 0 else
                      '&node' if i % 3 == 1 else '(x ^ ' + str(i) + 'UL)'
                      for i in range(count)]
            extra = ''.join(', ' + value for value in values)
            calls.extend([f'sum ^= collect({count}{extra});',
                          f'sum += collect6(x, 1, x >> 2, &node, 3, {count}{extra});',
                          f'sum ^= collect8(x, 1, x >> 2, &node, 3, 4, x >> 3, {count}{extra});'])
        source = out / 'source.c'
        source.write_text(SOURCE + '\nunsigned long entry(unsigned long x) {\n'
            'struct node node = {x}; unsigned long sum = 0;\n' + '\n'.join(calls) +
            '\nreturn sum ^ node.value; }\n')
        names = ('entry', 'consume', 'collect', 'collect6', 'collect8')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', out / 'source.bc')
        run('clang', '-O1', *['-D' + n + '=native_' + n for n in names],
            '-c', source, '-o', out / 'native.o')
        result = run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-specialize-variadic,internalize,globaldce,verify',
            '-internalize-public-api-list=entry', out / 'source.bc', '-o', out / 'specialized.bc')
        assert 'variadic_calls\t21' in result.stderr, result.stderr
        text = run('llvm-dis', out / 'specialized.bc', '-o', '-').stdout
        assert '@llvm.va_start' not in text and '@llvm.va_copy' not in text and '@llvm.va_end' not in text
        run('clang', '-O1', '-c', out / 'specialized.bc', '-o', out / 'specialized.o')
        (out / 'main.c').write_text('''#include <stdio.h>
          unsigned long entry(unsigned long), native_entry(unsigned long);
          int main(void) { unsigned long x = 0x53a690da12b4fdefUL;
            for (unsigned i=0; i<100000; ++i) {
              x ^= x << 13; x ^= x >> 7; x ^= x << 17;
              if (entry(x) != native_entry(x)) {
                printf("mismatch %u %lx %lx %lx\\n", i, x, entry(x), native_entry(x)); return 1;
              }
            } puts("100000 SysV integer/pointer vararg differential inputs"); }''')
        run('clang', out / 'main.c', out / 'specialized.o', out / 'native.o', '-o', out / 'check')
        print(run(out / 'check').stdout.strip())
        run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
            out / 'specialized.bc', '-o', out / 'packed.bc')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'packed.bc', '-o', out / 'bpf.o')
        # A declaration, floating argument, unsupported source ABI, or musttail
        # call is never given a fabricated fixed prototype.
        (out / 'negative.c').write_text('''#include <stdarg.h>
          extern int declared(unsigned, ...);
          __attribute__((noinline)) int integer(unsigned n, ...) {
            va_list ap; va_start(ap, n); int v = va_arg(ap, int); va_end(ap); return n + v;
          }
          __attribute__((noinline)) int floating(unsigned n, ...) {
            va_list ap; va_start(ap, n); double v = va_arg(ap, double); va_end(ap); return n + (int)v;
          }
          int entry(void) { return declared(1, 2) + integer(2, 3) + floating(1, 2.0); }''')
        run('clang', '-O1', '-emit-llvm', '-c', out / 'negative.c', '-o', out / 'negative.bc')
        for triple in ('x86_64-unknown-linux-gnu', 'aarch64-unknown-linux-gnu', 'bpf'):
            run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                '-passes=ebpfos-specialize-variadic,verify', '-mtriple=' + triple,
                out / 'negative.bc', '-S', '-o', out / 'negative.ll')
            text = (out / 'negative.ll').read_text()
            assert 'floating.ebpfos.va.' not in text and 'declared.ebpfos.va.' not in text
            if triple.startswith('x86_64'):
                assert 'integer.ebpfos.va.' in text
            else:
                assert '.ebpfos.va.' not in text
        (out / 'tail.ll').write_text('''target triple = "x86_64-unknown-linux-gnu"
          define i32 @body(i32 %x, ...) { ret i32 %x }
          define i32 @forward(i32 %x, ...) {
            %r = musttail call i32 (i32, ...) @body(i32 %x, ...)
            ret i32 %r
          }''')
        run('opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=ebpfos-specialize-variadic,verify', out / 'tail.ll', '-S', '-o', out / 'tail-out.ll')
        assert 'musttail call' in (out / 'tail-out.ll').read_text()
        assert '.ebpfos.va.' not in (out / 'tail-out.ll').read_text()
        print('BPF ELF emitted; unsupported ABI/type and declaration calls preserved')


if __name__ == '__main__':
    main()

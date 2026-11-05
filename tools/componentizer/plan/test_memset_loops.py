#!/usr/bin/env python3
"""Compare native memset with the C++ LLVM loop lowering, including guards."""
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = r'''
#include <stddef.h>
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define NAME(n) JOIN(PREFIX,n)
void NAME(dynamic)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, n);
}
void NAME(bounded)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, n & 2047);
}
void NAME(large)(unsigned char *d, int value, unsigned n) {
    d = __builtin_assume_aligned(d, 64);
    __builtin_memset(d, value, 1216);
}
void NAME(short_fill)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 64);
}
void NAME(tail)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, value, 1043);
}
void NAME(zero)(unsigned char *d, int value, unsigned n) {
    __builtin_memset(d, 0, n);
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef void (*fill_fn)(unsigned char *, int, unsigned);
#define DECL(n) void original_##n(unsigned char *,int,unsigned); \
                void lifted_##n(unsigned char *,int,unsigned);
DECL(dynamic) DECL(bounded) DECL(large) DECL(short_fill) DECL(tail) DECL(zero)
static uint64_t state = 0x392cdf136807ULL;
static uint64_t random_word(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
int main(void) {
    fill_fn original[]={original_dynamic,original_bounded,original_large,original_short_fill,original_tail,original_zero};
    fill_fn lifted[]={lifted_dynamic,lifted_bounded,lifted_large,lifted_short_fill,lifted_tail,lifted_zero};
    static const unsigned edges[]={0,1,7,8,127,128,129,1023,1024,1043,1216,2047};
    _Alignas(64) unsigned char initial[2304], expected[2304], actual[2304];
    for(unsigned i=0;i<10000;++i) {
        for(unsigned j=0;j<sizeof(initial);++j) initial[j]=random_word();
        unsigned n=i<sizeof(edges)/sizeof(edges[0])?edges[i]:(unsigned)random_word()%2048;
        int value=(int)random_word();
        for(unsigned f=0;f<6;++f) {
            memcpy(expected,initial,sizeof(initial));memcpy(actual,initial,sizeof(initial));
            original[f](expected+64,value,n);lifted[f](actual+64,value,n);
            if(memcmp(expected,actual,sizeof(actual))) {
                fprintf(stderr,"fill mismatch fixture=%u case=%u length=%u value=%d\n",f,i,n,value);return 1;
            }
        }
    }
    puts("60000 native memset comparisons: zero/tails/alignment/value truncation/guard bytes pass");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    plugin = Path(os.environ.get('P_MEMSET_PLUGIN', '.build/p-x86-active/final.so')).resolve()
    with tempfile.TemporaryDirectory(prefix='p-memset-loops-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        (out / 'harness.c').write_text(HARNESS)
        (out / 'table.tsv').write_text('')
        for prefix in ('original_', 'lifted_'):
            subprocess.run(list(map(str, ('clang', '-O1', '-g', '-fno-builtin', '-fno-vectorize', '-fno-slp-vectorize', '-DPREFIX=' + prefix, '-emit-llvm', '-c', out / 'source.c', '-o', out / (prefix + '.bc')))), check=True)
        subprocess.run(list(map(str, ('opt', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', out / 'lifted_.bc', '-o', out / 'lowered.bc'))), check=True, env={**os.environ, 'P_X86_TABLE': str(out / 'table.tsv')})
        for source, target in [('original_.bc','original.o'),('lowered.bc','lifted.o')]:
            subprocess.run(list(map(str, ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / source, '-o', out / target))), check=True)
        subprocess.run(list(map(str, ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lowered.bc', '-o', out / 'bpf.o'))), check=True)
        subprocess.run(list(map(str, ('clang', '-O2', out / 'harness.c', out / 'original.o', out / 'lifted.o', '-o', out / 'compare'))), check=True)
        subprocess.run(list(map(str, (out / 'compare',))), check=True)

#!/usr/bin/env python3
"""Compare LLVM memcpy loop expansion with native C, including guard bytes."""
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = r'''
#include <stdint.h>
#define JOIN_(a,b) a##b
#define JOIN(a,b) JOIN_(a,b)
#define NAME(n) JOIN(PREFIX,n)
void NAME(dynamic)(unsigned char *restrict d, const unsigned char *restrict s, unsigned n) {
    __builtin_memcpy(d, s, n);
}
void NAME(bounded)(unsigned char *restrict d, const unsigned char *restrict s, unsigned n) {
    __builtin_memcpy(d, s, n & 2047);
}
void NAME(large)(unsigned char *restrict d, const unsigned char *restrict s, unsigned n) {
    d = __builtin_assume_aligned(d, 64); s = __builtin_assume_aligned(s, 64);
    __builtin_memcpy(d, s, 1216);
}
void NAME(short_aligned)(unsigned char *restrict d, const unsigned char *restrict s, unsigned n) {
    d = __builtin_assume_aligned(d, 64); s = __builtin_assume_aligned(s, 64);
    __builtin_memcpy(d, s, 64);
}
void NAME(tail)(unsigned char *restrict d, const unsigned char *restrict s, unsigned n) {
    d = __builtin_assume_aligned(d, 16); s = __builtin_assume_aligned(s, 16);
    __builtin_memcpy(d, s, 1043);
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef void (*copy_fn)(unsigned char *,const unsigned char *,unsigned);
#define DECL(n) void original_##n(unsigned char *,const unsigned char *,unsigned); \
                void lifted_##n(unsigned char *,const unsigned char *,unsigned);
DECL(dynamic) DECL(bounded) DECL(large) DECL(short_aligned) DECL(tail)
static uint64_t state = 0x876124dfa981ULL;
static uint64_t random_word(void) { state^=state<<13;state^=state>>7;state^=state<<17;return state; }
int main(void) {
    copy_fn original[]={original_dynamic,original_bounded,original_large,original_short_aligned,original_tail};
    copy_fn lifted[]={lifted_dynamic,lifted_bounded,lifted_large,lifted_short_aligned,lifted_tail};
    static const unsigned edges[]={0,1,7,8,15,16,127,128,1023,1024,1215,1216,2047};
    _Alignas(64) unsigned char source[2304], before[2304], after[2304], snapshot[2304];
    for (unsigned i=0;i<10000;++i) {
        for(unsigned j=0;j<2304;++j){source[j]=random_word();before[j]=random_word();}
        memcpy(snapshot,source,sizeof(source));
        unsigned n=i<sizeof(edges)/sizeof(edges[0])?edges[i]:(unsigned)random_word()%2048;
        for(unsigned f=0;f<5;++f) {
            memcpy(after,before,sizeof(before));
            _Alignas(64) unsigned char expected[2304]; memcpy(expected,before,sizeof(before));
            original[f](expected+64,source+64,n); lifted[f](after+64,source+64,n);
            if(memcmp(expected,after,sizeof(after)) || memcmp(source,snapshot,sizeof(source))) {
                fprintf(stderr,"copy mismatch fixture=%u case=%u length=%u\n",f,i,n);return 1;
            }
        }
    }
    puts("50000 native memcpy comparisons: zero/tails/alignment/bounds/guard bytes pass");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    plugin = Path(os.environ.get('P_MEMCPY_PLUGIN', '.build/p-x86-active/lifter.so')).resolve()
    with tempfile.TemporaryDirectory(prefix='p-memcpy-loops-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        (out / 'harness.c').write_text(HARNESS)
        (out / 'table.tsv').write_text('')
        for prefix in ('original_', 'lifted_'):
            subprocess.run(list(map(str, ('clang', '-O1', '-g', '-fno-builtin', '-fno-vectorize', '-fno-slp-vectorize', '-fno-pic', '-fno-pie', '-DPREFIX=' + prefix, '-emit-llvm', '-c', out / 'source.c', '-o', out / (prefix + '.bc')))), check=True)
        subprocess.run(list(map(str, ('opt', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,verify', out / 'lifted_.bc', '-o', out / 'lowered.bc'))), check=True, env={**os.environ, 'P_X86_TABLE': str(out / 'table.tsv')})
        for source, target in [('original_.bc','original.o'),('lowered.bc','lifted.o')]:
            subprocess.run(list(map(str, ('llc', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj', out / source, '-o', out / target))), check=True)
        subprocess.run(list(map(str, ('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'lowered.bc', '-o', out / 'bpf.o'))), check=True)
        subprocess.run(list(map(str, ('clang', '-O2', '-no-pie', out / 'harness.c', out / 'original.o', out / 'lifted.o', '-o', out / 'compare'))), check=True)
        subprocess.run(list(map(str, (out / 'compare',))), check=True)

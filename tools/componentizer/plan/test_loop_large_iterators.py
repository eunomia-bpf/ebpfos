#!/usr/bin/env python3
"""Differential for two-level stock iterators across full-span boundaries."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
#include <stdint.h>
volatile uint64_t prelude, completion;
__attribute__((noinline)) uint64_t walk(volatile uint64_t *out,
                                      uint64_t limit, uint64_t stop) {
    ++prelude;
    uint64_t i;
    for (i = 0; i < 25165837 && i < limit; ++i) {
        if (i == stop) break;
        *out = *out * 1664525 + i;
    }
    ++completion;
    return i;
}
'''
HARNESS = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
uint64_t walk(volatile uint64_t *, uint64_t, uint64_t);
uint64_t baseline(volatile uint64_t *, uint64_t, uint64_t);
extern volatile uint64_t prelude, completion, baseline_prelude, baseline_completion;
struct iterator { int current, end; };
static struct iterator *live[2];
static unsigned starts, finishes;
int bpf_iter_num_new(struct iterator *it, int start, int end) {
    if (start < 0 || end < start || end - start > 8388608) abort();
    if (it == live[0] || it == live[1]) abort();
    if (!live[0]) live[0] = it;
    else if (!live[1]) live[1] = it;
    else abort();
    it->current = start - 1; it->end = end; ++starts; return 0;
}
int *bpf_iter_num_next(struct iterator *it) {
    if (it != live[0] && it != live[1]) abort();
    if (it->current + 1 == it->end) return 0;
    ++it->current; return &it->current;
}
void bpf_iter_num_destroy(struct iterator *it) {
    if (it == live[0]) live[0] = 0;
    else if (it == live[1]) live[1] = 0;
    else abort();
    ++finishes;
}
int main(void) {
    const uint64_t limits[] = {0, 1, 8388607, 8388608, 8388609,
                              16777216, 16777217, 25165837, 25165838};
    uint64_t state = 7;
    for (unsigned i = 0; i < 12; ++i) {
        state ^= state << 13; state ^= state >> 7; state ^= state << 17;
        uint64_t limit = i < 9 ? limits[i] : 25165837;
        uint64_t stop = i < 9 ? UINT64_MAX : limits[i - 6] + 3;
        uint64_t a = state, b = state;
        starts = finishes = prelude = completion = baseline_prelude = baseline_completion = 0;
        uint64_t expected = baseline(&a, limit, stop);
        uint64_t actual = walk(&b, limit, stop);
        if (actual != expected || a != b || starts != finishes ||
            live[0] || live[1] || prelude != 1 || completion != 1 ||
            baseline_prelude != 1 || baseline_completion != 1) {
            fprintf(stderr, "case %u limit=%llu stop=%llu expected=%llu actual=%llu scopes=%u/%u\n",
                    i, (unsigned long long)limit, (unsigned long long)stop,
                    (unsigned long long)expected, (unsigned long long)actual, starts, finishes);
            return 1;
        }
    }
    puts("LOOP_LARGE_ITERATORS_NATIVE_PASS cases=12 spans=8388608 early_cleanup=both effects=once");
}
'''


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    plugin = Path(os.environ.get('P_LARGE_LOOP_PLUGIN', ROOT / '.build/p-loop-large/loops.so'))
    with tempfile.TemporaryDirectory(prefix='p-loop-large-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        (work / 'harness.c').write_text(HARNESS)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-Dwalk=baseline', '-Dprelude=baseline_prelude',
            '-Dcompletion=baseline_completion', '-c', work / 'source.c', '-o', work / 'baseline.o')
        run('opt', '-load-pass-plugin=' + str(plugin),
            '-passes=p-loop-iterators,verify',
            work / 'source.bc', '-o', work / 'lifted.bc', env=dict(os.environ, P_LOOP_ROOT='walk'))
        run('clang', '-O2', '-c', work / 'lifted.bc', '-o', work / 'lifted.o')
        run('cc', '-O2', work / 'harness.c', work / 'baseline.o', work / 'lifted.o', '-o', work / 'native')
        run(work / 'native')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'lifted.bc', '-o', work / 'lifted.bpf.o')


if __name__ == '__main__':
    main()

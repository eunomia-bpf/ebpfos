"""Generic linker-table compiler boundaries; no kernel/closure execution."""

import argparse

from pathlib import Path

import subprocess

def run(argv):
    subprocess.run(list(map(str, argv)), check=True)


def main():
    global a, flags, p, script, source
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    source = a.out / 'registry.c'
    source.write_text('''struct object { long value; };
struct object alpha={1}, beta={2};
static const struct object *entry_a __attribute__((section(".registry"),used))=&alpha;
static const struct object *entry_b __attribute__((section(".registry"),used))=&beta;
extern struct object *boundary[], *limit[];
struct object *probe(long value) {
 for(struct object **cursor=boundary;cursor<limit;cursor++)
  if((*cursor)->value==value)return *cursor;
 return 0;
}
struct object *first(void){return *boundary;}
struct object *unchecked(unsigned long index){return boundary[index];}
''')
    script = a.out / 'registry.lds'
    script.write_text('''SECTIONS { . = 0x10000; .text : { *(.text*) }
.data : { *(.data*) }
.registry : { boundary = .; *(.registry) limit = .; }
/DISCARD/ : { *(.eh_frame) *(.comment) *(.note*) } }
''')
    run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', a.out / 'registry.bc'])
    run(['clang-18', '-O1', '-g', '-c', source, '-o', a.out / 'registry.o'])
    run(['ld', '-T', script, a.out / 'registry.o', '-o', a.out / 'registry.elf'])
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs',
                                    '--libs', 'core', 'irreader', 'analysis', 'object'], text=True).split()
    run(['clang++-18', Path(__file__).with_suffix('.cpp'), '-O0', '-o', a.out / 'controls', *flags])
    run([a.out / 'controls', a.out / 'registry.bc', a.out / 'registry.elf'])

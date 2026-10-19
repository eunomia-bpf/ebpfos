#!/usr/bin/env python3
"""Real frontend controls: extern declaration evidence adds no executable code."""
import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', type=Path, required=True)
    args = parser.parse_args()
    tools = args.tools.resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'source.c'
        source.write_text('''
struct object { unsigned long count; void *cookie; };
extern struct object record;
extern volatile unsigned counter;
extern unsigned tagged __attribute__((btf_decl_tag("keep_obligation")));
extern unsigned alias __asm__("native_alias");
extern unsigned unknown __attribute__((annotate("unsupported")));
extern unsigned defined_alias __asm__("defined");
unsigned defined __attribute__((btf_decl_tag("definition_tag"))) = 9;
extern unsigned long format_decl(struct object *, const char *, ...) __asm__("native_format");
extern unsigned long annotated(const char *, ...) __attribute__((btf_decl_tag("keep_function")));
extern unsigned long annotated_parameter(const char * __attribute__((btf_decl_tag("keep_parameter"))), ...);
struct flexible { unsigned length; char data[]; };
extern unsigned fixed_decl(struct flexible *, unsigned) __asm__("native_fixed");
extern unsigned fixed_tagged(struct flexible *) __attribute__((btf_decl_tag("keep_fixed")));
extern unsigned fixed_parameter(struct flexible * __attribute__((btf_decl_tag("keep_fixed_parameter"))));
extern unsigned callback_decl(struct flexible *) __asm__("native_callback");
extern unsigned callback_tagged(struct flexible *) __attribute__((btf_decl_tag("callback_obligation")));
extern unsigned dispatch(unsigned (*)(struct flexible *), struct flexible *);
unsigned (*callbacks[])(struct flexible *) = { callback_decl, callback_tagged };
unsigned long f(void) {
 return record.count + counter + tagged + alias + unknown + defined +
  format_decl(&record,"%u",counter) + annotated("%u",counter) +
  annotated_parameter("%u",counter) + fixed_decl((struct flexible *)&record, counter) +
  fixed_tagged((struct flexible *)&record) + fixed_parameter((struct flexible *)&record) +
  dispatch(callback_decl, (struct flexible *)&record);
}
''')
        roots = root / 'roots'
        roots.write_text('f\n')
        env = dict(os.environ, EBPFOS_SOURCE_ROOTS=str(roots))
        env.pop('EBPFOS_NATIVE_SET', None)
        for optimize in ['-O0', '-O2', '-Os']:
            base = ['clang-18', '-g', '-fno-eliminate-unused-debug-types', optimize,
                    '-S', '-emit-llvm', str(source), '-o', '-']
            original = subprocess.check_output(base, env=env, text=True)
            refreshed = subprocess.check_output(base + [
                '-Xclang', '-load', '-Xclang', str(tools / 'source-declarations.so'),
                '-Xclang', '-add-plugin', '-Xclang', 'ebpfos-source-declarations',
                '-fpass-plugin=' + str(tools / 'source-boundaries.so')], env=env, text=True)
            for name in ['record', 'counter', 'tagged', 'native_alias']:
                line = next(x for x in refreshed.splitlines() if x.startswith('@' + name + ' ='))
                assert '!dbg ' in line, (optimize, name)
            assert 'definition_tag' in refreshed
            assert 'DIGlobalVariable(name: "defined"' in refreshed
            assert 'keep_obligation' in refreshed
            assert 'DW_TAG_volatile_type' in refreshed
            assert 'DIGlobalVariable(name: "alias", linkageName: "native_alias"' in refreshed
            unknown = next(x for x in refreshed.splitlines() if x.startswith('@unknown ='))
            assert '!dbg ' not in unknown
            assert not any(x.startswith('@__ebpfos_source_decl_') for x in refreshed.splitlines())
            declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@native_format(' in x)
            assert '!dbg ' in declaration and '!ebpfos.source.value-abi ' in declaration
            assert 'DISubprogram(name: "format_decl", linkageName: "native_format"' in refreshed
            declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@native_fixed(' in x)
            assert '!dbg ' in declaration and '!ebpfos.source.value-abi ' in declaration
            assert 'DISubprogram(name: "fixed_decl", linkageName: "native_fixed"' in refreshed
            assert '!DISubrange(count: -1)' in refreshed
            declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@native_callback(' in x)
            assert '!dbg ' in declaration and '!ebpfos.source.value-abi ' in declaration
            for name in ['annotated', 'annotated_parameter', 'fixed_tagged', 'fixed_parameter', 'callback_tagged']:
                declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@'+name+'(' in x)
                assert '!ebpfos.source.value-abi ' not in declaration
            def body(text):
                value = re.search(r'define [^\n]*@f\([^\n]*\) [^\n]*\{(.*?)^}', text, re.S | re.M)[1]
                return re.sub(r', ![a-z_]+ !\d+', '', value)
            assert body(original) == body(refreshed), optimize
            machine = []
            for index, text in enumerate([original, refreshed]):
                obj = root / (str(index) + '.o')
                subprocess.run(['clang-18', '-c', '-x', 'ir', '-', '-o', str(obj)],
                               input=text, text=True, capture_output=True, check=True)
                dump = subprocess.check_output(['llvm-objdump-18', '-dr', str(obj)], text=True)
                machine.append(dump.split('Disassembly of section .text:', 1)[1])
            assert machine[0] == machine[1], optimize
            subprocess.run(['opt-18', '-passes=verify', '-disable-output'],
                           input=refreshed, text=True, capture_output=True, check=True)
            print(optimize + ',declaration_types_tags_and_unchanged_body,pass')


if __name__ == '__main__':
    main()

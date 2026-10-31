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
#include <stdarg.h>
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
extern unsigned long variadic_callback_decl(struct flexible *, ...);
unsigned long (*variadic_callbacks[])(struct flexible *, ...) = { variadic_callback_decl };
typedef unsigned long word;
word scalar_tail(word x,...) {
 va_list ap;va_start(ap,x);word a=va_arg(ap,word),b=va_arg(ap,word);
 va_end(ap);return a+b;
}
word branch_tail(word x,...) {
 va_list ap;va_start(ap,x);word a;
 if(x)a=va_arg(ap,word);else a=va_arg(ap,unsigned long);
 va_end(ap);return a;
}
word mixed_width_tail(word x,...) {
 va_list ap;va_start(ap,x);int a=va_arg(ap,int);word b=va_arg(ap,word);
 va_end(ap);return a+b;
}
word conflicting_tail(word x,...) {
 va_list ap;va_start(ap,x);word a;
 if(x)a=va_arg(ap,word);else a=va_arg(ap,unsigned);
 va_end(ap);return a;
}
word copied_tail(word x,...) {
 va_list ap,copy;va_start(ap,x);va_copy(copy,ap);
 word a=va_arg(ap,word),b=va_arg(copy,word);
 va_end(ap);va_end(copy);return a+b;
}
word restart_tail(word x,...) {
 va_list ap;va_start(ap,x);word a=va_arg(ap,word);va_end(ap);
 va_start(ap,x);word b=va_arg(ap,word);va_end(ap);return a+b;
}
word tail_then_loop(word x,...) {
 va_list ap;va_start(ap,x);word a=va_arg(ap,word);
 while(x)--x;va_end(ap);return a;
}
word loop_then_tail(word x,...) {
 va_list ap;va_start(ap,x);while(x){}word a=va_arg(ap,word);va_end(ap);return a;
}
word infinite_conflicting_tail(word x,...) {
 va_list ap;va_start(ap,x);
 if(x){unsigned a=va_arg(ap,unsigned);(void)a;for(;;){}}
 word a=va_arg(ap,word);va_end(ap);return a;
}
word bitprecise_tail(word x,...) {
 va_list ap;va_start(ap,x);unsigned _BitInt(33) a=va_arg(ap,unsigned _BitInt(33));
 va_end(ap);return a;
}
word optional_tail(word x,...) {
 va_list ap;va_start(ap,x);word a=x?va_arg(ap,word):0;va_end(ap);return a;
}
word unbounded_tail(word x,...) {
 va_list ap;va_start(ap,x);word a=0;
 while(x--)a+=va_arg(ap,word);va_end(ap);return a;
}
void *pointer_tail(word x,...) {
 va_list ap;va_start(ap,x);void *a=va_arg(ap,void *);va_end(ap);return a;
}
struct object record_tail(word x,...) {
 va_list ap;va_start(ap,x);struct object a=va_arg(ap,struct object);va_end(ap);return a;
}
extern void list_escape(va_list);
word escaped_tail(word x,...) {
 va_list ap;va_start(ap,x);list_escape(ap);word a=va_arg(ap,word);va_end(ap);return a;
}
word assembly_tail(word x,...) {
 va_list ap;va_start(ap,x);__asm__ volatile("" ::: "memory");
 word a=va_arg(ap,word);va_end(ap);return a;
}
word mutated_tail(word x,...) {
 va_list ap;va_start(ap,x);ap[0].gp_offset=0;
 word a=va_arg(ap,word);va_end(ap);return a;
}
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
            declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@variadic_callback_decl(' in x)
            assert '!dbg ' in declaration and '!ebpfos.source.value-abi ' in declaration
            for name in ['annotated', 'annotated_parameter', 'fixed_tagged', 'fixed_parameter', 'callback_tagged']:
                declaration = next(x for x in refreshed.splitlines() if x.startswith('declare ') and '@'+name+'(' in x)
                assert '!ebpfos.source.value-abi ' not in declaration
            def body(text):
                value = re.search(r'define [^\n]*@f\([^\n]*\) [^\n]*\{(.*?)^}', text, re.S | re.M)[1]
                return re.sub(r', ![a-z_]+ !\d+', '', value)
            metadata = dict(re.findall(r'^!(\d+) = (.+)$', refreshed, re.M))
            def tail(name):
                scope=re.search(r'^define [^\n]*@'+name+r'\([^\n]*!dbg !(\d+)',refreshed,re.M)
                assert scope,name
                annotations=re.search(r'annotations: !(\d+)',metadata[scope[1]])
                if not annotations:return None
                values=' '.join(metadata[node] for node in re.findall(r'!(\d+)',metadata[annotations[1]]))
                match=re.search(r'native:variadic_scalar_tail:([su0-9,]+)',values)
                return match[1] if match else None
            for name,required in [('scalar_tail','u64,u64'),('branch_tail','u64'),('mixed_width_tail','s32,u64'),('copied_tail','u64'),('restart_tail','u64'),('tail_then_loop','u64')]:
                assert tail(name)==required,(optimize,name,tail(name))
            for name in ['infinite_conflicting_tail','bitprecise_tail','conflicting_tail','loop_then_tail','optional_tail','unbounded_tail','pointer_tail','record_tail','escaped_tail','assembly_tail','mutated_tail']:
                assert tail(name) is None,(optimize,name,tail(name))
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

        # ABI alignment comes from the C frontend, including natural packing
        # and typedef overrides that share the same BTF fields and byte size.
        from tools.componentizer.tests.test_abi_frame_types import btf_types
        import struct
        source.write_text("""
struct natural { unsigned long lo,hi; };
struct explicit16 { unsigned long lo,hi; } __attribute__((aligned(16)));
struct natural128 { unsigned __int128 value; };
struct packed128 { unsigned __int128 value; } __attribute__((packed));
union choice { unsigned __int128 value; unsigned long words[2]; };
typedef struct natural alias32 __attribute__((aligned(32)));
struct natural a; struct explicit16 b; struct natural128 c; struct packed128 d;
union choice e; alias32 f;
unsigned read_alignment(void) { return _Alignof(alias32)+_Alignof(struct natural); }
""")
        frontend=['-Xclang','-load','-Xclang',str(tools/'source-declarations.so'),
                  '-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations',
                  '-Xclang','-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types']
        for name,target in [('bpf',['-target','bpf']),('native',[])]:
            obj=root/(name+'-align.o')
            subprocess.run(['clang-18','-O1','-g',*frontend,*target,'-c',source,'-o',obj],check=True)
            if name=='native':subprocess.run(['pahole','-J',obj],check=True)
            records=btf_types(obj)
            for type_name,alignment in [('natural',8),('explicit16',16),('natural128',16),
                                         ('packed128',1),('choice',16),('alias32',32)]:
                ids={i for i,t in records.items() if t['name']==type_name and t['kind'] in (4,5,8)}
                assert ids, (name,type_name)
                assert any(t['kind']==17 and t['target'] in ids and
                           t['name']=='bpf:abi-align:'+str(alignment) and
                           struct.unpack('<i',t['payload'])[0]==-1 for t in records.values()), (name,type_name)
            assert not any('__ebpfos_source_decl_' in t['name'] for t in records.values())
        print('C record and typedef alignments preserved in native and BPF BTF')

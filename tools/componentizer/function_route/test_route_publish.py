#!/usr/bin/env python3
"""Exercise the C++ admission wrapper and its binary BTF (host diagnostics)."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r'''
long observed;
__attribute__((noinline)) long scalar(signed char a, unsigned short b, unsigned long c) {
    observed = a - b + c; return observed;
}
__attribute__((noinline)) void effect(long n) { observed = n; }
__attribute__((noinline)) int *pointer(int *p) { observed = *p; return p; }
struct node { unsigned long value; struct node *next; };
__attribute__((noinline)) unsigned long node_value(struct node *p) { return p->value; }
__attribute__((noinline)) struct node *borrowed(struct node *p, int choose) {
    typedef struct node *local_pointer;
    local_pointer result = choose ? p : (void *)0;
    return result;
}
struct pair { unsigned long first, second; };
__attribute__((noinline)) unsigned long aggregate(struct pair p, unsigned long n) {
    observed = p.first - p.second + n; return observed;
}
__attribute__((noinline)) unsigned long wide(signed char a, unsigned short b,
    unsigned long c, unsigned long d, unsigned long e, unsigned long f) {
    return a - b + c + d * 3 + e * 5 + f * 7;
}
__attribute__((noinline)) unsigned long byvalue(unsigned long a,unsigned long b,
    unsigned long c,unsigned long d,unsigned long e,struct pair p,unsigned long f) {
    return a+b*3+c*5+d*7+e*11+p.first*13+p.second*17+f*19;
}
struct __attribute__((packed)) packed_record { unsigned char tag; unsigned long value; };
__attribute__((noinline)) unsigned long packed_value(unsigned long a,struct packed_record p,unsigned long b) {
    return a+p.tag*7+p.value*3+b*11;
}
'''
CHECK = r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    struct bpf_object *object = bpf_object__open_file(argv[1], 0);
    if (libbpf_get_error(object)) return 8;
    int programs = 0;
    struct bpf_program *program;
    bpf_object__for_each_program(program,object) {
        if (strcmp(bpf_program__name(program),"ebpfos_program")) return 9;
        programs++;
    }
    bpf_object__close(object);
    if (programs != 1) return 10;
    struct btf *btf = btf__parse(argv[1], 0);
    if (libbpf_get_error(btf)) return 2;
    int native = btf__find_by_name_kind(btf, "ebpfos_function_entry", BTF_KIND_FUNC);
    int root = btf__find_by_name_kind(btf, "ebpfos_program", BTF_KIND_FUNC);
    if (native < 0 || root < 0) return 3;
    const struct btf_type *np = btf__type_by_id(btf, btf__type_by_id(btf,native)->type);
    const struct btf_type *rp = btf__type_by_id(btf, btf__type_by_id(btf,root)->type);
    if (!btf_is_func_proto(np) || btf_vlen(np) != 3 || btf__resolve_size(btf,np->type) != 8) return 4;
    if (!btf_is_func_proto(rp) || btf_vlen(rp) != 1 || btf__resolve_size(btf,rp->type) != 4) return 5;
    const struct btf_param *param = btf_params(rp);
    if (strcmp(btf__name_by_offset(btf,param->name_off),"ctx")) return 6;
    for (int i=0; i<3; i++) if (!btf_params(np)[i].name_off) return 7;
    btf__free(btf); return 0;
}
'''

POINTER_CHECK = r'''
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    struct bpf_object *object = bpf_object__open_file(argv[1], 0);
    if (libbpf_get_error(object)) return 2;
    struct bpf_map *map = bpf_object__find_map_by_name(object,"ebpfos_result");
    if (!map || bpf_map__type(map)!=BPF_MAP_TYPE_PERCPU_ARRAY ||
        bpf_map__max_entries(map)!=1 || bpf_map__value_size(map)!=8) return 3;
    const struct btf *btf=bpf_object__btf(object);
    const struct btf_type *value=btf__type_by_id(btf,bpf_map__btf_value_type_id(map));
    if (!btf_is_struct(value) || btf_vlen(value)!=1 || btf_member_bit_offset(value,0)) return 4;
    int declared=0;
    for (unsigned i=1;i<btf__type_cnt(btf);i++) {
        const struct btf_type *tag=btf__type_by_id(btf,i);
        if (btf_is_decl_tag(tag) && tag->type==bpf_map__btf_value_type_id(map) &&
            btf_decl_tag(tag)->component_idx==-1 &&
            !strcmp(btf__name_by_offset(btf,tag->name_off),"ebpfos.component.pointer_result")) declared++;
    }
    if (declared!=1) return 15;
    const struct btf_type *pointer=btf__type_by_id(btf,btf_members(value)[0].type);
    if (!btf_is_ptr(pointer)) return 5;
    const struct btf_type *tag=btf__type_by_id(btf,pointer->type);
    if (!btf_is_type_tag(tag) || strcmp(btf__name_by_offset(btf,tag->name_off),"kptr_untrusted")) return 6;
    const struct btf_type *node=btf__type_by_id(btf,tag->type);
    if (!btf_is_struct(node) || node->size!=16 || btf_vlen(node)!=2 ||
        strcmp(btf__name_by_offset(btf,node->name_off),"node")) return 7;
    const struct btf_type *next=btf__type_by_id(btf,btf_members(node)[1].type);
    if (!btf_is_ptr(next) || next->type!=tag->type) return 8;
    int helper=btf__find_by_name_kind(btf,"ebpfos_typed_body",BTF_KIND_FUNC);
    if (helper<0 || btf_vlen(btf__type_by_id(btf,helper))!=BTF_FUNC_STATIC) return 9;
    int body=btf__find_by_name_kind(btf,"borrowed",BTF_KIND_FUNC);
    if (body<0 || btf_vlen(btf__type_by_id(btf,body))!=BTF_FUNC_STATIC) return 16;
    if (btf__find_by_name_kind(btf,"ebpfos_function_entry",BTF_KIND_FUNC)>=0) return 10;
    /* libbpf changes extern FUNC linkage in its working BTF during open. */
    struct btf *raw=btf__parse(argv[1],0);
    if (libbpf_get_error(raw)) return 15;
    btf=raw;
    int capture=btf__find_by_name_kind(btf,"bpf_ebpfos_component_pointer_result",BTF_KIND_FUNC);
    if (capture<0 || btf_vlen(btf__type_by_id(btf,capture))!=BTF_FUNC_EXTERN) return 11;
    const struct btf_type *proto=btf__type_by_id(btf,btf__type_by_id(btf,capture)->type);
    if (proto->type || btf_vlen(proto)!=2) return 12;
    const struct btf_type *aux=btf__type_by_id(btf,btf_params(proto)[1].type);
    if (!btf_is_ptr(aux)) return 13;
    aux=btf__type_by_id(btf,aux->type);
    if (!btf_is_struct(aux) || strcmp(btf__name_by_offset(btf,aux->name_off),"bpf_prog_aux")) return 14;
    btf__free(raw);bpf_object__close(object);return 0;
}
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True, text=True, **kwargs)


class PublishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='route-publish-')
        cls.work = Path(cls.tmp.name)
        cls.plugins = Path(os.environ.get('ROUTE_PLUGIN_DIR', ROOT / '.build/i-indirect'))
        (cls.work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-fPIC', '-emit-llvm', '-c', cls.work / 'source.c', '-o', cls.work / 'source.bc')
        run('clang', '-O1', '-g', '-c', cls.work / 'source.c', '-o', cls.work / 'source.o')
        run('pahole', '-J', cls.work / 'source.o')
        cls.env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(cls.work / 'source.o'),
                   'EBPFOS_ROUTE_NATIVE_ABI': str(cls.work / 'source.bc')}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def emit_bitcode(self, name, source=None, btf=None):
        env = {**self.env, 'EBPFOS_ROUTE_SYMBOL': name}
        if btf: env['EBPFOS_ROUTE_BTF'] = str(btf)
        output = self.work / (name + '.bc')
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-entry,verify', source or self.work / 'source.bc', '-o', output, env=env)
        result = run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_publish.so'),
                     '-passes=ebpfos-route-publish-entry,verify', output, '-o', output, env=env)
        run('opt', '-load-pass-plugin=' + str(self.plugins / 'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify', '-disable-output', output, env=env)
        return output, json.loads(result.stdout)[name]

    def emit(self, name):
        output, info = self.emit_bitcode(name)
        run('clang', '-shared', '-fPIC', output, '-o', output.with_suffix('.so'))
        return ctypes.CDLL(str(output.with_suffix('.so'))), info

    def test_scalar_result_is_native_long_and_load_root_returns_only_zero(self):
        lib, info = self.emit('scalar')
        entry = lib.ebpfos_function_entry
        entry.argtypes, entry.restype = [ctypes.c_byte, ctypes.c_ushort, ctypes.c_ulong], ctypes.c_long
        root = lib.ebpfos_program
        root.argtypes, root.restype = [ctypes.c_void_p], ctypes.c_int
        for a, b, c in [(-7, 65530, 11), (127, 0, 1 << 40), (-128, 3, 0)]:
            expected = a - b + c
            self.assertEqual(entry(a, b, c), expected)
            frame = (ctypes.c_uint64 * 3)(a, b, c)
            self.assertEqual(root(frame), 0)
            self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, expected)
        self.assertEqual(info['typed_entry'], 'ebpfos_function_entry')
        self.assertEqual(info['entry'], 'ebpfos_program')
        self.assertEqual(info['argument_words'], 3)

    def test_void_result_preserves_actual_type(self):
        lib, _ = self.emit('effect')
        lib.ebpfos_function_entry.argtypes = [ctypes.c_long]
        lib.ebpfos_function_entry.restype = None
        lib.ebpfos_function_entry(1 << 41)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, 1 << 41)

    def test_wide_native_signature_uses_checked_root_and_private_packing(self):
        output,info=self.emit_bitcode('wide')
        self.assertEqual(info['entry_mode'],'typed-native-context')
        self.assertEqual(info['typed_entry'],'')
        self.assertEqual(info['argument_words'],6)
        capture=self.work/'capture.c'
        capture.write_text('unsigned long captured;\n'
            'void bpf_ebpfos_component_result(unsigned long value, void *aux) { captured=value; }\n')
        shared=self.work/'wide.so'
        run('clang','-shared','-fPIC',output,capture,'-o',shared)
        library=ctypes.CDLL(str(shared))
        library.ebpfos_program.argtypes=[ctypes.c_void_p]
        library.ebpfos_program.restype=ctypes.c_int
        for a,b,c,d,e,f in [(-128,65535,1<<40,7,9,11),(127,0,0,1<<63,3,5)]:
            frame=(ctypes.c_uint64*6)(a,b,c,d,e,f)
            self.assertEqual(library.ebpfos_program(frame),0)
            self.assertEqual(ctypes.c_ulong.in_dll(library,'captured').value,
                ctypes.c_ulong(a-b+c+d*3+e*5+f*7).value)
        abi=Path(os.environ.get('ROUTE_ABI_PLUGIN',ROOT/'.build/r-de109-route/compiler/abi.so'))
        run('opt','-load-pass-plugin='+str(abi),
            '-passes=ebpfos-pack-defined-abi,internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',output,'-o',output)
        env={**self.env,'EBPFOS_ROUTE_SYMBOL':'wide'}
        run('opt','-load-pass-plugin='+str(self.plugins/'route_entry.so'),
            '-passes=ebpfos-route-validate-entry,verify','-disable-output',output,env=env)
        obj=self.work/'wide-program.o'
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj)
        libbpf=ctypes.CDLL(str(ROOT/'.build/libbpf-syscall-probe/build/libbpf.so'))
        libbpf.bpf_object__open_file.argtypes=[ctypes.c_char_p,ctypes.c_void_p]
        libbpf.bpf_object__open_file.restype=ctypes.c_void_p
        libbpf.libbpf_get_error.argtypes=[ctypes.c_void_p]
        libbpf.libbpf_get_error.restype=ctypes.c_long
        libbpf.bpf_object__close.argtypes=[ctypes.c_void_p]
        opened=libbpf.bpf_object__open_file(os.fsencode(obj),None)
        self.assertEqual(libbpf.libbpf_get_error(opened),0)
        libbpf.bpf_object__close(opened)
        symbols=run('llvm-nm',obj).stdout
        self.assertNotIn('ebpfos_function_entry',symbols)

    def test_wide_checked_root_rejects_changed_entry_abi(self):
        output,_=self.emit_bitcode('wide')
        run('opt','-passes=internalize,globaldce,verify','-internalize-public-api-list=ebpfos_entry_license',
            output,'-o',output)
        # The retained context contract must not silently validate an entry
        # eliminated by a later pass.
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            run('opt','-load-pass-plugin='+str(self.plugins/'route_entry.so'),
                '-passes=ebpfos-route-validate-entry,verify','-disable-output',output,env=self.env)
        self.assertIn('native context entry',failure.exception.stderr)

    def test_duplicate_native_record_names_keep_exact_context_identity(self):
        helper=self.work/'native-record-names'
        lib=ROOT/'.build/libbpf-syscall-probe/build'
        run('clang++',ROOT/'tools/componentizer/function_route/test_native_record_names.cpp',
            '-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',helper)
        self.assertEqual(self.emit_bitcode('node_value')[1]['entry_mode'],'typed-export')
        capture=self.work/'node-capture.c'
        capture.write_text('unsigned long captured;\n'
            'void bpf_ebpfos_component_result(unsigned long value, void *aux) { captured=value; }\n')
        for variant in ('same','conflict'):
            with self.subTest(variant=variant):
                dictionary=self.work/(variant+'.btf')
                run(helper,self.work/'source.o',dictionary,variant)
                output,info=self.emit_bitcode('node_value',btf=dictionary)
                self.assertEqual(info['entry_mode'],'typed-native-context')
                self.assertEqual(info['typed_entry'],'')
                self.assertEqual(info['argument_words'],1)
                shared=self.work/(variant+'.so')
                run('clang','-shared','-fPIC',output,capture,'-o',shared)
                library=ctypes.CDLL(str(shared))
                library.ebpfos_program.argtypes=[ctypes.c_void_p]
                library.ebpfos_program.restype=ctypes.c_int
                for value in (17,1<<42,(1<<64)-1):
                    node=(ctypes.c_uint64*2)(value,0)
                    frame=(ctypes.c_uint64*1)(ctypes.addressof(node))
                    self.assertEqual(library.ebpfos_program(frame),0)
                    self.assertEqual(ctypes.c_ulong.in_dll(library,'captured').value,value)
                env={**self.env,'EBPFOS_ROUTE_SYMBOL':'node_value','EBPFOS_ROUTE_BTF':str(dictionary)}
                run('opt','-load-pass-plugin='+str(self.plugins/'route_entry.so'),
                    '-passes=ebpfos-route-validate-entry,verify','-disable-output',output,env=env)
                run('opt','-passes=internalize,globaldce,verify',
                    '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',output,'-o',output)
                obj=self.work/(variant+'.o')
                run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj)
                symbols=run('llvm-nm',obj).stdout
                self.assertNotIn('ebpfos_function_entry',symbols)
                self.assertIn(' t node_value',symbols)

    def test_stack_byval_struct_preserves_native_word_order(self):
        output,info=self.emit_bitcode('byvalue')
        self.assertEqual(info['entry_mode'],'typed-native-context')
        self.assertEqual(info['argument_words'],8)
        capture=self.work/'byval-capture.c'
        capture.write_text('unsigned long captured;\n'
            'void bpf_ebpfos_component_result(unsigned long value, void *aux) { captured=value; }\n')
        shared=self.work/'byvalue.so'
        run('clang','-shared','-fPIC',output,capture,'-o',shared)
        library=ctypes.CDLL(str(shared))
        library.ebpfos_program.argtypes=[ctypes.c_void_p]
        library.ebpfos_program.restype=ctypes.c_int
        weights=[1,3,5,7,11,13,17,19]
        for words in [list(range(8)),[(1<<64)-3,1<<63,1<<40,3,4,5,6,7]]:
            frame=(ctypes.c_uint64*8)(*words)
            self.assertEqual(library.ebpfos_program(frame),0)
            self.assertEqual(ctypes.c_ulong.in_dll(library,'captured').value,
                ctypes.c_ulong(sum(a*b for a,b in zip(words,weights))).value)
        run('opt','-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',output,'-o',output)
        obj=self.work/'byvalue-program.o'
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj)

    def test_packed_byval_decodes_full_context_slots(self):
        output,info=self.emit_bitcode('packed_value')
        self.assertEqual(info['entry_mode'],'typed-native-context')
        self.assertEqual(info['argument_words'],4)
        capture=self.work/'packed-capture.c'
        capture.write_text('unsigned long captured;\n'
            'void bpf_ebpfos_component_result(unsigned long value, void *aux) { captured=value; }\n')
        shared=self.work/'packed-value.so'
        run('clang','-shared','-fPIC',output,capture,'-o',shared)
        library=ctypes.CDLL(str(shared))
        library.ebpfos_program.argtypes=[ctypes.c_void_p]
        library.ebpfos_program.restype=ctypes.c_int
        for tag,value in [(0,0),(255,(1<<64)-1),(31,0xfedcba9812345678)]:
            payload=tag.to_bytes(1,'little')+value.to_bytes(8,'little')+b'\0'*7
            frame=(ctypes.c_uint64*4)(13,int.from_bytes(payload[:8],'little'),
                                     int.from_bytes(payload[8:],'little'),17)
            self.assertEqual(library.ebpfos_program(frame),0)
            self.assertEqual(ctypes.c_ulong.in_dll(library,'captured').value,
                             ctypes.c_ulong(13+tag*7+value*3+17*11).value)
        run('opt','-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',output,'-o',output)
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,
            '-o',self.work/'packed-value-program.o')

    def test_nonstruct_pointer_result_is_explicitly_unsupported(self):
        with self.assertRaises(subprocess.CalledProcessError) as failure:
            self.emit_bitcode('pointer')
        self.assertIn('publish_entry_nonstruct_pointer_result',failure.exception.stderr)

    def test_borrowed_pointer_channel_has_complete_recursive_native_btf(self):
        output, info = self.emit_bitcode('borrowed')
        self.assertEqual(info['entry_mode'],'typed-pointer-context')
        self.assertEqual(info['typed_entry'],'ebpfos_typed_body')
        run('opt','-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license', output,'-o',output)
        run('opt','-load-pass-plugin='+str(self.plugins/'route_publish.so'),
            '-passes=ebpfos-route-finalize-maps,verify',output,'-o',output)
        obj=self.work/'pointer-program.o'
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj)
        (self.work/'pointer-check.c').write_text(POINTER_CHECK)
        run('clang','-I', ROOT/'kernel/tools/lib',self.work/'pointer-check.c',
            '-L',ROOT/'.build/libbpf-syscall-probe/build','-lbpf',
            '-Wl,-rpath,'+str(ROOT/'.build/libbpf-syscall-probe/build'),'-o',self.work/'pointer-check')
        run(self.work/'pointer-check',obj)

    def test_later_maps_share_the_retained_map_section_and_keep_valid_btf(self):
        source=self.work/'with-map.c'
        source.write_text(SOURCE+r'''
struct { int (*type)[2]; int (*max_entries)[1]; unsigned *key; unsigned long *value; }
    other_map __attribute__((section(".maps"),used));
''')
        bc,obj=source.with_suffix('.bc'),source.with_suffix('.o')
        run('clang','-O1','-g','-emit-llvm','-c',source,'-o',bc)
        run('clang','-O1','-g','-c',source,'-o',obj)
        run('pahole','-J',obj)
        output,_=self.emit_bitcode('borrowed',bc,obj)
        symbols=self.work/'empty-symbols.tsv'
        symbols.write_text('')
        env={**self.env,'EBPFOS_ROUTE_BTF':str(obj),'EBPFOS_NATIVE_ADDRESSES':str(symbols)}
        run('opt','-load-pass-plugin='+str(self.plugins/'route_globals.so'),
            '-load-pass-plugin='+str(self.plugins/'route_publish.so'),
            '-passes=ebpfos-native-globals,internalize,globaldce,ebpfos-route-finalize-maps,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',output,'-o',output,env=env)
        run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',obj)
        (self.work/'pointer-check.c').write_text(POINTER_CHECK)
        run('clang','-I',ROOT/'kernel/tools/lib',self.work/'pointer-check.c',
            '-L',ROOT/'.build/libbpf-syscall-probe/build','-lbpf',
            '-Wl,-rpath,'+str(ROOT/'.build/libbpf-syscall-probe/build'),'-o',self.work/'pointer-check')
        run(self.work/'pointer-check',obj)

    def test_by_value_pair_is_decoded_in_btf_order(self):
        lib, info = self.emit('aggregate')
        frame = (ctypes.c_uint64 * 3)(21, 7, 33)
        self.assertEqual(lib.ebpfos_program(frame), 0)
        self.assertEqual(ctypes.c_long.in_dll(lib, 'observed').value, 47)
        self.assertEqual(info['argument_words'], 3)

    def test_bpf_elf_keeps_distinct_native_and_admission_btf(self):
        self.emit('scalar')
        output = self.work / 'scalar.bc'
        run('opt', '-passes=internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_function_entry,ebpfos_program,ebpfos_entry_license',
            output, '-o', output)
        obj = self.work / 'program.o'
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', output, '-o', obj)
        (self.work / 'check.c').write_text(CHECK)
        run('clang', '-I', ROOT / 'kernel/tools/lib', self.work / 'check.c',
            '-L', ROOT / '.build/libbpf-syscall-probe/build', '-lbpf',
            '-Wl,-rpath,' + str(ROOT / '.build/libbpf-syscall-probe/build'), '-o', self.work / 'check')
        run(self.work / 'check', obj)


if __name__ == '__main__':
    unittest.main()

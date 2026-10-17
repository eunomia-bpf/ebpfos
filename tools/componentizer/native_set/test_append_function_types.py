#!/usr/bin/env python3
"""Retained type identity, complete graph reuse and new function contracts."""
import argparse
import ctypes as C
import json
from pathlib import Path
import struct
import subprocess

FIXTURE = r'''
#include <bpf/btf.h>
#include <linux/btf.h>
#include <cstdio>
#include <cstring>
#include <cassert>
static void emit(const char *path, bool source, const char *mode) {
 auto *b=btf__new_empty();assert(b);btf__set_pointer_size(b,8);
 int word=0,byte=0;
 if(source)word=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 byte=btf__add_int(b,"char",1,0);
 if(!source)word=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 int callback=btf__add_func_proto(b,source&&!strcmp(mode,"callback")?word:0),callback_ptr=btf__add_ptr(b,callback);
 bool forward=source&&(!strcmp(mode,"forward")||!strcmp(mode,"forwardtag"));
 int node=forward?btf__add_fwd(b,"node",BTF_FWD_STRUCT):btf__add_struct(b,"node",16);
 if(!forward) {
  assert(btf__add_field(b,"word",word,0,0)>=0);
  assert(btf__add_field(b,"callback",callback_ptr,64,0)>=0);
 }
 int child=btf__add_ptr(b,node),record=btf__add_struct(b,"payload",16);
 assert(btf__add_field(b,"byte",byte,0,0)>=0);
 assert(btf__add_field(b,"word",word,source&&!strcmp(mode,"offset")?16:32,0)>=0);
 assert(btf__add_field(b,"child",child,64,0)>=0);
 int root=source&&!strcmp(mode,"qualifier")?btf__add_const(b,record):record;
 int pointer=btf__add_ptr(b,root),proto=btf__add_func_proto(b,word);
 assert(btf__add_func_param(b,"value",pointer)>=0);
 int function=btf__add_func(b,source?"added":"retained",BTF_FUNC_GLOBAL,proto);
 assert(btf__add_decl_tag(b,source?"arg:nonnull":"arg:nullable",function,0)>0);
 if(source&&!strcmp(mode,"tag"))assert(btf__add_decl_tag(b,"owner:other",record,0)>0);
 if(!strcmp(mode,"oldtag")&&!source)assert(btf__add_decl_tag(b,"owner:old",node,0)>0);
 if(source&&!strcmp(mode,"forwardtag"))assert(btf__add_decl_tag(b,"owner:other",node,-1)>0);
 if(source&&!strcmp(mode,"duplicate"))assert(btf__add_func(b,"added",BTF_FUNC_GLOBAL,proto)>0);
 unsigned size=0;auto *raw=btf__raw_data(b,&size);auto *f=fopen(path,"wb");
 assert(f && fwrite(raw,1,size,f)==size && !fclose(f));btf__free(b);
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;emit(argv[1],false,argv[3]);emit(argv[2],true,argv[3]);
}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    receipts = []

    def run(label, args, expected=0):
        args = list(map(str, args))
        result = subprocess.run(args, capture_output=True)
        receipts.append(dict(case=label, argv=args, rc=result.returncode))
        (a.out/'commands.json').write_text(json.dumps(receipts, indent=2)+'\n')
        (a.out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        assert result.returncode == expected, (label, result.stderr)

    source = a.out/'fixture.cpp'
    source.write_text(FIXTURE)
    root = Path(__file__).resolve().parents[3]
    run('build', ['clang++-18', '-std=c++17', '-I'+str(root/'kernel/tools/lib'),
                  source, '-l:libbpf.so.1', '-lelf', '-lz', '-o', a.out/'fixture'])
    lib = C.CDLL('libbpf.so.1')
    lib.btf__parse.argtypes = [C.c_char_p, C.c_void_p]
    lib.btf__parse.restype = C.c_void_p
    lib.btf__type_by_id.argtypes = [C.c_void_p, C.c_uint]
    lib.btf__type_by_id.restype = C.POINTER(C.c_uint)
    lib.btf__find_by_name_kind.argtypes = [C.c_void_p, C.c_char_p, C.c_uint]
    lib.btf__find_by_name_kind.restype = C.c_int
    lib.btf__free.argtypes = [C.c_void_p]
    target, fresh, output = [a.out/name for name in ('old.btf', 'new.btf', 'out.btf')]
    for mode in ('equal', 'forward', 'qualifier', 'offset', 'tag', 'oldtag', 'callback', 'forwardtag'):
        run('fixture-'+mode, [a.out/'fixture', target, fresh, mode])
        before = target.read_bytes()
        if output.exists():
            output.unlink()
        if mode in ('offset', 'tag', 'oldtag', 'callback', 'forwardtag'):
            run('append-'+mode, [a.tool.resolve(), target, fresh, output, 'added'], 1)
            assert not output.exists()
            continue
        run('append-'+mode, [a.tool.resolve(), target, fresh, output, 'added'])
        after = output.read_bytes()
        # Header/string offsets can grow; every retained type and string stays.
        old = struct.unpack_from('<HBBIIIII', before)
        new = struct.unpack_from('<HBBIIIII', after)
        for index in (4, 6):
            assert before[old[3]+old[index]:old[3]+old[index]+old[index+1]] == \
                   after[new[3]+new[index]:new[3]+new[index]+old[index+1]]
        types = lib.btf__parse(str(output).encode(), None)
        find = lambda name, kind: lib.btf__find_by_name_kind(types, name.encode(), kind)
        kind = lambda ident: lib.btf__type_by_id(types, ident)
        original, added = find('retained', 12), find('added', 12)
        assert original > 0 and added > original
        original_arg = kind(kind(original)[2])[4]
        new_arg = kind(kind(added)[2])[4]
        assert (original_arg == new_arg) == (mode != 'qualifier')
        # A numeric ID and a declaration tag are separate contracts.
        assert b'arg:nullable\0' in after and b'arg:nonnull\0' in after
        lib.btf__free(types)
    if output.exists():
        output.unlink()
    run('fixture-duplicate', [a.out/'fixture', target, fresh, 'duplicate'])
    run('ambiguous-function', [a.tool.resolve(), target, fresh, output, 'added'], 1)
    assert not output.exists()
    run('missing-function', [a.tool.resolve(), target, fresh, output, 'missing'], 1)
    assert not output.exists()
    run('existing-function', [a.tool.resolve(), target, fresh, output, 'retained'], 1)
    assert not output.exists()
    print(json.dumps(dict(graph_controls=3, refusal_controls=8, kernel_execution=False)))


if __name__ == '__main__':
    main()

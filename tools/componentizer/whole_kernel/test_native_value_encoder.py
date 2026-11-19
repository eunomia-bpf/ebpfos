"""Native x86 value arguments retain logical BTF with the register filter enabled."""
import ctypes
import ctypes.util
import os
import subprocess

import pytest
from tools.kvm_guest import case_option


def test_native_value_prototypes(request, tmp_path):
    encoder = case_option(request, '--pahole')
    if not encoder:
        pytest.skip('add the native encoder under test to --guest-config')
    source = tmp_path/'values.c'
    source.write_text('''
typedef unsigned long word;
struct pair { word a,b; };
struct wide { word a,b,c; };
struct __attribute__((packed)) packed { char a; word b; };
#define FN __attribute__((noinline,used))
FN word scalar(word x) { return x*3; }
FN word pair_value(struct pair v,word x) { return v.a*3+v.b*5+x; }
FN word stack_value(struct wide v,word x) { return v.a*3+v.b*5+v.c*7+x; }
FN word rollback(word a,word b,word c,word d,word e,struct pair v,word z)
{ return a+b+c+d+e+v.a+v.b+z; }
FN word packed_value(struct packed v,word x) { return (unsigned char)v.a*3+v.b*5+x; }
FN word packed_stack(word a,word b,word c,word d,word e,word f,word g,struct packed v,word x)
{ return a+b+c+d+e+f+g+(unsigned char)v.a+v.b+x; }
FN word packed_stack_ignored(word a,word b,word c,word d,word e,word f,word g,struct packed v,word x)
{ return 0; }
FN struct wide hidden(word x) { return (struct wide){x*3,x*5,x*7}; }
FN struct packed hidden_packed(word x) { return (struct packed){x,x*7}; }
FN __attribute__((ms_abi)) word wrong_register(word x) { return x*3; }
FN __attribute__((ms_abi)) struct wide wrong_hidden(word x)
{ return (struct wide){x*3,x*5,x*7}; }
''')
    obj, encoded = tmp_path/'values.o', tmp_path/'values.btf'
    subprocess.run(['clang-18', '-O2', '-g', '-c', source, '-o', obj], check=True)
    subprocess.run([encoder, '-J', '--btf_features=optimized_func,consistent_func',
                    '--btf_encode_detached='+str(encoded), obj], check=True)
    lib = ctypes.CDLL(ctypes.util.find_library('bpf'))
    lib.btf__parse.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.btf__parse.restype = ctypes.c_void_p
    lib.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
    lib.btf__find_by_name_kind.restype = ctypes.c_int
    lib.libbpf_get_error.argtypes = [ctypes.c_void_p]
    lib.libbpf_get_error.restype = ctypes.c_long
    lib.btf__free.argtypes = [ctypes.c_void_p]
    btf = lib.btf__parse(os.fsencode(encoded), None)
    assert btf and not lib.libbpf_get_error(btf)
    try:
        for name in ['scalar', 'pair_value', 'stack_value', 'rollback', 'hidden', 'hidden_packed', 'packed_value', 'packed_stack', 'packed_stack_ignored']:
            assert lib.btf__find_by_name_kind(btf, name.encode(), 12) > 0, name
        for name in ['wrong_register', 'wrong_hidden']:
            assert lib.btf__find_by_name_kind(btf, name.encode(), 12) < 0, name
    finally:
        lib.btf__free(btf)

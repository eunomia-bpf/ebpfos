"""Read actual BTF function interfaces for compiler/import diagnostics."""
from tools.aot.elf import btf_dump
import argparse
import ctypes as C
import gzip
import json
from pathlib import Path


class Type(C.Structure):
    _fields_=[('name',C.c_uint32),('info',C.c_uint32),('target',C.c_uint32)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--btf',type=Path,required=True);p.add_argument('--base',type=Path)
    p.add_argument('--prefix',default='__ebpfos_scope_C_field_')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    records = (btf_dump(a.base) if a.base else []) + btf_dump(a.btf, a.base)
    types = {item['id']: item for item in records}
    kinds = ('UNKN', 'INT', 'PTR', 'ARRAY', 'STRUCT', 'UNION', 'ENUM', 'FWD',
             'TYPEDEF', 'VOLATILE', 'CONST', 'RESTRICT', 'FUNC', 'FUNC_PROTO',
             'VAR', 'DATASEC', 'FLOAT', 'DECL_TAG', 'TYPE_TAG', 'ENUM64')
    def name(item):return '' if item['name']=='(anon)' else item['name']
    def describe(index,seen=()):
        if not index:return dict(id=0,kind=0,name='void')
        item=types[index];kind=kinds.index(item['kind'])
        value=dict(id=index,kind=kind,name=name(item))
        if index in seen or len(seen)>=10:return value
        seen=(*seen,index)
        if kind in [2,8,9,10,11,18]:value['target']=describe(item['type_id'],seen)
        elif kind==13:
            value['return']=describe(item['ret_type_id'],seen)
            value['arguments']=[dict(name=name(param),type=describe(param['type_id'],seen))
                                for param in item['params']]
        elif kind==12:value['prototype']=describe(item['type_id'],seen)
        elif kind in [4,5]:value['size']=item['size'];value['members']=item['vlen']
        elif kind==1:value['size']=item['size']
        return value
    rows=[describe(index) for index,item in types.items()
          if item['kind']=='FUNC' and name(item).startswith(a.prefix)]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
    print(json.dumps(dict(functions=len(rows),output=str(a.out))))


def _legacy_main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--btf',type=Path,required=True);p.add_argument('--base',type=Path)
    p.add_argument('--prefix',default='__ebpfos_scope_C_field_')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();lib=C.CDLL('libbpf.so.1')
    for name,args,result in [('btf__parse',[C.c_char_p,C.c_void_p],C.c_void_p),
        ('btf__parse_split',[C.c_char_p,C.c_void_p],C.c_void_p),
        ('libbpf_get_error',[C.c_void_p],C.c_long),('btf__type_cnt',[C.c_void_p],C.c_uint32),
        ('btf__type_by_id',[C.c_void_p,C.c_uint32],C.POINTER(Type)),
        ('btf__name_by_offset',[C.c_void_p,C.c_uint32],C.c_char_p),('btf__free',[C.c_void_p],None)]:
        f=getattr(lib,name);f.argtypes=args;f.restype=result
    base=lib.btf__parse(bytes(a.base),None)if a.base else None
    if base and lib.libbpf_get_error(base):raise ValueError('invalid base BTF')
    btf=lib.btf__parse_split(bytes(a.btf),base)if base else lib.btf__parse(bytes(a.btf),None)
    if not btf or lib.libbpf_get_error(btf):raise ValueError('invalid input BTF')
    def name(offset):return lib.btf__name_by_offset(btf,offset).decode(errors='replace')
    def describe(index,seen=()):
        if not index:return dict(id=0,kind=0,name='void')
        t=lib.btf__type_by_id(btf,index).contents;kind=(t.info>>24)&31
        value=dict(id=index,kind=kind,name=name(t.name))
        if index in seen or len(seen)>=10:return value
        seen=(*seen,index)
        if kind in [2,8,9,10,11,18]:value['target']=describe(t.target,seen)
        elif kind==13:
            value['return']=describe(t.target,seen)
            params=(C.c_uint32*((t.info&65535)*2)).from_address(C.addressof(t)+C.sizeof(Type))
            value['arguments']=[dict(name=name(params[n*2]),type=describe(params[n*2+1],seen))
                                for n in range(t.info&65535)]
        elif kind==12:value['prototype']=describe(t.target,seen)
        elif kind in [4,5]:value['size']=t.target;value['members']=t.info&65535
        elif kind==1:value['size']=t.target
        return value
    rows=[]
    for index in range(1,lib.btf__type_cnt(btf)):
        t=lib.btf__type_by_id(btf,index).contents
        if (t.info>>24)&31==12 and name(t.name).startswith(a.prefix):rows.append(describe(index))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0))
    print(json.dumps(dict(functions=len(rows),output=str(a.out))))
    lib.btf__free(btf)
    if base:lib.btf__free(base)

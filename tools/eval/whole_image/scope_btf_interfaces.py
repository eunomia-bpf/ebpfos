"""Read actual BTF function interfaces for compiler/import diagnostics."""
from tools.aot.elf import btf_dump
import argparse
import gzip
import json
from pathlib import Path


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

"""Keep source CPU producers until binding; ordinary finite reads still lower."""

import argparse

import ctypes

import json

from pathlib import Path

import subprocess

commands=[]

def run(argv):
    argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
    commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(a.out/'commands.json').write_text(json.dumps(commands));r.check_returncode();return r.stdout

def load(table='__per_cpu_offset',kind='load'):
    return ' %index = zext i32 %cpu to i64\n %slot = getelementptr [8 x i64], ptr @'+table+', i64 0, i64 %index\n %offset = '+kind+' i64, ptr %slot'+(' monotonic'if kind=='load atomic'else'')+', align 8\n'

def pointer(offset='%offset'):
    return ' %bits = add i64 '+offset+', ptrtoint (ptr @template to i64)\n %address = inttoptr i64 %bits to ptr\n %value = load i64, ptr %address, align 8\n ret i64 %value\n}\n'

modules={}

def body(module,name):return module.split('@'+name+'(',1)[1].split('\n}',1)[0]

libs=[]

pairs=0


def main():
    global a, arm, cpu, data, expected, f, i, kind, lib, modules, name, out, p, pairs, path, plugin, summary, table, text, values
    p=argparse.ArgumentParser()
    p.add_argument('--before',type=Path,required=True)
    p.add_argument('--after',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    values=', '.join('i64 '+str(i*8) for i in range(8))
    data=', '.join('i64 '+str(i+100) for i in range(8))
    text='target datalayout = "e-p:64:64-i64:64-n32:64-S128"\ntarget triple = "bpf"\n@__per_cpu_offset = global [8 x i64] ['+values+']\n@ordinary = global [8 x i64] ['+values+']\n@template = global [8 x i64] ['+data+']\n'
    for name,table,kind in [('selected_cpu','__per_cpu_offset','load'),('volatile_cpu','__per_cpu_offset','load volatile'),('atomic_cpu','__per_cpu_offset','load atomic'),('foreign_table','ordinary','load')]:
        text+='define i64 @'+name+'(i32 %cpu) {\n'+load(table,kind)+pointer()
    text+='define i64 @direct_offset(i32 %cpu) {\n'+load()+' ret i64 %offset\n}\n'
    text+='define i64 @ordinary_read(i32 %cpu) {\n'+load('ordinary')+' ret i64 %offset\n}\n'
    text+='define i64 @modified_offset(i32 %cpu) {\n'+load()+' %modified = add i64 %offset, 0\n'+pointer('%modified')
    (a.out/'source.ll').write_text(text)
    run(['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
    for arm,plugin in [('before',a.before),('after',a.after)]:
        out=a.out/(arm+'.bc');run(['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-constant-table-loads,verify',a.out/'source.bc','-o',out]);modules[arm]=run(['llvm-dis-18',out,'-o','-'])
    assert 'switch i64' in body(modules['before'],'selected_cpu')
    assert 'switch i64' not in body(modules['after'],'selected_cpu')
    for name in ['direct_offset','ordinary_read','foreign_table','modified_offset']:
        assert 'switch i64'in body(modules['after'],name),name
    for arm in modules:
        for name in ['volatile_cpu','atomic_cpu']:assert 'switch i64'not in body(modules[arm],name)
    for arm in ['source','before','after']:
        path=(a.out/(arm+'.so')).resolve();run(['clang-18','-target','x86_64-linux-gnu','-O2','-shared','-fPIC',a.out/(arm+'.bc'),'-o',path]);lib=ctypes.CDLL(str(path));libs.append(lib)
        for name in ['selected_cpu','volatile_cpu','atomic_cpu','foreign_table','direct_offset','ordinary_read','modified_offset']:
            f=getattr(lib,name);f.argtypes=[ctypes.c_uint32];f.restype=ctypes.c_uint64
    for cpu in range(8):
        for name in ['selected_cpu','volatile_cpu','atomic_cpu','foreign_table','direct_offset','ordinary_read','modified_offset']:
            expected=cpu*8 if name in ['direct_offset','ordinary_read'] else 100+cpu
            assert all(getattr(lib,name)(cpu)==expected for lib in libs),(cpu,name);pairs+=1
    summary=dict(functions=7,valid_index_cases=pairs,arms=3,scope='host pass/defined source cases; no kernel admission')
    (a.out/'summary.json').write_text(json.dumps(summary))
    print(json.dumps(summary))

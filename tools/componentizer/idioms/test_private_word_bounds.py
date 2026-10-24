#!/usr/bin/env python3
"""Check exact private scalar/array allocations without granting pointer storage."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess

p=argparse.ArgumentParser(description=__doc__)
for name in ['before','after','image','out']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
cases={
    'private':('internal global i64 37',True),
    'private_constant':('internal constant i64 37',True),
    'external_definition':('global i64 37',False),
    'external_declaration':('external global i64',False),
    'externally_initialized':('internal externally_initialized global i64 37',False),
    'thread_local':('internal thread_local global i64 37',False),
    'pointer_cell':('internal global ptr null',False),
    'subword':('internal global i32 37',False),
    'array_word':('internal global [1 x i64] [i64 37]',True),
    'array_words':('internal global [2 x i64] zeroinitializer',True),
    'array_bytes':('internal global [8 x i8] zeroinitializer',True),
    'nested_array':('internal global [2 x [2 x i16]] zeroinitializer',True),
    'constant_array':('internal constant [8 x i8] zeroinitializer',True),
    'external_array':('global [8 x i8] zeroinitializer',False),
    'declared_array':('external global [8 x i8]',False),
    'initialized_array':('internal externally_initialized global [8 x i8] zeroinitializer',False),
    'thread_array':('internal thread_local global [8 x i8] zeroinitializer',False),
    'pointer_array':('internal global [2 x ptr] zeroinitializer',False),
    'record_array':('internal global [2 x {i64}] zeroinitializer',False),
    'large_array':('internal global [4097 x i8] zeroinitializer',False),
    'small_array':('internal global [7 x i8] zeroinitializer',False),
}
events=[];rows=[];env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve()))
for name,(declaration,expected) in cases.items():
    source='target datalayout="e-p:64:64-i64:64-n32:64"\n@word = '+declaration+'\n'
    for function in ['changed','unchanged']:
        source+='define i64 @'+function+'(i64 %index) {\n %p=getelementptr i64,ptr @word,i64 %index\n %v=load volatile i64,ptr %p\n ret i64 %v\n}\n'
    source+='!ebpfos.checked.functions=!{!0}\n!0=!{!"changed"}\n'
    path=a.out/(name+'.ll');path.write_text(source)
    for arm,plugin in [('before',a.before),('after',a.after)]:
        target=a.out/(name+'-'+arm+'.ll')
        argv=['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-checked-global-words,verify','-S',str(path),'-o',str(target)]
        q=subprocess.run(argv,env=env,capture_output=True);events.append(dict(argv=argv,rc=q.returncode))
        (a.out/(name+'-'+arm+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode()
        text=target.read_text()
        def body(function):return re.search(r'^define [^\n]*@'+function+r'\(.*?^}',text,re.M|re.S).group(0)
        inserted=any(token in body('changed')for token in ['global.word.index','typed.word.outside'])
        assert inserted==(expected and arm=='after'),(name,arm,text)
        assert not any(token in body('unchanged')for token in ['global.word.index','typed.word.outside'])
        rows.append(dict(case=name,arm=arm,inserted=inserted))
(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(events).encode()))
(a.out/'summary.json').write_text(json.dumps(dict(checks=len(rows),scope='host IR; no pointer or write authority added'))+'\n')
print(json.dumps(dict(checks=len(rows),passed=True)))

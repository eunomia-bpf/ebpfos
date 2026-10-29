"""Nested BTF migration converts leaves and excludes preserved live state."""
import ctypes as C
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


def test_nested_records_arrays_and_preserved_members(tmp_path):
    tool=build('migrate/version_pass.cpp')
    common='struct link {struct link *next,*prev;};struct stable {struct link node;unsigned lock,refs;void *owner;};\n'
    def schema(name,body):
        source=tmp_path/(name+'.c');out=tmp_path/(name+'.o')
        source.write_text(common+body+'\nstruct object instance;\n')
        subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',source,'-o',out],check=True)
        return out
    old=schema('old','struct cell {unsigned c,d;};struct payload {struct cell cells[2];};'
        'struct object {unsigned a,b;struct stable state;struct payload data;unsigned long spare[3];};')
    new=schema('new','struct cell {unsigned long c,d;};struct payload {struct cell cells[2];};'
        'struct object {unsigned long a;struct stable state;struct payload data;unsigned long b;};')
    def generate(target=new,extra=(),preserve=('state',)):
        return subprocess.run([tool,'--old-btf',old,'--new-btf',target,'--old-type','object','--new-type','object',
            '--elf',old,'--out',tmp_path/'migration.h','--llvm-out',tmp_path/'forward.bc',
            '--reverse-llvm-out',tmp_path/'reverse.bc','--field-paths',
            '--field-widen','a','--field-widen','b','--field-widen','data.cells[*].c',
            '--field-widen','data.cells[*].d','--field-remove','spare[*]',
            '--reverse-field-default','spare[*]=0',
            *[word for name in preserve for word in ['--field-preserve',name]],*extra],capture_output=True,text=True)
    result=generate();assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert report['field_paths'] and report['old_size']==report['new_size']==80
    assert report['copied']==6 and len(report['declared_removals'])==3
    assert {f['old_field']for f in report['declared_widens']}=={
        'a','b','data.cells[0].c','data.cells[0].d','data.cells[1].c','data.cells[1].d'}
    assert [(f['offset'],f['bytes'])for f in report['preserved_in_place']]==[(8,32)]
    calls=[]
    for name,symbol in [('forward','gm_migrate_generated'),('reverse','gm_migrate_reverse_generated')]:
        subprocess.run(['clang-18','-shared','-fPIC',tmp_path/(name+'.bc'),'-o',tmp_path/(name+'.so')],check=True)
        call=getattr(C.CDLL(str(tmp_path/(name+'.so'))),symbol)
        call.argtypes=[C.c_void_p,C.c_ulong,C.c_void_p,C.c_ulong];call.restype=C.c_int;calls.append(call)
    source=C.create_string_buffer(b'\xa5'*80,80);target=C.create_string_buffer(b'\xff'*80,80)
    for offset,value in zip([0,4,40,44,48,52],[7,11,13,17,19,23]):C.c_uint32.from_buffer(source,offset).value=value
    assert calls[0](source,80,target,80)==0
    assert [C.c_uint64.from_buffer(target,o).value for o in [0,72,40,48,56,64]]==[7,11,13,17,19,23]
    assert target.raw[8:40]==bytes(32)
    # Refusal at the final nested element must precede every destination store.
    C.c_uint64.from_buffer(target,64).value=1<<40
    reverse=C.create_string_buffer(b'\xcc'*80,80)
    assert calls[1](target,80,reverse,80)==-22 and reverse.raw==b'\xcc'*80
    C.c_uint64.from_buffer(target,64).value=29
    assert calls[1](target,80,reverse,80)==0
    assert [C.c_uint32.from_buffer(reverse,o).value for o in [0,4,40,44,48,52]]==[7,11,13,17,19,29]
    assert reverse.raw[8:40]==bytes(32) and reverse.raw[56:]==bytes(24)
    for extra in [('--field-widen','data.cells[9].c'),('--field-widen','data.missing[*].c'),
                  ('--field-widen','data.cells[*].c')]:
        refused=generate(extra=extra);assert refused.returncode
    refused=generate(preserve=());assert refused.returncode and 'plain full-width integers'in refused.stderr
    moved=schema('moved','struct cell {unsigned long c,d;};struct payload {struct cell cells[2];};'
        'struct object {struct stable state;unsigned long a;struct payload data;unsigned long b;};')
    refused=generate(target=moved);assert refused.returncode and 'keep its offset'in refused.stderr


def test_nested_preservation_and_wildcard_defaults(tmp_path):
    tool=build('migrate/version_pass.cpp')
    def schema(name,fields):
        source=tmp_path/(name+'.c');out=tmp_path/(name+'.o')
        source.write_text('struct live {void *owner;};struct payload {'+fields+
            '};struct object {struct payload data[2];};struct object instance;\n')
        subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',source,'-o',out],check=True)
        return out
    old=schema('old','struct live live;unsigned a,b;')
    new=schema('new','struct live live;unsigned b,a,added;')
    result=subprocess.run([tool,'--old-btf',old,'--new-btf',new,'--old-type','object','--new-type','object',
        '--elf',old,'--out',tmp_path/'layout.h','--llvm-out',tmp_path/'out.bc','--field-paths',
        '--field-preserve','data[*].live','--field-default','data[*].added=31'],capture_output=True,text=True)
    # A size-changing element stride moves the second live pointer: it cannot
    # be treated as an unchanged preservation just because its name matches.
    assert result.returncode and 'keep its offset'in result.stderr
    new=schema('new-fixed','struct live live;unsigned b,a;')
    result=subprocess.run([tool,'--old-btf',old,'--new-btf',new,'--old-type','object','--new-type','object',
        '--elf',old,'--out',tmp_path/'layout.h','--llvm-out',tmp_path/'out.bc','--field-paths',
        '--field-preserve','data[*].live'],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert [(f['field'],f['offset'])for f in json.loads(result.stdout)['preserved_in_place']]==[
        ('data[0].live',0),('data[1].live',16)]
    old=schema('old-extra','struct live live;unsigned a,b;unsigned long spare;')
    new=schema('new-extra','struct live live;unsigned b,a,added,padding;')
    result=subprocess.run([tool,'--old-btf',old,'--new-btf',new,'--old-type','object','--new-type','object',
        '--elf',old,'--out',tmp_path/'layout.h','--llvm-out',tmp_path/'out.bc','--field-paths',
        '--field-preserve','data[*].live','--field-default','data[*].added=31',
        '--field-remove','data[*].spare'],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout)
    assert [(f['field'],f['value'])for f in report['declared_defaults']]==[
        ('data[0].added','31'),('data[1].added','31')]
    subprocess.run(['clang-18','-shared','-fPIC',tmp_path/'out.bc','-o',tmp_path/'out.so'],check=True)
    call=C.CDLL(str(tmp_path/'out.so')).gm_migrate_generated
    call.argtypes=[C.c_void_p,C.c_ulong,C.c_void_p,C.c_ulong];call.restype=C.c_int
    source=C.create_string_buffer(b'\xa5'*48,48);target=C.create_string_buffer(b'\xff'*48,48)
    for at in [0,24]:
        C.c_uint32.from_buffer(source,at+8).value=7
        C.c_uint32.from_buffer(source,at+12).value=11
    assert call(source,48,target,48)==0
    for at in [0,24]:
        assert target.raw[at:at+8]==bytes(8)
        assert [C.c_uint32.from_buffer(target,at+offset).value for offset in [8,12,16,20]]==[11,7,31,0]

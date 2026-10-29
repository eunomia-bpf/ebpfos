"""BTF unchanged-field policy and inaccessible native snapshot regions."""
import ctypes
import json
from pathlib import Path
import subprocess

from tests.toolchain import build

ROOT=Path(__file__).resolve().parents[2]


def test_snapshot_excludes_unreadable_live_state(tmp_path):
    binary=tmp_path/'snapshot'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',
                    ROOT/'runtime/tests/preserved_snapshot_check.c','-o',binary],check=True)
    subprocess.run([binary],check=True)


def test_preserved_fields_are_not_converted(tmp_path):
    generator=build('migrate/version_pass.cpp')
    def schema(name,body):
        source=tmp_path/(name+'.c');obj=tmp_path/(name+'.o')
        source.write_text('struct link {struct link *next,*prev;};\n'
            'struct stable {struct link node;unsigned lock,refs;void *owner;};\n'
            'struct object {'+body+'};struct object instance;\n')
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',source,'-o',obj],check=True)
        return obj
    old=schema('old','unsigned a,b;struct stable state;unsigned long spare;')
    new=schema('next','unsigned long a;struct stable state;unsigned long b;')
    def generate(*preserve,target=new,extra=()):
        return subprocess.run([generator,'--old-btf',old,'--new-btf',target,'--old-type','object',
            '--new-type','object','--elf',old,'--out',tmp_path/'migration.h',
            '--llvm-out',tmp_path/'forward.bc','--reverse-llvm-out',tmp_path/'reverse.bc',
            '--field-widen','a','--field-widen','b','--field-remove','spare','--reverse-field-default','spare=0',
            *[arg for name in preserve for arg in ('--field-preserve',name)],*extra],capture_output=True,text=True)
    result=generate('state');assert result.returncode==0,result.stderr
    report=json.loads(result.stdout);assert report['copied']==2
    assert [(p['field'],p['offset'],p['bytes'])for p in report['preserved_in_place']]==[('state',8,32)]
    assert '#define GM_PRESERVED_RANGES {{8,32}}'in(tmp_path/'migration.h').read_text()
    for mode,symbol in [('forward','gm_migrate_generated'),('reverse','gm_migrate_reverse_generated')]:
        subprocess.run(['clang-18','-shared','-fPIC',tmp_path/(mode+'.bc'),'-o',tmp_path/(mode+'.so')],check=True)
        call=getattr(ctypes.CDLL(str(tmp_path/(mode+'.so'))),symbol)
        call.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_void_p,ctypes.c_ulong];call.restype=ctypes.c_int
        source=ctypes.create_string_buffer(b'\xa5'*48,48);target=ctypes.create_string_buffer(b'\xff'*48,48)
        if mode=='forward':
            ctypes.c_uint32.from_buffer(source,0).value=7;ctypes.c_uint32.from_buffer(source,4).value=11
        else:
            ctypes.c_uint64.from_buffer(source,0).value=17;ctypes.c_uint64.from_buffer(source,40).value=23
        assert call(source,48,target,48)==0
        assert target.raw[8:40]==b'\0'*32 # Neither pointer nor lock bytes entered conversion.
        if mode=='forward':assert int.from_bytes(target.raw[:8],'little')==7 and int.from_bytes(target.raw[40:48],'little')==11
        else:assert int.from_bytes(target.raw[:4],'little')==17 and int.from_bytes(target.raw[4:8],'little')==23
    for preserved,message in [(('missing',),'unique unchanged'),(('state','state'),'unique unchanged'),(('a',),'without rename')]:
        refused=generate(*preserved);assert refused.returncode and message in refused.stderr
    moved=schema('moved','struct stable state;unsigned long a,b;')
    refused=generate('state',target=moved);assert refused.returncode and 'keep its offset'in refused.stderr
    changed=schema('changed','unsigned long a;unsigned long state[4];unsigned long b;')
    refused=generate('state',target=changed);assert refused.returncode and 'BTF type'in refused.stderr
    # An added structure needs a separate policy rather than an implicit copy.
    unmanaged=schema('unmanaged','unsigned long a;struct stable state,second;unsigned long b;')
    refused=generate('state',target=unmanaged)
    assert refused.returncode and 'added fields beside preserved state'in refused.stderr


def test_snapshot_uses_allocator_capacity_for_layout_growth(tmp_path):
    binary=tmp_path/'resized-snapshot'
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror',
                    ROOT/'runtime/tests/resized_snapshot_check.c','-o',binary],check=True)
    subprocess.run([binary],check=True)

"""Declared enum meanings translate by BTF values, with a current-value inverse."""
import ctypes as C
import json
from pathlib import Path
import subprocess

from tests.toolchain import build


PAIRS='V_OLD_IDLE:V_NEW_IDLE,V_OLD_READY:V_NEW_READY,V_OLD_BUSY:V_NEW_BUSY,V_OLD_BUSY_ALIAS:V_NEW_BUSY_ALIAS'


def prepare(work):
    tool=build('migrate/version_pass.cpp')
    source=work/'types.c'
    source.write_text('#include "'+str(Path(__file__).with_name('enum_epoch_types.h'))+'"\n'
                      'struct v_enum_old old;struct v_enum_new next;\n')
    types=work/'types.o'
    subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',source,'-o',types],check=True)
    command=[tool,'--old-btf',types,'--new-btf',types,'--old-type','v_enum_old','--new-type','v_enum_new',
        '--elf',types,'--out',work/'layout.h','--llvm-out',work/'forward.bc','--reverse-llvm-out',work/'reverse.bc',
        '--field-widen','count','--field-remove','spare','--reverse-field-default','spare=0']
    result=subprocess.run([*command,'--field-enum','status='+PAIRS],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    report=json.loads(result.stdout);(work/'layout.json').write_text(result.stdout)
    return command,report


def test_enum_representation_and_current_inverse(tmp_path):
    command,report=prepare(tmp_path)
    enum,=report['declared_enums'];assert enum['old_width']==32 and enum['new_width']==64
    assert len(enum['values'])==4 and report['old_size']==report['new_size']==16
    calls=[]
    for name,symbol in [('forward','gm_migrate_generated'),('reverse','gm_migrate_reverse_generated')]:
        subprocess.run(['clang-18','-shared','-fPIC',tmp_path/(name+'.bc'),'-o',tmp_path/(name+'.so')],check=True)
        call=getattr(C.CDLL(str(tmp_path/(name+'.so'))),symbol)
        call.argtypes=[C.c_void_p,C.c_ulong,C.c_void_p,C.c_ulong];call.restype=C.c_int;calls.append(call)
    source=C.create_string_buffer(16);target=C.create_string_buffer(16);returned=C.create_string_buffer(16)
    for old,new in [(-1,-9),(7,1<<40),(23,1<<41)]:
        C.c_int32.from_buffer(source).value=old;C.c_uint32.from_buffer(source,4).value=31
        assert calls[0](source,16,target,16)==0
        assert C.c_int64.from_buffer(target,8).value==new and C.c_uint64.from_buffer(target).value==31
        # Return takes current fields, rather than the old snapshot.
        C.c_uint64.from_buffer(target).value=43
        assert calls[1](target,16,returned,16)==0
        assert C.c_int32.from_buffer(returned).value==old and C.c_uint32.from_buffer(returned,4).value==43
        assert returned.raw[8:]==bytes(8)
    for direction,offset in [(0,0),(1,8)]:
        a=C.create_string_buffer(16);b=C.create_string_buffer(b'\xcc'*16,16)
        (C.c_int32 if direction==0 else C.c_int64).from_buffer(a,offset).value=999
        assert calls[direction](a,16,b,16)==-22 and b.raw==b'\xcc'*16
    C.c_int64.from_buffer(target,8).value=-9;C.c_uint64.from_buffer(target).value=1<<40
    returned.raw=b'\xcc'*16
    assert calls[1](target,16,returned,16)==-22 and returned.raw==b'\xcc'*16
    for pairs in [PAIRS.replace('V_NEW_BUSY_ALIAS','V_NEW_READY'),PAIRS.rsplit(',',1)[0],
                  PAIRS+',',PAIRS.replace('V_OLD_READY','V_OLD_UNKNOWN')]:
        failed=subprocess.run([*command,'--field-enum','status='+pairs],capture_output=True,text=True)
        assert failed.returncode


def test_enum_wildcard_and_policy_conflict(tmp_path):
    tool=build('migrate/version_pass.cpp');schema=tmp_path/'types.c'
    schema.write_text('enum a {A=1,B=2};enum z {Z=17,Y=19};\n'
        'struct old {enum a states[2];};struct next {enum z states[2];};struct old a;struct next b;\n')
    types=tmp_path/'types.o';subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',schema,'-o',types],check=True)
    command=[tool,'--old-btf',types,'--new-btf',types,'--old-type','old','--new-type','next',
        '--elf',types,'--out',tmp_path/'layout.h','--llvm-out',tmp_path/'forward.bc',
        '--field-paths','--field-enum','states[*]=A:Z,B:Y']
    result=subprocess.run(command,capture_output=True,text=True);assert result.returncode==0,result.stderr
    assert len(json.loads(result.stdout)['declared_enums'])==2
    result=subprocess.run([*command,'--field-widen','states[*]'],capture_output=True,text=True)
    assert result.returncode and 'policies overlap' in result.stderr

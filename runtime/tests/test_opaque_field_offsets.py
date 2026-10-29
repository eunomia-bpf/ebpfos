"""Opaque owner field offsets preserve original storage without side state."""
import json
import subprocess
import pytest
from tests.toolchain import build
from runtime.tests.test_object_fields import OLD, prepare
from runtime.link.component_version import ComponentVersion

NEXT = OLD.replace('int *guard; unsigned long value; struct cookie untouched;',
                   'struct cookie untouched; unsigned long value; int *guard;')


@pytest.mark.parametrize('kernel', [False, True])
def test_opaque_offsets_keep_allocation_and_aliases(tmp_path, kernel):
    flags = ('-fvisibility=hidden', '-fno-pic', '-mcmodel=kernel') if kernel else ('-fPIC',)
    assert prepare(tmp_path, new=NEXT, defaults=(), flags=flags).returncode == 0
    tools = tmp_path/'tools';tools.mkdir()
    for name, source in [('layout-types','layout_types.cpp'),('object-fields','object_fields.cpp')]:
        (tools/name).symlink_to(build('migrate/'+source))
    result=ComponentVersion.prepare_layout_update([dict(component={'id':'step'},original_ir=tmp_path/'old.bc',
        new_ir=tmp_path/'new.bc',types={'data':'data'},object_fields={'data':dict(owner='owner',
        data_field='private_data',initializer='side_init',defaults={})})],work=tmp_path/'ordered',tools=tools)
    assert result['strategy']=='fields' and [a['stage']for a in result['attempts']]==['object-fields']
    report=result['versions'][0]['object_fields'][0]
    assert report['side_bytes']==0 and report['storage']==[] and report['initializer'] is None
    ir=subprocess.check_output(['llvm-dis-18',report['ir'],'-o','-'],text=True)
    assert '@side_init' not in ir and 'side.original' not in ir and 'llvm.preserve' not in ir
    assert 'atomicrmw add' in ir and 'seq_cst' in ir
    subprocess.run(['clang-18','-O2','-Dstep=oracle','-c',tmp_path/'new.c','-o',tmp_path/'oracle.o'],check=True)
    (tmp_path/'check.c').write_text(r'''
#include <assert.h>
struct cookie {unsigned long first,second;};
struct original {int *guard;unsigned long value;struct cookie untouched;};
struct logical {struct cookie untouched;unsigned long value;int *guard;};
struct owner {unsigned long prefix;void *private_data;unsigned long suffix;};
extern unsigned long step(struct owner *,unsigned long),oracle(struct owner *,unsigned long);
int main(void) {
 int guard=17;struct original a={0,7,{19,23}};struct logical b={{19,23},7,0};
 struct owner x={29,&a,31},y={29,&b,31};
 for(unsigned long i=0;i<4096;++i) {
  a.guard=b.guard=i%3?&guard:0;a.value+=5;b.value+=5;
  assert(step(&x,i%7+1)==oracle(&y,i%7+1));
  assert(a.value==b.value && a.untouched.first==19 && a.untouched.second==23);
  assert(x.private_data==&a && x.prefix==29 && x.suffix==31);
 }
}
''')
    subprocess.run(['clang-18','-O2',*flags,*(['-no-pie']if kernel else[]),tmp_path/'check.c',
        report['ir'],tmp_path/'oracle.o','-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_opaque_offsets_keep_standard_bpf_core(tmp_path):
    result=prepare(tmp_path,new=NEXT,defaults=(),flags=('-target','bpf'))
    assert result.returncode==0,result.stderr
    report=json.loads((tmp_path/'fields.json').read_text())
    assert report['mode']=='bpf-core' and report['side_bytes']==0
    subprocess.run(['clang-18','-target','bpf','-O2','-c',tmp_path/'fields.bc','-o',tmp_path/'fields.o'],check=True)
    sections=subprocess.check_output(['llvm-readelf-18','-S',tmp_path/'fields.o'],text=True)
    assert '.BTF.ext' in sections
    ir=subprocess.check_output(['llvm-dis-18',tmp_path/'fields.bc','-o','-'],text=True)
    assert 'llvm.bpf.passthrough' in ir and 'call ptr @llvm.preserve.struct.access.index' not in ir

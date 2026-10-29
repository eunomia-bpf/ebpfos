"""Offset-only owner fields need no handwritten slot descriptor or side view."""
import json
from pathlib import Path
import subprocess
import pytest
from runtime.link.component_version import ComponentVersion
from tests.toolchain import build

OLD = '''
struct cookie {unsigned long first,second;};
struct data {int *guard;unsigned long value;volatile unsigned long observed;struct cookie stable;};
struct owner {void *left;void *right;};
__attribute__((noinline)) unsigned long step(struct owner *o,unsigned long n) {
 struct data *a=o->left,*b=o->right;
 __atomic_fetch_add(&a->value,n,__ATOMIC_SEQ_CST);a->observed+=n;
 __atomic_fetch_add(&b->value,2*n,__ATOMIC_SEQ_CST);b->observed+=3*n;
 return a->value+b->value+a->observed+b->observed+(a->guard!=0)+(b->guard!=0);
}
'''
NEW=OLD.replace('int *guard;unsigned long value;volatile unsigned long observed;struct cookie stable;',
                'struct cookie stable;volatile unsigned long observed;unsigned long value;int *guard;')


def prepare(tmp, old=OLD, new=NEW, flags=()):
    for name,source in [('old',old),('new',new)]:
        (tmp/(name+'.c')).write_text(source)
        subprocess.run(['clang-18','-O2','-g',*flags,'-emit-llvm','-c',tmp/(name+'.c'),'-o',tmp/(name+'.bc')],check=True)
    tools=tmp/'tools';tools.mkdir()
    for name,source in [('layout-types','layout_types.cpp'),('core-fields','core_fields.cpp'),('side-fields','side_fields.cpp')]:
        (tools/name).symlink_to(build('migrate/'+source))
    return ComponentVersion.prepare_layout_update([dict(component={'id':'step'},original_ir=tmp/'old.bc',
        new_ir=tmp/'new.bc',types={'data':'data'})],work=tmp/'work',tools=tools)


@pytest.mark.parametrize('kernel',[False,True])
def test_discovered_slots_keep_original_aliases(tmp_path,kernel):
    flags=['-fno-pic','-fvisibility=hidden','-mcmodel=kernel']if kernel else['-fPIC']
    result=prepare(tmp_path,flags=flags)
    assert result['strategy']=='fields'and'object_fields'not in result['versions'][0]
    rows=result['attempts'][0]['report']['relocations']
    assert {row['data_field']for row in rows}=={'left','right'}
    assert {row['owner_argument']for row in rows}=={1}
    assert {row['type']for row in rows}=={'data'}
    ir=result['versions'][0]['ir']
    text=subprocess.check_output(['llvm-dis-18',ir,'-o','-'],text=True)
    assert 'atomicrmw add'in text and'load volatile'in text
    assert 'side.original'not in text and'__side_'not in text and'llvm.preserve'not in text
    subprocess.run(['clang-18','-O2','-Dstep=oracle','-c',tmp_path/'new.c','-o',tmp_path/'oracle.o'],check=True)
    (tmp_path/'check.c').write_text(r'''
#include <assert.h>
struct cookie {unsigned long first,second;};
struct physical {int *guard;unsigned long value;volatile unsigned long observed;struct cookie stable;};
struct logical {struct cookie stable;volatile unsigned long observed;unsigned long value;int *guard;};
struct owner {void *left;void *right;};
extern unsigned long step(struct owner *,unsigned long),oracle(struct owner *,unsigned long);
int main(void) {
 int guard=17;struct physical a={0,7,11,{19,23}},b={&guard,29,31,{37,41}};
 struct logical x={{19,23},11,7,0},y={{37,41},31,29,&guard};
 for(unsigned long i=0;i<4096;++i) {
  struct owner p={&a,i%2?&b:&a},q={&x,i%2?&y:&x};
  a.value+=5;x.value+=5;
  assert(step(&p,i%7+1)==oracle(&q,i%7+1));
  assert(a.value==x.value&&b.value==y.value&&a.observed==x.observed&&b.observed==y.observed);
  assert(p.left==&a&&p.right==(i%2?(void *)&b:&a));
  assert(a.stable.first==19&&a.stable.second==23&&b.stable.first==37&&b.stable.second==41&&b.guard==&guard);
 }
}
''')
    subprocess.run(['clang-18','-O2',*flags,*(['-no-pie']if kernel else[]),tmp_path/'check.c',ir,
        tmp_path/'oracle.o','-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_discovered_bpf_slots_emit_core(tmp_path):
    result=prepare(tmp_path,flags=['-target','bpf'])
    assert result['strategy']=='fields'
    ir=result['versions'][0]['ir']
    subprocess.run(['clang-18','-target','bpf','-O2','-c',ir,'-o',tmp_path/'fields.o'],check=True)
    assert '.BTF.ext'in subprocess.check_output(['llvm-readelf-18','-S',tmp_path/'fields.o'],text=True)


def test_opaque_escape_still_needs_a_real_layout_policy(tmp_path):
    new=NEW.replace('__atomic_fetch_add(&a->value,n', 'extern void escape(void *);escape(a);__atomic_fetch_add(&a->value,n')
    with pytest.raises(ValueError,match='owned migration epoch'):prepare(tmp_path,new=new)
    receipt=json.loads((tmp_path/'work/layout-update.json').read_text())
    assert receipt['attempts'][0]['report']['status']=='unsupported'


def test_unnamed_owner_access_does_not_publish_mixed_offsets(tmp_path):
    suffix='unsigned long outside(struct owner *o){return ((struct data *)o->left)->value;}\n'
    with pytest.raises(ValueError,match='owned migration epoch'):
        prepare(tmp_path,old=OLD+suffix,new=NEW+suffix)


def test_opaque_result_without_a_local_type_needs_layout_preparation(tmp_path):
    suffix='struct data *outside(struct owner *o){return o->left;}\n'
    with pytest.raises(ValueError,match='owned migration epoch'):
        prepare(tmp_path,old=OLD+suffix,new=NEW+suffix)


def test_owner_slots_compose_with_relocated_arguments_and_globals(tmp_path):
    suffix='''
struct data state;
unsigned long typed(struct data *p){p->value+=1;return p->value;}
unsigned long shared(void){state.value+=1;return state.value;}
'''
    result=prepare(tmp_path,old=OLD+suffix,new=NEW+suffix)
    assert result['strategy']=='fields'
    rows=result['attempts'][0]['report']['relocations']
    assert any('owner' in row for row in rows)
    assert any('argument' in row for row in rows)
    assert any('object' in row for row in rows)


@pytest.mark.parametrize('anchor',['argument','global'])
def test_other_relocated_root_does_not_authorize_an_unnamed_owner_view(tmp_path,anchor):
    suffix='unsigned long outside(struct owner *o){return ((struct data *)o->left)->value;}\n'
    body=('unsigned long typed(struct data *p){p->value+=1;return p->value;}\n' if anchor=='argument' else
          'struct data state;unsigned long shared(void){state.value+=1;return state.value;}\n')
    old=OLD.split('__attribute__')[0]+body+suffix
    new=NEW.split('__attribute__')[0]+body+suffix
    with pytest.raises(ValueError,match='owned migration epoch'):
        prepare(tmp_path,old=old,new=new)

"""Native layout rebuilding preserves original global and argument aliases."""
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import build
from runtime.link.component_version import ComponentVersion

OLD = '''
struct word {unsigned long value;};
struct cookie {unsigned long first,second;};
struct data {struct word *target;unsigned long a;volatile unsigned long b;struct cookie stable;};
extern struct word token;
struct data state={&token,19,23,{37,41}};
__attribute__((noinline)) unsigned long update(struct data *p,unsigned long n) {
 __atomic_fetch_add(&p->a,n,__ATOMIC_SEQ_CST);p->b+=2*n;state.a+=3*n;
 return p->a+p->b+p->target->value+state.a;
}
'''
NEW = OLD.replace('struct word *target;unsigned long a;volatile unsigned long b;struct cookie stable;',
                  'struct cookie stable;volatile unsigned long b;struct word *target;unsigned long a;')
NEW = NEW.replace('state={&token,19,23,{37,41}}', 'state={{999,999},999,&token,999}')


@pytest.mark.parametrize('kernel', [False, True])
@pytest.mark.parametrize('forward', [False, True])
def test_native_global_and_argument_offsets_keep_aliases(tmp_path, kernel, forward):
    flags = ['-fvisibility=hidden', '-fno-pic', '-mcmodel=kernel'] if kernel else ['-fPIC']
    old, new = OLD, NEW
    if forward:
        def calls(body):
            prototype='__attribute__((noinline)) void writer(struct data *p,unsigned long n) {__atomic_fetch_add(&p->a,n,__ATOMIC_SEQ_CST);p->b+=2*n;}\n'
            return body.replace('__attribute__((noinline)) unsigned long update', prototype+'__attribute__((noinline)) unsigned long update').replace('__atomic_fetch_add(&p->a,n,__ATOMIC_SEQ_CST);p->b+=2*n;state.a+=3*n;', 'writer(p,n);writer(&state,n);state.a+=3*n;')
        old,new=calls(old),calls(new)
    for label, body in [('old', old), ('new', new)]:
        (tmp_path/(label+'.c')).write_text(body)
        subprocess.run(['clang-18', '-O2', '-g', *flags, '-emit-llvm', '-c',
            tmp_path/(label+'.c'), '-o', tmp_path/(label+'.bc')], check=True)
    tools=tmp_path/'tools';tools.mkdir()
    for name, source in [('layout-types','layout_types.cpp'),('core-fields','core_fields.cpp'),('side-fields','side_fields.cpp')]:
        (tools/name).symlink_to(build('migrate/'+source))
    result = ComponentVersion.prepare_layout_update([dict(component={'id':'update'},
        original_ir=tmp_path/'old.bc',new_ir=tmp_path/'new.bc',types={'data':'data'})],
        work=tmp_path/'work',tools=tools)
    assert result['strategy']=='fields' and 'callbacks' not in result
    core=result['attempts'][0]['report']
    assert core['mode']=='native-layout'
    assert any('object' in row for row in core['relocations'])
    assert any('argument' in row for row in core['relocations'])
    ir=Path(result['versions'][0]['ir'])
    text=subprocess.check_output(['llvm-dis-18',ir,'-o','-'],text=True)
    assert 'llvm.preserve.struct.access.index' not in text
    assert 'atomicrmw add' in text and 'seq_cst' in text and 'load volatile i64' in text
    subprocess.run(['clang-18','-O2','-Dupdate=old_update','-Dwriter=old_writer','-c',tmp_path/'old.c','-o',tmp_path/'old.o'],check=True)
    subprocess.run(['clang-18','-O2','-Dupdate=oracle','-Dstate=oracle_state','-Dtoken=oracle_token','-Dwriter=oracle_writer',
        '-c',tmp_path/'new.c','-o',tmp_path/'oracle.o'],check=True)
    (tmp_path/'check.c').write_text(r'''
#include <assert.h>
struct word {unsigned long value;};struct cookie {unsigned long first,second;};
struct data {struct word *target;unsigned long a;volatile unsigned long b;struct cookie stable;};
struct logical {struct cookie stable;volatile unsigned long b;struct word *target;unsigned long a;};
struct word token={29},oracle_token={29};
extern struct data state;extern struct logical oracle_state;
extern unsigned long update(struct data *,unsigned long),oracle(struct logical *,unsigned long);
int main(void) {
 struct data a={&token,7,11,{37,41}};struct logical b={{37,41},11,&oracle_token,7};
 oracle_state.a=state.a;oracle_state.b=state.b;oracle_state.stable=(struct cookie){37,41};
 for(unsigned long i=0;i<4096;++i) {
  state.a+=5;oracle_state.a+=5;token.value=oracle_token.value=i+29;
  unsigned long n=i%7+1;
  assert(update(i%2?&a:&state,n)==oracle(i%2?&b:&oracle_state,n));
  assert(a.a==b.a && a.b==b.b && state.a==oracle_state.a && state.b==oracle_state.b);
  assert(a.stable.first==37 && a.stable.second==41 && state.stable.first==37 && state.stable.second==41);
  assert(a.target==&token && state.target==&token);
 }
}
''')
    subprocess.run(['clang-18','-O2',*flags,*(['-no-pie']if kernel else[]),tmp_path/'check.c',ir,
        tmp_path/'old.o',tmp_path/'oracle.o','-o',tmp_path/'check'],check=True)
    subprocess.run([tmp_path/'check'],check=True)


def test_whole_record_call_does_not_authorize_an_interior_pointer(tmp_path):
    from runtime.tests.test_layout_update import source, tools
    suffix = '''
__attribute__((noinline)) void both(struct data *p,unsigned long *field){p->a+=1;*field+=2;}
void invoke(void){both(&state,&state.a);}
'''
    old=source(tmp_path,'old',OLD+suffix,'x86_64-pc-linux-gnu')
    new=source(tmp_path,'new',NEW+suffix,'x86_64-pc-linux-gnu')
    with pytest.raises(ValueError,match='owned migration epoch'):
        ComponentVersion.prepare_layout_update([dict(component={'id':'update'},original_ir=old,
            new_ir=new,types={'data':'data'})],work=tmp_path/'work',tools=tools(tmp_path))
    receipt=json.loads((tmp_path/'work/layout-update.json').read_text())
    assert any(a.get('report',{}).get('status')=='unsupported'for a in receipt['attempts'])

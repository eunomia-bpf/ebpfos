"""Cached side fields retain original aliases; host checks are diagnostics."""
import json
from pathlib import Path
import subprocess

from tests.toolchain import build

OLD = '''
struct cookie {unsigned long first,second;};
struct data {int *guard; unsigned long value; struct cookie untouched;};
struct owner {unsigned long prefix; void *private_data; unsigned long suffix;};
__attribute__((noinline)) unsigned long step(struct owner *o,unsigned long n) {
 struct data *p=o->private_data;
 __atomic_fetch_add(&p->value,n,__ATOMIC_SEQ_CST);
 return p->value+(p->guard!=0);
}
'''
NEW = '''
struct cookie {unsigned long first,second;};
struct data {volatile unsigned long extra; struct cookie untouched; unsigned long value; int *guard;};
struct owner {unsigned long prefix; void *private_data; unsigned long suffix;};
__attribute__((noinline)) unsigned long step(struct owner *o,unsigned long n) {
 struct data *p=o->private_data;
 __atomic_fetch_add(&p->value,n,__ATOMIC_SEQ_CST);
 p->extra+=2*n;
 return p->value+p->extra+(p->guard!=0);
}
'''


def prepare(tmp, new=NEW, defaults=('extra=11',), old=OLD):
    for label, source in [('old', old), ('new', new)]:
        path = tmp / (label + '.c')
        path.write_text(source)
        subprocess.run(['clang-18', '-O2', '-g', '-fno-discard-value-names',
                        '-ftrivial-auto-var-init=zero',
                        '-emit-llvm', '-c', path, '-o', tmp / (label + '.bc')], check=True)
    command = [build('migrate/object_fields.cpp'), tmp / 'old.bc', tmp / 'new.bc',
               tmp / 'fields.bc', tmp / 'fields.json', 'owner', 'private_data',
               'data', 'side_init', *defaults]
    return subprocess.run(command, capture_output=True, text=True)


def test_cached_fields_match_native_source_and_keep_atomicity(tmp_path):
    result = prepare(tmp_path)
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / 'fields.json').read_text())
    assert report['side_bytes'] == 16 and report['side_alignment'] == 8
    assert report['storage'] == [dict(field='extra', offset=8, bytes=8)]
    ir = subprocess.check_output(['llvm-dis-18', tmp_path / 'fields.bc', '-o', '-'], text=True)
    assert 'atomicrmw add' in ir and 'seq_cst' in ir
    assert 'load volatile i64' in ir and 'store volatile i64' in ir
    assert 'call ptr @klp_' not in ir and '@rt_side_first' not in ir
    subprocess.run(['clang-18', '-O2', '-c', tmp_path / 'fields.bc', '-o', tmp_path / 'fields.o'], check=True)
    subprocess.run(['clang-18', '-O2', '-Dstep=oracle', '-c', tmp_path / 'new.c',
                    '-o', tmp_path / 'oracle.o'], check=True)
    runner = tmp_path / 'runner.c'
    runner.write_text(r'''
#include <assert.h>
struct cookie {unsigned long first,second;};
struct original {int *guard; unsigned long value; struct cookie untouched;};
struct logical {volatile unsigned long extra; struct cookie untouched; unsigned long value; int *guard;};
struct view {struct original *original; unsigned long extra;};
struct owner {unsigned long prefix; void *private_data; unsigned long suffix;};
extern unsigned long step(struct owner *,unsigned long),oracle(struct owner *,unsigned long);
extern int side_init(void *,void *,void *);
int main(void) {
 int guard=17;
 struct original original={.value=7,.untouched={19,23}};
 struct logical logical={.extra=11,.value=7,.untouched={19,23}};
 struct view view={0};assert(!side_init(&original,&view,0));
 struct owner owner={29,&view,31},reference={29,&logical,31};
 for(unsigned long i=0;i<4096;++i) {
  original.guard=logical.guard=i%3?&guard:0;
  unsigned long n=i%7+1;
  assert(step(&owner,n)==oracle(&reference,n));
  assert(original.value==logical.value && view.extra==logical.extra);
  assert(view.original==&original && owner.private_data==&view);
  assert(original.untouched.first==19 && original.untouched.second==23);
  assert(owner.prefix==29 && owner.suffix==31);
 }
}
''')
    subprocess.run(['clang-18', '-O2', runner, tmp_path / 'fields.o', tmp_path / 'oracle.o',
                    '-o', tmp_path / 'check'], check=True)
    subprocess.run([tmp_path / 'check'], check=True)


def test_other_state_views_and_escapes_refuse_before_output(tmp_path):
    cases = [
        (NEW + 'unsigned long direct(struct data *p) {return p->value;}\n', 'direct state interface'),
        (NEW + 'struct data global;\n', 'state global'),
        (NEW.replace('p->extra+=2*n;', 'extern void escape(void *); escape(p); p->extra+=2*n;'), 'escaping'),
        (NEW.replace('unsigned long value;', 'unsigned value;'), 'representation'),
    ]
    for i, (source, diagnostic) in enumerate(cases):
        directory = tmp_path / str(i)
        directory.mkdir()
        result = prepare(directory, source)
        assert result.returncode == 1 and diagnostic in result.stderr, result.stderr
        assert not (directory / 'fields.bc').exists()
    for defaults in [(), ('extra=18446744073709551616',)]:
        directory = tmp_path / ('missing' if not defaults else 'wide')
        directory.mkdir()
        result = prepare(directory, defaults=defaults)
        assert result.returncode == 1 and 'default' in result.stderr


def test_equal_ir_shapes_do_not_select_another_source_type(tmp_path):
    old_foreign = '''
struct foreign {int *guard; unsigned long value; struct cookie untouched;};
unsigned long foreign_step(struct owner *o,unsigned long n) {
 struct foreign *p=o->private_data;p->value+=n;return p->value;
}
'''
    new_foreign = '''
struct foreign {volatile unsigned long extra; struct cookie untouched; unsigned long value; int *guard;};
unsigned long foreign_step(struct owner *o,unsigned long n) {
 struct foreign *p=o->private_data;p->value+=n;p->extra+=n;return p->value+p->extra;
}
'''
    result = prepare(tmp_path, NEW + new_foreign, old=OLD + old_foreign)
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / 'fields.json').read_text())
    assert {row['function'] for row in report['accesses']} == {'step'}

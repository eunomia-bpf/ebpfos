"""The compiler binds all static record spans without a type or object list."""
import json
from pathlib import Path
import subprocess

from runtime.link.layout_users import discover
from tests.toolchain import build

ROOT = Path(__file__).resolve().parents[2]


def prepare(tmp_path, body):
    source = tmp_path/'storage.c'
    source.write_text(body)
    facts = discover(source, [], plugin=build('migrate/layout_users.cpp', plugin=True),
                     out=tmp_path/'source.json')
    subprocess.run(['clang-18', '-g', '-O0', '-emit-llvm', '-c', source,
                    '-o', tmp_path/'source.bc'], check=True)
    return facts


def compile_roots(tmp_path, facts):
    (tmp_path/'source.json').write_text(json.dumps(facts))
    return subprocess.run([build('migrate/static_roots.cpp'), tmp_path/'source.bc',
        tmp_path/'source.json', tmp_path/'roots.bc', tmp_path/'roots.json'],
        capture_output=True, text=True)


def test_native_spans_use_every_original_embedded_array(tmp_path):
    facts = prepare(tmp_path, '''struct leaf {unsigned long a,b;};
struct owner {char lead;struct leaf cells[2][3];void *pointer;};
static struct owner objects[2];
unsigned long read_value(void){return objects[1].cells[1][2].a;}
void store(unsigned long v){objects[0].cells[0][0].a=v;}
''')
    result = compile_roots(tmp_path, facts)
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path/'roots.json').read_text())
    assert not report['obligations']
    leaf = next(r for r in facts['records'] if r['name']=='leaf')
    population, = [p for p in report['populations'] if p['type']==leaf['id']]
    assert population['symbol']=='objects' and population['objects']==12
    assert population['bytes']==16 and population['offset']==8
    runner = tmp_path/'runner.c'
    runner.write_text('''#include <assert.h>
#include "static_population.h"
extern const struct rt_static_span ebpfos_static_spans[];
extern const unsigned ebpfos_static_span_count;
int main(void){
 void *targets[12];unsigned char backup[192],frame[200];
 struct rt_epoch_snapshot s={.targets=targets,.backup=backup,.capacity=12,.record_bytes=16};
 assert(!rt_static_population_enumerate(&s,frame,sizeof(frame),ebpfos_static_spans,ebpfos_static_span_count,TYPE));
 assert(s.count==12 && s.enumerated && !s.ready);
 for(unsigned i=0;i<12;++i){
  const struct rt_static_span *p=&ebpfos_static_spans[0];
  assert((char *)targets[i]-(char *)p->base==8+(i/6)*112+(i%6)*16);
 }
 struct rt_epoch_snapshot *all[]={&s};assert(!rt_epoch_snapshot_capture_all(all,1));
 assert(!rt_epoch_snapshot_prepare_captured(&s,frame,sizeof(frame)));
 for(unsigned i=0;i<12;++i)*(unsigned long *)targets[i]=31+i;
 rt_epoch_snapshot_restore(&s);
 for(unsigned i=0;i<12;++i)assert(!*(unsigned long *)targets[i]);
 // A smaller workspace refuses before capture, leaving live values untouched.
 s.capacity=11;assert(rt_static_population_enumerate(&s,frame,184,ebpfos_static_spans,ebpfos_static_span_count,TYPE)==-7);
 return 0;
}
''')
    subprocess.run(['clang-18', '-O2', '-I'+str(ROOT/'runtime/link'),
                    '-DTYPE='+str(population['index']), runner, tmp_path/'roots.bc',
                    '-o', tmp_path/'runner'], check=True)
    subprocess.run([tmp_path/'runner'], check=True)


def test_stale_in_bounds_geometry_cannot_name_another_record(tmp_path):
    facts = prepare(tmp_path, '''struct a {long x;};struct b {long y;};
struct owner {struct a first;struct b second;};static struct owner root;
long read_value(void){return root.first.x+root.second.y;}
''')
    root, = facts['source_flow']['storage']
    first = next(v for v in root['record_views'] if v['path']==['first'])
    first['offset_bits']=64
    result = compile_roots(tmp_path, facts)
    assert result.returncode and 'geometry differs' in result.stderr


def test_unknown_and_conditional_storage_remain_explicit(tmp_path):
    facts = prepare(tmp_path, '''struct item {long x;};
union choice {struct item left,right;};static union choice root;
static const struct item constant={1};static _Thread_local struct item local;
long read_value(void){return root.left.x+constant.x+local.x;}
void temporary(void){struct item stack[3];}
''')
    result = compile_roots(tmp_path, facts)
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path/'roots.json').read_text())
    assert {r['reason'] for r in report['obligations']} >= {
        'conditional_union_population', 'non_mutable_static_allocation'}
    assert not any('stack' in p['storage'] for p in report['populations'])


def test_function_statics_on_one_line_keep_separate_allocations(tmp_path):
    facts = prepare(tmp_path, '''struct item {long x;};
long left(void){static struct item state;return ++state.x;} long right(void){static struct item state;return ++state.x;}
''')
    result = compile_roots(tmp_path, facts)
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path/'roots.json').read_text())
    assert not report['obligations']
    assert {p['symbol'] for p in report['populations']}=={'left.state', 'right.state'}


def test_shared_preparation_retains_dynamic_lifetime_obligations(tmp_path):
    from runtime.link.static_populations import prepare as prepare_populations
    facts = prepare(tmp_path, '''struct item {long x;};struct item permanent;
extern void *reserve(unsigned long) __attribute__((malloc,alloc_size(1)));
extern void release(void *);
struct item *create(void){return reserve(sizeof(struct item));}
void remove_item(struct item *p){release(p);}
''')
    receipt=prepare_populations(tmp_path/'source.bc', [facts], work=tmp_path/'prepared',
                                tool=build('migrate/static_roots.cpp'))
    item, = receipt['records']
    assert item['static_spans'][0]['symbol']=='permanent'
    assert item['allocation_sites'][0]['call']['symbol']=='reserve'
    assert {o['call']['symbol'] for o in item['obligations']}=={'reserve', 'release'}
    assert Path(receipt['ir']).is_file()


def test_header_statics_cover_every_configured_source_unit(tmp_path):
    from runtime.link.static_populations import prepare as prepare_populations
    (tmp_path/'shared.h').write_text('struct item {long x;};static struct item state;\n')
    documents=[];modules=[]
    for name in ['left', 'right']:
        source=tmp_path/(name+'.c')
        source.write_text('#include "shared.h"\nlong '+name+'(void){return ++state.x;}\n')
        documents.append(discover(source, [], plugin=build('migrate/layout_users.cpp', plugin=True),
                                  out=tmp_path/(name+'.json')))
        bitcode=tmp_path/(name+'.bc');modules.append(bitcode)
        subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', bitcode], check=True)
    subprocess.run(['llvm-link-18', *modules, '-o', tmp_path/'original.bc'], check=True)
    receipt=prepare_populations(tmp_path/'original.bc', documents, work=tmp_path/'prepared',
                                tool=build('migrate/static_roots.cpp'))
    item, = receipt['records']
    assert len(item['static_spans'])==2 and not item['storage_obligations']
    assert len({p['symbol'] for p in item['static_spans']})==2
    assert {p['objects'] for p in item['static_spans']}=={1}


def test_relative_configured_sources_keep_native_debug_identity(tmp_path):
    source=tmp_path/'storage.c'
    source.write_text('struct item {long x;};struct item value;long read_value(void){return value.x;}\n')
    flags=['-fdebug-prefix-map='+str(tmp_path)+'=/frozen']
    facts=discover('storage.c', flags, compiler='clang-18', cwd=tmp_path,
        plugin=build('migrate/layout_users.cpp', plugin=True), out=tmp_path/'source.json')
    assert facts['records'][0]['file']==str(source)
    assert facts['records'][0]['debug_file']=='/frozen/storage.c'
    subprocess.run(['clang-18', '-O1', '-g', *flags, '-emit-llvm', '-c', 'storage.c',
                    '-o', tmp_path/'source.bc'], cwd=tmp_path, check=True)
    result=compile_roots(tmp_path, facts)
    assert result.returncode==0, result.stderr
    report=json.loads((tmp_path/'roots.json').read_text())
    assert report['populations'] and not report['obligations']

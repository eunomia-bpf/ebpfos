"""All nominal records and call-local opaque lifetime flow, without type lists."""
from pathlib import Path
import json
import subprocess

from tests.toolchain import build
from runtime.link.layout_users import discover
from runtime.link.layout_users import publication
from runtime.link.layout_users import epoch_publication
from runtime.link.layout_flow import derive


def test_opaque_lifetimes_compose_without_merging_callers(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    header = tmp_path/'types.h'
    header.write_text('struct left {int a;};struct right {long b;};\n'
        'void release(void *);void *allocate(unsigned long);void *identity(void *);\n')
    source = tmp_path/'users.c'
    source.write_text('#include "types.h"\n'
        'struct left globals[3];struct {int hidden;} anonymous;\n'
        'void left_user(struct left *p){void *q=p;release(identity(q));}\n'
        'void right_user(struct right *p){release(p);}\n'
        'struct left *make_left(void){return allocate(sizeof(struct left));}\n'
        'void indirect(struct right *p,void (*f)(void *)){f(p);}\n')
    helpers = tmp_path/'helpers.c'
    helpers.write_text('#include "types.h"\n'
        'extern void primitive_free(void *);extern void *primitive_alloc(unsigned long);\n'
        'void *identity(void *p){return p;}\n'
        'void release(void *p){void *q=p;primitive_free(q);}\n'
        'void *allocate(unsigned long n){void *p=primitive_alloc(n);return p;}\n')
    documents = [discover(path, [], plugin=plugin, out=tmp_path/(path.stem+'.json'))
                 for path in [source, helpers]]
    result = derive(documents)
    left = next(r for r in result['records'] if r['name']=='left')
    right = next(r for r in result['records'] if r['name']=='right')
    names = lambda record: {u['name'] for u in record['users']}
    assert {'left_user', 'make_left', 'release', 'identity', 'allocate'} <= names(left)
    assert 'right_user' not in names(left) and 'indirect' not in names(left)
    assert {'right_user', 'release', 'indirect'} <= names(right)
    assert not {'left_user', 'make_left', 'allocate', 'identity'} & names(right)
    sites = left['population_sites']
    assert any(s['name']=='globals' and s['bytes']==12 and s['duration']=='static' for s in sites)
    assert not any(s['name'] in ['p', 'q'] for s in sites)  # pointers are not objects
    assert any(not row['name'] and row['population_sites'] for row in result['records'])
    assert any(o['call'].get('symbol')=='primitive_alloc' for o in left['obligations'])
    assert any(o['call'].get('symbol')=='primitive_free' for o in left['obligations'])
    assert any(o['reason']=='indirect_target' for o in right['obligations'])
    assert len({r['id'] for r in result['records']}) == len(result['records'])


def test_recursive_alias_summaries_and_same_named_records(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    source = tmp_path/'recursive.c'
    source.write_text('struct same {int x;};extern void consume(void *);\n'
        'void *second(void *);void *first(void *p){return second(p);}\n'
        'void *second(void *p){if(p)return p;return first(p);}\n'
        'void caller(struct same *p){void *q;q=first(p);consume(q);}\n'
        'void other(void){struct same {long y;};struct same local;consume(&local);}\n')
    facts = discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    result = derive([facts])
    same = [r for r in result['records'] if r['name']=='same']
    assert len(same)==2 and same[0]['id']!=same[1]['id']
    outer = next(r for r in same if not r['population_sites'])
    assert {r['name'] for r in outer['users']} >= {'caller', 'first', 'second'}
    assert any(o['call'].get('symbol')=='consume' for o in outer['obligations'])


def test_macro_call_sites_keep_distinct_arguments(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    source = tmp_path/'macro.c'
    source.write_text('struct a {int x;};struct b {long y;};\n'
        'extern void left(void *);extern void right(void *);\n'
        '#define BOTH(p,q) (left(p),right(q))\n'
        'void caller(struct a *p,struct b *q){BOTH(p,q); }\n')
    facts = discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    calls = facts['source_flow']['functions'][0]['calls']
    assert len(calls)==2 and calls[0]['id']!=calls[1]['id']
    rows = derive([facts])['records']
    a = next(r for r in rows if r['name']=='a')
    b = next(r for r in rows if r['name']=='b')
    assert {o['call']['symbol'] for o in a['obligations']} == {'left'}
    assert {o['call']['symbol'] for o in b['obligations']} == {'right'}


def test_private_pointer_slots_connect_allocators_and_release_users(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    header = tmp_path/'slots.h'
    header.write_text('struct a {int x;};struct b {long y;};\n'
        'struct owner_a {void *data;};struct owner_b {void *data;};\n'
        'extern void *saved;void *allocate(unsigned long);void release(void *);\n')
    create = tmp_path/'create.c'
    create.write_text('#include "slots.h"\n'
        'extern void *primitive_alloc(unsigned long);extern void primitive_free(void *);\n'
        'void *saved;void *allocate(unsigned long n){return primitive_alloc(n);}\n'
        'void release(void *p){primitive_free(p);}\n'
        'void make_a(struct owner_a *o){o->data=allocate(sizeof(struct a));}\n'
        'void make_b(struct owner_b *o){o->data=allocate(sizeof(struct b));}\n')
    users = tmp_path/'users.c'
    users.write_text('#include "slots.h"\n'
        'int read_a(struct owner_a *o){struct a *p=o->data;return p->x;}\n'
        'long read_b(struct owner_b *o){return ((struct b *)o->data)->y;}\n'
        'void free_a(struct owner_a *o){void *p=o->data;release(p);}\n'
        'void free_b(struct owner_b *o){release(o->data);}\n'
        'void save(struct owner_a *o){saved=o->data;}\n'
        'void free_saved(void){release(saved);}\n')
    documents = [discover(path, [], plugin=plugin, out=tmp_path/(path.stem+'.json'))
                 for path in [create, users]]
    result = derive(documents)
    a = next(row for row in result['records'] if row['name']=='a')
    b = next(row for row in result['records'] if row['name']=='b')
    names = lambda row: {u['name'] for u in row['users']}
    assert {'make_a', 'read_a', 'free_a', 'save', 'free_saved', 'release', 'allocate'} <= names(a)
    assert {'make_b', 'read_b', 'free_b', 'release', 'allocate'} <= names(b)
    assert not {'make_b', 'read_b', 'free_b'} & names(a)
    assert not {'make_a', 'read_a', 'free_a', 'save', 'free_saved'} & names(b)
    assert 'g:saved' in a['pointer_slots'] and 'g:saved' not in b['pointer_slots']
    for record in [a, b]:
        assert any(o['call'].get('symbol')=='primitive_alloc' for o in record['obligations'])
        assert any(o['call'].get('symbol')=='primitive_free' for o in record['obligations'])


def test_pointer_arrays_and_aggregate_initializers_are_slots(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    source = tmp_path/'arrays.c'
    source.write_text('struct item {int value;};struct owner {void *data[2];};\n'
        'static struct item existing;struct owner global={.data={&existing,0}};\n'
        'extern void *primitive_alloc(unsigned long);extern void primitive_free(void *);\n'
        'void initialize(struct owner *o){o->data[1]=primitive_alloc(sizeof(struct item));}\n'
        'int read(struct owner *o){return ((struct item *)o->data[0])->value;}\n'
        'void release(struct owner *o){primitive_free(o->data[1]);}\n')
    facts = discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    row = next(r for r in derive([facts])['records'] if r['name']=='item')
    assert {'initialize', 'read', 'release'} <= {u['name'] for u in row['users']}
    assert any(slot.startswith('s:') for slot in row['pointer_slots'])
    assert {o['call'].get('symbol') for o in row['obligations']} >= {'primitive_alloc', 'primitive_free'}


def test_population_effects_come_from_compiler_attributes(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    source = tmp_path/'effects.c'
    source.write_text('struct item {long value;};struct owner {void *data;};\n'
        'extern void *reserve(unsigned long,unsigned long) __attribute__((malloc,alloc_size(1,2)));\n'
        'extern void consume(void *) __attribute__((ownership_takes(pool,1)));\n'
        'void initialize(struct owner *o){o->data=reserve(2,sizeof(struct item));}\n'
        'long read(struct owner *o){return ((struct item *)o->data)->value;}\n'
        'void destroy(struct owner *o){consume(o->data);}\n')
    facts = discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    row = next(r for r in derive([facts])['records'] if r['name']=='item')
    assert [s['call']['symbol'] for s in row['allocation_sites']] == ['reserve']
    assert row['allocation_sites'][0]['call']['effects']['size_parameters']==[0,1]
    assert [s['call']['symbol'] for s in row['lifetime_sites']] == ['consume']
    assert row['lifetime_sites'][0]['effect']==dict(domain='pool',kind='takes',parameters=[0])
    # An effect contract alone does not prove complete layout users in a body.
    assert {o['call'].get('symbol') for o in row['obligations']} >= {'reserve', 'consume'}


def test_opaque_source_user_joins_the_real_component_publication(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    reader = build('component_link/link_units.cpp')
    source = tmp_path/'functions.c'
    source.write_text('struct item {unsigned long value;};volatile unsigned long counter;\n'
        '#define ENTRY __attribute__((noinline,no_instrument_function,patchable_function_entry(5,0)))\n'
        'ENTRY unsigned long erase(void *p){counter += p!=0;return counter;}\n'
        'ENTRY unsigned long use(unsigned long raw){struct item *p=(void *)raw;return erase(p)+p->value;}\n')
    host = tmp_path/'host.c'
    host.write_text('extern unsigned long use(unsigned long),erase(void *);\n'
        'static const void *const entries[]={use,erase};\n'
        'const void *const *const ebpfos_native_entry_functions=entries;\n'
        'const unsigned ebpfos_native_entry_function_count=2;\n'
        'static const unsigned char offsets[]={0,0};\n'
        'const unsigned char *const ebpfos_native_entry_offsets=offsets;int main(void){return 0;}\n')
    subprocess.run(['clang-18', '-g', '-O2', '-fno-pie', '-no-pie', source, host,
                    '-o', tmp_path/'native'], check=True)
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source,
                    '-o', tmp_path/'source.bc'], check=True)
    facts = discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    record = facts['records'][0]
    assert {u['name'] for u in record['users']}=={'use'}
    inventory = json.loads(subprocess.check_output([reader, tmp_path/'source.bc', tmp_path/'native']))
    catalog = json.loads(subprocess.check_output([reader, tmp_path/'source.bc', tmp_path/'native', '--components']))
    plan = publication(catalog, [facts], inventory, [record['name']])
    assert plan['targets']==['erase', 'use']
    assert {u['name'] for u in plan['source_users']}=={'erase', 'use'}
    # Isolate admission's source join from the ownership collector, as in the
    # owned-epoch tests. This injected fact is not an ownership proof.
    owner = next(c for c in catalog['components'] if 'use' in c['members'])
    owner['owned_types']=[dict(name='item',version='old',bytes=8,owner='use',owners=['use'])]
    inputs=dict(catalog=catalog,users=[facts],inventory=inventory)
    derived=epoch_publication(inputs,[record['name']])
    assert derived['targets']==['erase', 'use'] and derived['owned_types']
    # Production readers also accept retained compressed source documents.
    import gzip
    for key, value in [('catalog',catalog),('inventory',inventory),('users',facts)]:
        path=tmp_path/(key+'.json.gz');path.write_bytes(gzip.compress(json.dumps(value).encode()))
        inputs[key]=[path] if key=='users' else path
    assert epoch_publication(inputs,[record['name']])==derived


def test_callback_parameters_keep_payloads_paired_across_shared_helpers(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    header = tmp_path/'callback.h'
    header.write_text('struct a {int value;};struct b {long value;};\n'
        'void dispose_a(void *);void dispose_b(void *);void invoke(void (*)(void *),void *);\n')
    users = tmp_path/'users.c'
    users.write_text('#include "callback.h"\n'
        'void release_a(struct a *p){invoke(dispose_a,p);}\n'
        'void release_b(struct b *p){invoke(dispose_b,p);}\n')
    helpers = tmp_path/'helpers.c'
    helpers.write_text('#include "callback.h"\nextern void primitive(void *);\n'
        'void invoke(void (*f)(void *),void *p){f(p);}\n'
        'void dispose_a(void *p){primitive(p);}\n'
        'void dispose_b(void *p){primitive(p);}\n')
    documents=[discover(path, [], plugin=plugin, out=tmp_path/(path.stem+'.json'))
               for path in [users, helpers]]
    rows=derive(documents)['records']
    a=next(r for r in rows if r['name']=='a');b=next(r for r in rows if r['name']=='b')
    names=lambda row:{user['name'] for user in row['users']}
    assert {'release_a','invoke','dispose_a'} <= names(a)
    assert {'release_b','invoke','dispose_b'} <= names(b)
    assert not {'release_b','dispose_b'} & names(a)
    assert not {'release_a','dispose_a'} & names(b)
    assert any(site['target'].endswith(':dispose_a') for site in a['callback_sites'])
    assert any(site['target'].endswith(':dispose_b') for site in b['callback_sites'])


def test_callbacks_follow_fields_arrays_and_recursive_wrappers(tmp_path):
    plugin = build('migrate/layout_users.cpp', plugin=True)
    source=tmp_path/'callback.c'
    source.write_text('struct a {int value;};struct owner {void *data;void (*release)(void *);};\n'
        'extern void primitive(void *);void dispose(void *p){primitive(p);}\n'
        'struct owner root={.release=dispose};void (*table[2])(void *)={dispose,0};\n'
        'void invoke(void (*f)(void *),void *p,unsigned n){if(n)invoke(f,p,n-1);else f(p);}\n'
        'void release(struct owner *o){struct a *p=o->data;invoke(o->release,p,3);}\n'
        'void release_table(struct a *p){invoke(table[0],p,1);}\n')
    facts=discover(source, [], plugin=plugin, out=tmp_path/'facts.json')
    row=next(r for r in derive([facts])['records'] if r['name']=='a')
    assert {'release','release_table','invoke','dispose'} <= {u['name'] for u in row['users']}
    assert any(o['call'].get('symbol')=='primitive' for o in row['obligations'])
    assert any(site['target'].endswith(':dispose') for site in row['callback_sites'])


def test_callback_casts_and_return_aliases_infer_opaque_slot_users(tmp_path):
    plugin=build('migrate/layout_users.cpp',plugin=True)
    source=tmp_path/'opaque.c'
    source.write_text('struct item {int value;};struct owner {void *data;};\n'
        'extern void primitive(void *);void *identity(void *p){return p;}\n'
        'void *invoke(void *(*f)(void *),void *p){return f(p);}\n'
        'void *dispose(void *p){struct item *typed=p;primitive(typed);return 0;}\n'
        'void release(struct owner *o){invoke(dispose,o->data);}\n'
        'int read(struct owner *o){struct item *p=invoke(identity,o->data);return p->value;}\n'
        'void other_release(struct owner *o){primitive(o->data);}\n')
    facts=discover(source,[],plugin=plugin,out=tmp_path/'facts.json')
    row=next(r for r in derive([facts])['records'] if r['name']=='item')
    assert {'release','read','other_release','dispose','invoke','identity'} <= {u['name'] for u in row['users']}
    assert row['pointer_slots']
    assert any(o['call'].get('symbol')=='primitive' for o in row['obligations'])


def test_header_local_layout_users_keep_their_configured_source_unit(tmp_path):
    plugin=build('migrate/layout_users.cpp',plugin=True)
    header=tmp_path/'local.h'
    header.write_text('struct a {int value;};struct b {long value;};\n'
        'extern void primitive(void *);\n'
        'static void holder(void *p){TYPE *typed=p;primitive(typed);}\n')
    documents=[]
    for name in ['a','b']:
        source=tmp_path/(name+'.c')
        source.write_text('#define TYPE struct '+name+'\n#include "local.h"\n'
            'void root_'+name+'(TYPE *p){holder(p);}\n')
        documents.append(discover(source,[],plugin=plugin,out=tmp_path/(name+'.json')))
    rows=derive(documents)['records']
    for name in ['a','b']:
        row=next(r for r in rows if r['name']==name)
        assert {u['name'] for u in row['users']}=={'holder','root_'+name}
        holder=next(u for u in row['users'] if u['name']=='holder')
        assert '@'+str(tmp_path/(name+'.c')) in holder['id']

"""All nominal records and call-local opaque lifetime flow, without type lists."""
from pathlib import Path

from tests.toolchain import build
from runtime.link.layout_users import discover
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

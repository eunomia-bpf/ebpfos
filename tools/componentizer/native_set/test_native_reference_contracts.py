"""One forwarding/reference family. Host checks are diagnostics, not admission."""

import argparse, hashlib, json, struct, subprocess

from pathlib import Path

commands = []

checks = []

def run(args):
    args = list(map(str, args)); r = subprocess.run(args, capture_output=True, text=True)
    commands.append(dict(argv=args, rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
    (w / 'commands.json').write_text(json.dumps(commands, indent=2))
    assert r.returncode == 0, (args, r.returncode, r.stderr)
    return r

def check(name, value):
    assert value, name
    checks.append(dict(control=name, passed=True))

source = '''
struct object { unsigned usage, rcu_users; };
struct other { unsigned usage, rcu_users; };
extern void capture(void *);
extern void marker(void);
#define NOINLINE __attribute__((noinline))
NOINLINE void native_release(struct object *p) { __atomic_fetch_sub(&p->rcu_users,1,3); capture(p); }
NOINLINE void native_wrong_domain(struct object *p) { __atomic_fetch_sub(&p->usage,1,3); capture(p); }
NOINLINE void native_extra(struct object *p) { native_release(p); }
NOINLINE void native_shifted(struct object *p) { native_release(p); }
NOINLINE void native_tagged(struct object *p) { native_release(p); }
NOINLINE void native_reserved(struct object *p) { native_release(p); }
NOINLINE void native_effects(struct object *p) { native_release(p); }
NOINLINE void native_wrongtype(struct other *p) { capture(p); }
NOINLINE void unregistered(struct object *p) { native_release(p); }
NOINLINE void native_chain_leaf(struct object *p) { __atomic_fetch_sub(&p->rcu_users,1,3); capture(p); }
NOINLINE void native_chain_mid(struct object *p) { native_chain_leaf(p); }
NOINLINE void native_inner_shifted(struct object *p) { native_shifted(p+1); }
NOINLINE void native_inner_reserved(struct object *p__uninit) { native_reserved(p__uninit); }
NOINLINE void stock_inner_reserved(struct object *p__uninit) { native_inner_reserved(p__uninit); }
NOINLINE void stock_chain(struct object *p) { native_chain_mid(p); }
NOINLINE void stock_chain_alias(struct object *p) { native_chain_mid(p); }
NOINLINE void stock_inner_shifted(struct object *p) { native_inner_shifted(p); }
NOINLINE void stock_release(struct object *p) { native_release(p); }
NOINLINE void stock_extra(struct object *p) { marker(); native_extra(p); }
NOINLINE void stock_shifted(struct object *p) { native_shifted(p+1); }
NOINLINE void stock_tagged(struct object *p __attribute__((btf_decl_tag("arg:nonnull")))) { native_tagged(p); }
NOINLINE void stock_reserved(struct object *p__uninit) { native_reserved(p__uninit); }
NOINLINE void stock_effects(struct object *p) { native_effects(p); }
NOINLINE void stock_wrongtype(struct object *p) { native_wrongtype((struct other *)p); }
NOINLINE void stock_unregistered(struct object *p) { unregistered(p); }
'''

ids = {}

index = 1

def pairs(functions, stock=False):
    return ','.join('{' + str(ids[n]) + ',' + str(34 if n == 'stock_effects' else 2 if stock else 64) + '}' for n in functions)

def infer(label, definition, contexts):
    run([a.tools / 'native-reference-contracts', w / 'native.bc', w / 'image.o', definition, contexts,
         w / (label + '.def'), w / (label + '.json')])
    return json.loads((w / (label + '.json')).read_text())


def main():
    global a, after, applied, at, before, count, flags, header, ids, index, info, kind, length, magic, metadata, n, name, names, names_length, names_off, native, off, p, r, raw, reasons, repeat, stock, typ, version, w, widths, x, y
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tools', 'pahole', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    w = a.out.resolve()
    w.mkdir(parents=True, exist_ok=True)
    (w / 'family.c').write_text(source)
    run(['clang-18', '-O1', '-g', '-fvisibility=hidden', '-emit-llvm', '-c', w / 'family.c', '-o', w / 'native.bc'])
    run(['llc-18', '-filetype=obj', w / 'native.bc', '-o', w / 'native.o'])
    run([a.pahole, '-j1', '--btf_features=encode_force,var,global_var,optimized_func,consistent_func,decl_tag',
         '--btf_encode_detached=' + str(w / 'native.btf'), w / 'native.o'])
    raw = (w / 'native.btf').read_bytes()
    magic, version, flags, header, off, length, names_off, names_length = struct.unpack_from('<HBBIIIII', raw)
    assert magic == 0xeb9f and version == 1
    names = raw[header + names_off:header + names_off + names_length]
    at = header + off
    while at < header + off + length:
        name, info, typ = struct.unpack_from('<III', raw, at); kind = (info >> 24) & 31; count = info & 65535
        if kind == 12:
            ids[names[name:].split(b'\0', 1)[0].decode()] = index
        widths = {1:4, 2:0, 3:12, 4:12*count, 5:12*count, 6:8*count, 7:0, 8:0,
                  9:0, 10:0, 11:0, 12:0, 13:8*count, 14:4, 15:12*count, 16:0, 17:4, 18:0, 19:12*count}
        at += 12 + widths[kind]; index += 1
    native = [n for n in ids if n.startswith('native_')]
    stock = [n for n in ids if n.startswith('stock_')]
    metadata = '''struct pair { unsigned id, flags; };
struct stock_set {unsigned count,flags;struct pair pairs[%d];};
const struct stock_set stock __asm__("__BTF_ID__set8__family") __attribute__((section(".BTF_ids"),used))={%d,1,{%s}};
struct native_set {unsigned count,flags;struct pair pairs[%d];};
const struct native_set ebpfos_native_ids __attribute__((section(".BTF_ids"),used))={%d,1,{%s}};
''' % (len(stock), len(stock), pairs(stock, True), len(native), len(native), pairs(native))
    (w / 'metadata.c').write_text(metadata)
    run(['clang-18', '-c', w / 'metadata.c', '-o', w / 'metadata.o'])
    run(['llvm-objcopy-18', '--add-section', '.BTF=' + str(w / 'native.btf'), w / 'native.o', w / 'typed.o'])
    run(['ld.lld-18', '-r', w / 'typed.o', w / 'metadata.o', '-o', w / 'image.o'])
    (w / 'base.def').write_text(''.join('NATIVE_FUNCTION(%s, %s, KF_DESTRUCTIVE)\n' % (n, n) for n in native))
    (w / 'contexts.json').write_text(json.dumps(dict(required_contexts=[dict(function='native_effects', require_sleepable=True)])))
    r = infer('inferred', w / 'base.def', w / 'contexts.json')
    expected = {('stock_release','native_release'), ('stock_chain','native_chain_mid'),
                ('stock_chain','native_chain_leaf'), ('stock_chain_alias','native_chain_mid'),
                ('stock_inner_reserved','native_inner_reserved'),
                ('stock_chain_alias','native_chain_leaf'), ('stock_inner_shifted','native_inner_shifted')}
    check('exact forwarding release closes over each checked edge',
          {(x['stock_function'],x['native_function']) for x in r['witnesses']} == expected)
    selected_names = {target for _,target in expected}
    requirements = {row['function'] for row in r['required_contexts'] if row.get('require_release')}
    check('complete release requirements cover exactly inherited targets', requirements == selected_names)
    (w/'expected-releases.json').write_text(json.dumps(sorted(selected_names)))
    check('equal pointer types do not merge reference domains', 'KF_RELEASE' not in
          next(x for x in (w / 'inferred.def').read_text().splitlines() if x.startswith('NATIVE_FUNCTION(native_wrong_domain,')))
    reasons = {x['stock_function']: x['reason'] for x in r['unmodeled']}
    check('inner argument-name contract stops inheritance',
          reasons.get('stock_inner_reserved') == 'source argument-name contracts differ' and
          next(row for row in r['unmodeled'] if row['stock_function'] == 'stock_inner_reserved')['forwarder'] == 'native_inner_reserved')
    for name in ['stock_extra', 'stock_shifted', 'stock_tagged', 'stock_reserved', 'stock_effects', 'stock_wrongtype', 'stock_unregistered']:
        check(name + ' refuses', name in reasons)
    before = (w / 'image.o').read_bytes()
    run([a.tools / 'apply-context-flags', w / 'image.o', w / 'inferred.json', w / 'applied.json'])
    after = (w / 'image.o').read_bytes()
    applied = json.loads((w / 'applied.json').read_text())
    check('only release and inherited sleepability bits change', len(before) == len(after) and
          sorted(x ^ y for x, y in zip(before, after) if x != y) == [2] * len(selected_names) + [32])
    check('native release is an ownership requirement', next(x for x in applied['functions'] if x['function'] == 'native_release')['after_flags'] == 66)
    repeat = infer('repeat', w / 'inferred.def', w / 'inferred.json')
    check('repeat preserves registry and complete requirements', (w / 'repeat.def').read_bytes() == (w / 'inferred.def').read_bytes() and
          repeat['required_contexts'] == r['required_contexts'] and all(not row['added_release'] for row in repeat['witnesses']))
    run([a.tools / 'apply-context-flags', w / 'image.o', w / 'repeat.json', w / 'repeat-applied.json'])
    check('repeat changes no image byte', (w / 'image.o').read_bytes() == after)
    (w / 'controls.json').write_text(json.dumps(checks, indent=2))
    print('Native release forwarding controls passed; host diagnostics only.')

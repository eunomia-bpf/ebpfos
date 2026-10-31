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
NOINLINE void native_rcu_effects(struct object *p) { native_release(p); }
NOINLINE void native_combined_effects(struct object *p) { native_release(p); }
NOINLINE void native_sleep_leaf(struct object *p) { __atomic_fetch_sub(&p->rcu_users,1,3); capture(p); }
NOINLINE void native_sleep_mid(struct object *p) { native_sleep_leaf(p); }
NOINLINE void native_missing_sleep(struct object *p) { native_release(p); }
NOINLINE void native_missing_rcu(struct object *p) { native_release(p); }
NOINLINE void native_partial_context(struct object *p) { native_release(p); }
NOINLINE void native_unsupported(struct object *p) { native_release(p); }
NOINLINE void stock_rcu_effects(struct object *p) { native_rcu_effects(p); }
NOINLINE void stock_combined_effects(struct object *p) { native_combined_effects(p); }
NOINLINE void stock_sleep_chain(struct object *p) { native_sleep_mid(p); }
NOINLINE void stock_missing_sleep(struct object *p) { native_missing_sleep(p); }
NOINLINE void stock_missing_rcu(struct object *p) { native_missing_rcu(p); }
NOINLINE void stock_partial_context(struct object *p) { native_partial_context(p); }
NOINLINE void stock_unsupported(struct object *p) { native_unsupported(p); }
NOINLINE void native_wrongtype(struct other *p) { capture(p); }
NOINLINE void unregistered(struct object *p) { native_release(p); }
NOINLINE void native_chain_leaf(struct object *p) { __atomic_fetch_sub(&p->rcu_users,1,3); capture(p); }
NOINLINE void native_chain_mid(struct object *p) { native_chain_leaf(p); }
NOINLINE void native_inner_shifted(struct object *p) { native_shifted(p+1); }
NOINLINE void native_inner_reserved(struct object *p__uninit) { native_reserved(p__uninit); }
NOINLINE void stock_inner_reserved(struct object *p__uninit) { native_inner_reserved(p__uninit); }
NOINLINE void stock_chain(struct object *p) { native_chain_mid(p); }
NOINLINE void stock_chain_alias(struct object *p) { native_chain_mid(p); }
extern struct object *create(unsigned key);
NOINLINE struct object *native_acquire(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_mid(unsigned key) { return native_acquire(key); }
NOINLINE struct object *native_nonnull(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_sleep(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_missing(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_extra(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_offset(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_changed(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_ignored(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_tagged(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_returnattr(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_opposite(unsigned key) { return create(key); }
NOINLINE struct other *native_acquire_wrongtype(unsigned key) { return (void *)create(key); }
NOINLINE void *native_acquire_opaque(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_target_special(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_special(unsigned key) { return create(key); }
NOINLINE struct object *native_acquire_unknown(unsigned key) { return create(key); }
NOINLINE struct object *stock_acquire(unsigned key) { return native_acquire_mid(key); }
NOINLINE struct object *stock_nonnull(unsigned key) { return native_nonnull(key); }
NOINLINE struct object *stock_acquire_sleep(unsigned key) { return native_acquire_sleep(key); }
NOINLINE struct object *stock_acquire_missing(unsigned key) { return native_acquire_missing(key); }
NOINLINE struct object *stock_acquire_extra(unsigned key) { marker(); return native_acquire_extra(key); }
NOINLINE struct object *stock_acquire_offset(unsigned key) { return native_acquire_offset(key)+1; }
NOINLINE struct object *stock_acquire_changed(unsigned key) { return native_acquire_changed(key+1); }
NOINLINE struct object *stock_acquire_ignored(unsigned key) { native_acquire_ignored(key); return (void *)0; }
NOINLINE struct object *stock_acquire_tagged(unsigned key __attribute__((btf_decl_tag("arg:constant")))) { return native_acquire_tagged(key); }
__attribute__((returns_nonnull)) NOINLINE struct object *stock_acquire_returnattr(unsigned key) { return native_acquire_returnattr(key); }
NOINLINE struct object *stock_acquire_opposite(unsigned key) { return native_acquire_opposite(key); }
NOINLINE struct object *stock_acquire_wrongtype(unsigned key) { return (void *)native_acquire_wrongtype(key); }
NOINLINE void *stock_acquire_opaque(unsigned key) { return native_acquire_opaque(key); }
NOINLINE struct object *stock_acquire_target(unsigned key) { return native_acquire_target_special(key); }
NOINLINE struct object *stock_acquire_special(unsigned key) { return native_acquire_special(key); }
NOINLINE struct object *stock_acquire_unknown(unsigned key) { return native_acquire_unknown(key); }
NOINLINE void stock_inner_shifted(struct object *p) { native_inner_shifted(p); }
NOINLINE void native_flow_leaf(struct object *p) { __atomic_fetch_sub(&p->rcu_users,1,3); capture(p); }
NOINLINE void native_flow_mid(struct object *p) { native_flow_leaf(p); }
NOINLINE void stock_flow_release(struct object *p) { native_flow_mid(p); }
NOINLINE struct object *native_flow_acquire(unsigned key) { return create(key); }
NOINLINE struct object *native_flow_acquire_mid(unsigned key) { return native_flow_acquire(key); }
NOINLINE struct object *stock_flow_acquire(unsigned key) { return native_flow_acquire_mid(key); }
NOINLINE void native_flow_loop(struct object *p) { native_release(p); }
NOINLINE void native_flow_conditional(struct object *p) { native_release(p); }
NOINLINE void stock_flow_loop(struct object *p) { native_flow_loop(p); }
NOINLINE void stock_flow_conditional(struct object *p) { native_flow_conditional(p); }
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

native_contexts = dict(native_effects=32, native_rcu_effects=2048, native_combined_effects=2080,
                       native_sleep_mid=32, native_sleep_leaf=32, native_partial_context=32, native_acquire_sleep=32)
stock_contexts = dict(stock_effects=32, stock_rcu_effects=2048, stock_combined_effects=2080,
                      stock_sleep_chain=32, stock_missing_sleep=32, stock_missing_rcu=2048,
                      stock_partial_context=2080, stock_unsupported=128, stock_acquire_sleep=32, stock_acquire_missing=32, stock_acquire_unknown=128)


acquire_roots = {name for name in ['stock_acquire', 'stock_nonnull', 'stock_acquire_sleep', 'stock_flow_acquire',
    'stock_acquire_missing', 'stock_acquire_extra', 'stock_acquire_offset', 'stock_acquire_changed',
    'stock_acquire_ignored', 'stock_acquire_tagged', 'stock_acquire_returnattr', 'stock_acquire_opposite',
    'stock_acquire_opaque', 'stock_acquire_unknown', 'stock_acquire_wrongtype', 'stock_acquire_special', 'stock_acquire_target']}


def pairs(functions, stock=False):
    # The retained image intentionally predates complete declaration effects.
    return ','.join('{' + str(ids[n]) + ',' + str(((1 | (0 if n == "stock_nonnull" else 4) if n in acquire_roots else 2) | stock_contexts.get(n, 0)) if stock else 64) + '}' for n in functions)


def infer(label, definition, contexts, image=None):
    run([a.tools / 'native-reference-contracts', w / 'native.bc', image or w / 'image.o', definition, contexts,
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
    # Retain the compiler's instructions, attributes and debug/prototype data,
    # splitting exact forwarding operations across explicit LLVM CFG edges.
    # No synthetic reference body executes; these are inference inputs.
    run(['llvm-dis-18', w/'native.bc', '-o', w/'native.ll'])
    split_names = {'stock_flow_release', 'native_flow_mid', 'stock_flow_acquire',
                   'native_flow_acquire_mid', 'stock_flow_loop', 'stock_flow_conditional',
                   'stock_extra', 'stock_shifted', 'native_inner_shifted'}
    rewritten = []; function = None; call_index = 0
    for line in (w/'native.ll').read_text().splitlines():
        if line.startswith('define '):
            function = line.split('@',1)[1].split('(',1)[0]; call_index = 0
        if function in split_names and ' call ' in line:
            conditional = function == 'stock_flow_conditional'
            call_label = 'forward.call.'+str(call_index); call_index += 1
            rewritten += [('  br i1 true, label %'+call_label+', label %'+call_label) if conditional else
                          '  br label %'+call_label, call_label+':']
        if function in split_names and line.lstrip().startswith('ret '):
            rewritten += ['  br label %forward.return', 'forward.return:']
            if function == 'stock_flow_loop':
                rewritten += ['  br label %forward.return', 'unreachable.return:']
        rewritten.append(line)
        if line == '}': function = None
    (w/'native.ll').write_text('\n'.join(rewritten)+'\n')
    run(['llvm-as-18', w/'native.ll', '-o', w/'native.bc'])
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
    # Linux BTF_ID_LIST has no ELF size. Internal generated ID labels do
    # not terminate it; the following owner does. Its ID must stay outside.
    metadata += r'''
__asm__(".pushsection .BTF_ids,\"a\"\n"
        ".globl special_kfunc_list\n special_kfunc_list:\n .long %d\n"
        ".local __BTF_ID__func__fixture__1\n __BTF_ID__func__fixture__1:\n .long %d\n"
        ".globl __BTF_ID__set8__after_special\n __BTF_ID__set8__after_special:\n .long 1,0,%d\n"
        ".size __BTF_ID__set8__after_special,12\n .popsection\n");
''' % (ids['stock_acquire_special'], ids['native_acquire_target_special'], ids['stock_acquire'])
    (w / 'metadata.c').write_text(metadata)
    run(['clang-18', '-c', w / 'metadata.c', '-o', w / 'metadata.o'])
    run(['llvm-objcopy-18', '--add-section', '.BTF=' + str(w / 'native.btf'), w / 'native.o', w / 'typed.o'])
    run(['ld.lld-18', '-r', w / 'typed.o', w / 'metadata.o', '-o', w / 'image.o'])
    (w / 'base.def').write_text(''.join('NATIVE_FUNCTION(%s, %s, KF_DESTRUCTIVE%s%s)\n' %
        (n, n, ' | KF_SLEEPABLE' if native_contexts.get(n, 0) & 32 else '',
         ' | KF_RCU_PROTECTED' if native_contexts.get(n, 0) & 2048 else '') for n in native))
    base = (w/'base.def').read_text().replace('NATIVE_FUNCTION(native_acquire_opposite, native_acquire_opposite, KF_DESTRUCTIVE)', 'NATIVE_FUNCTION(native_acquire_opposite, native_acquire_opposite, KF_DESTRUCTIVE | KF_RELEASE)')
    (w/'base.def').write_text(base)
    (w / 'contexts.json').write_text(json.dumps(dict(required_contexts=[dict(function='native_effects', require_sleepable=True)])))
    r = infer('inferred', w / 'base.def', w / 'contexts.json')
    expected = {('stock_flow_release','native_flow_mid'), ('stock_flow_release','native_flow_leaf'), ('stock_release','native_release'), ('stock_chain','native_chain_mid'),
                ('stock_chain','native_chain_leaf'), ('stock_chain_alias','native_chain_mid'),
                ('stock_inner_reserved','native_inner_reserved'),
                ('stock_chain_alias','native_chain_leaf'), ('stock_inner_shifted','native_inner_shifted'),
                ('stock_effects','native_effects'), ('stock_rcu_effects','native_rcu_effects'),
                ('stock_combined_effects','native_combined_effects'), ('stock_sleep_chain','native_sleep_mid'),
                ('stock_sleep_chain','native_sleep_leaf')}
    check('exact forwarding release closes over each checked edge',
          {(x['stock_function'],x['native_function']) for x in r['witnesses'] if x['stock_flags'] & 2} == expected)
    acquired = {('stock_flow_acquire','native_flow_acquire_mid'), ('stock_flow_acquire','native_flow_acquire'), ('stock_acquire','native_acquire_mid'), ('stock_acquire','native_acquire'),
                ('stock_nonnull','native_nonnull'), ('stock_acquire_sleep','native_acquire_sleep')}
    check('exact acquired returns retain stock domain and nullable contract',
          {(x['stock_function'],x['native_function']) for x in r['witnesses'] if x['stock_flags'] & 1} == acquired)
    acquired_names = {target for _,target in acquired}
    nullable_names = acquired_names - {'native_nonnull'}
    (w/'expected-acquires.json').write_text(json.dumps(sorted(acquired_names)))
    (w/'expected-nullable.json').write_text(json.dumps(sorted(nullable_names)))
    check('complete acquired return requirements',
          {row['function'] for row in r['required_contexts'] if row.get('require_acquire')} == acquired_names and
          {row['function'] for row in r['required_contexts'] if row.get('require_ret_null')} == nullable_names)
    selected_names = {target for _,target in expected}
    requirements = {row['function'] for row in r['required_contexts'] if row.get('require_release')}
    check('complete release requirements cover exactly inherited targets', requirements == selected_names | {'native_acquire_opposite'})
    (w/'expected-releases.json').write_text(json.dumps(sorted(selected_names | {'native_acquire_opposite'})))
    expected_contexts = {name: {key: True for flag, key in [(32, 'require_sleepable'), (2048, 'require_rcu_protected')]
                               if bits & flag} for name, bits in native_contexts.items()}
    (w/'expected-contexts.json').write_text(json.dumps(expected_contexts))
    actual_contexts = {row['function']: {key: row.get(key) for key in ['require_sleepable', 'require_rcu_protected']
                                        if row.get(key)} for row in r['required_contexts']}
    check('all existing context restrictions retain complete requirements',
          all(actual_contexts.get(name) == context for name, context in expected_contexts.items()))
    check('equal pointer types do not merge reference domains', 'KF_RELEASE' not in
          next(x for x in (w / 'inferred.def').read_text().splitlines() if x.startswith('NATIVE_FUNCTION(native_wrong_domain,')))
    reasons = {x['stock_function']: x['reason'] for x in r['unmodeled']}
    check('inner argument-name contract stops inheritance',
          reasons.get('stock_inner_reserved') == 'source argument-name contracts differ' and
          next(row for row in r['unmodeled'] if row['stock_function'] == 'stock_inner_reserved')['forwarder'] == 'native_inner_reserved')
    for name in ['stock_flow_loop', 'stock_flow_conditional', 'stock_extra', 'stock_shifted', 'stock_tagged', 'stock_reserved', 'stock_missing_sleep', 'stock_missing_rcu', 'stock_partial_context', 'stock_unsupported', 'stock_wrongtype', 'stock_unregistered']:
        check(name + ' refuses', name in reasons)
    check('special roots and targets retain their verifier protocol',
          reasons['stock_acquire_special'] == 'verifier special return protocol unavailable or unmodeled' and
          reasons['stock_acquire_target'] == 'verifier special target protocol unmodeled')
    for name in acquire_roots - {'stock_acquire', 'stock_nonnull', 'stock_acquire_sleep', 'stock_flow_acquire'}:
        check(name + ' preserves acquired return barrier', name in reasons)
    for name in ['stock_missing_sleep', 'stock_missing_rcu', 'stock_partial_context']:
        check(name + ' preserves missing context barrier', reasons[name] == 'additional stock contexts absent from Native contract')
    check('unmodeled stock permission flags remain unresolved', reasons['stock_unsupported'] == 'additional stock effects require separate modeling')
    check('inner forwarding needs matching existing contexts',
          next(row for row in r['unmodeled'] if row['stock_function'] == 'stock_effects')['forwarder'] == 'native_effects')
    run(['llvm-objcopy-18', '--strip-symbol=special_kfunc_list', w/'image.o', w/'unavailable.o'])
    unavailable = infer('unavailable', w/'base.def', w/'contexts.json', w/'unavailable.o')
    check('missing verifier special table supplies no acquired return contract',
          not any(row.get('require_acquire') for row in unavailable['required_contexts']) and
          {row['native_function'] for row in unavailable['witnesses']} == selected_names)
    (w/'empty-source.json').write_text('[]\n')
    run([a.tools/'native-context-contracts', w/'native.bc', w/'image.o', w/'inferred.def', '-',
         w/'context.def', w/'context.json', w/'empty-source.json', '--effects=sleep'])
    context_rows = json.loads((w/'context.json').read_text())['required_contexts']
    check('source context phase retains already recorded reference requirements',
          {row['function'] for row in context_rows if row.get('require_acquire')} == acquired_names and
          {row['function'] for row in context_rows if row.get('require_ret_null')} == nullable_names and
          {row['function'] for row in context_rows if row.get('require_release')} == selected_names | {'native_acquire_opposite'})
    check('context phase preserves every recorded registration flag', (w/'context.def').read_bytes() == (w/'inferred.def').read_bytes())
    before = (w / 'image.o').read_bytes()
    (w/'unapplied.o').write_bytes(before)
    run([a.tools / 'apply-context-flags', w / 'image.o', w / 'context.json', w / 'applied.json'])
    after = (w / 'image.o').read_bytes()
    applied = json.loads((w / 'applied.json').read_text())
    expected_flags = {name: 64 | native_contexts.get(name, 0) | (2 if name in selected_names else 0)
                      for name in selected_names | native_contexts.keys()}
    expected_flags.update({name: 64 | native_contexts.get(name, 0) | 1 | (4 if name in nullable_names else 0) for name in acquired_names})
    expected_flags['native_acquire_opposite'] = 66
    check('complete per-function reference and context flags are retained',
          {row['function']: row['after_flags'] for row in applied['functions']} == expected_flags)
    expected_delta = sorted(byte for flags in expected_flags.values()
                            for byte in (flags ^ 64).to_bytes(4, 'little') if byte)
    check('only inferred reference and recorded context bits change', len(before) == len(after) and
          sorted(x ^ y for x, y in zip(before, after) if x != y) == expected_delta)
    check('native release is an ownership requirement', next(x for x in applied['functions'] if x['function'] == 'native_release')['after_flags'] == 66)
    repeat = infer('repeat', w / 'inferred.def', w / 'inferred.json')
    check('repeat preserves registry and complete requirements', (w / 'repeat.def').read_bytes() == (w / 'inferred.def').read_bytes() and
          repeat['required_contexts'] == r['required_contexts'] and all(not row[key] for row in repeat['witnesses'] for key in ['added_release', 'added_acquire', 'added_ret_null']))
    run([a.tools / 'apply-context-flags', w / 'image.o', w / 'repeat.json', w / 'repeat-applied.json'])
    check('repeat changes no image byte', (w / 'image.o').read_bytes() == after)
    (w / 'controls.json').write_text(json.dumps(checks, indent=2))
    print('Native reference forwarding controls passed; host diagnostics only.')

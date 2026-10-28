"""One fixed-callback ABI family; complete effects, positions and refusals."""

import argparse

import json

import subprocess

from pathlib import Path

commands = []

def run(label, argv):
    argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True)
    (w / (label + '.log')).write_bytes(r.stdout + r.stderr)
    commands.append(dict(label=label, argv=argv, rc=r.returncode))
    (w / 'commands.json').write_text(json.dumps(commands, indent=2))
    r.check_returncode(); return r.stdout.decode()

result = dict(exports=9, rewritten=9, host_pairs=16384, differences=0,
              controls=23, repeat_changes=0, KVM=False)


def main():
    global a, annotated, discovered, inside, inventory, n, name, native_original, normalized, original, p, r, repeated, report, request, result, special, symbols, text, unlinked, w, x
    p = argparse.ArgumentParser(__doc__)
    for name in ('exporter', 'binder', 'inventory', 'pahole', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    w = a.out.resolve()
    w.mkdir(parents=True, exist_ok=True)
    (w / 'native.c').write_text(r'''
typedef unsigned long word;
struct state { word words[4]; };
typedef word (*callback_t)(struct state *, word);
static word counter;
__attribute__((noinline,used)) word cb_a(struct state *p, word x) {
  counter+=p->words[0]^x; p->words[2]+=x*7; return p->words[2]^counter;
}
__attribute__((noinline,used)) word cb_b(struct state *p, word x) {
  counter^=x+p->words[1]; p->words[3]^=x*13; return p->words[3]+counter;
}
__attribute__((noinline,used)) int wrong(struct state *p, word x) { return (int)x; }
__attribute__((noinline,used)) word first(callback_t cb, struct state *p, word a, word b, word c, word d) {
  p->words[0]+=a; word x=cb(p,b); p->words[1]^=c; return cb(p,d)+x;
}
__attribute__((noinline,used)) word last(struct state *p, word a, word b, word c, word d, callback_t cb) {
  p->words[1]^=a; word x=cb(p,c); p->words[0]+=b; return cb(p,d)^x;
}
__attribute__((noinline,used)) word short_call(struct state *p, callback_t cb) {
  return cb(p,p->words[0])^p->words[1];
}
__attribute__((noinline,used)) word middle(struct state *p, callback_t cb, word x) {
  p->words[3]+=x; return cb(p,x)^p->words[0];
}
__attribute__((noinline,used)) word solo(callback_t cb) {
  struct state local={{7,11,13,17}}; word v=cb(&local,counter);
  return v^local.words[0]^local.words[1]^local.words[2]^local.words[3];
}
__attribute__((noinline,used)) word four(struct state *p, word x, callback_t cb, word y) {
  p->words[0]^=y; return cb(p,x);
}
__attribute__((noinline,used)) word five(struct state *p, word x, callback_t cb, word y, word z) {
  p->words[1]^=y; return cb(p,x)+cb(p,z);
}
__attribute__((noinline)) static word erased(struct state *p, callback_t cb) {
  word value=cb(p,p->words[0]); p->words[1]^=value; return value;
}
__attribute__((noinline)) static word erased_first(callback_t cb, struct state *p, word x) {
  word value=cb(p,x); p->words[3]+=value; return value;
}
void erased_entry(struct state *p) { erased(p,cb_a);erased_first(cb_b,p,p->words[2]); }
word entry(struct state *p, word x) {
  word v=first(cb_a,p,x,~x,x>>3,x*3)+last(p,x^7,x*5,x>>7,x+11,cb_b);
  v+=short_call(p,cb_a); v^=middle(p,cb_b,x); v+=solo(cb_a);
  v^=four(p,x,cb_b,~x); return v+five(p,x,cb_b,~x,x>>3);
}
word other(struct state *p, word x) { return first(cb_b,p,x,x,x,x); }
word dynamic(struct state *p, word x, int choice) { return first(choice?cb_a:cb_b,p,x,x,x,x); }
word null_callback(struct state *p, word x) { return first((callback_t)0,p,x,x,x,x); }
word wrong_callback(struct state *p, word x) { return first((callback_t)wrong,p,x,x,x,x); }
word read_counter(void) { return counter; }
void reset_counter(void) { counter=0; }
''')
    run('native', ['clang-18', '-O1', '-g', '-fno-pie', '-fno-discard-value-names',
                   '-emit-llvm', '-c', w / 'native.c', '-o', w / 'native.bc'])
    run('native-object', ['llc-18', '-filetype=obj', w / 'native.bc', '-o', w / 'native.o'])
    run('native-btf', [a.pahole, '-J', '-j1', w / 'native.o'])
    (w / 'native.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n'
                                        for n in ('first','last','short_call','middle','solo','four','five','erased','erased_first')))
    (w / 'members').write_text('entry\nerased_entry\ndynamic\nnull_callback\nwrong_callback\n')
    inventory = a.inventory
    discovered = json.loads(run('inventory', [inventory, w / 'native.bc', w / 'native.o',
                                              w / 'native.def', w / 'members', w / 'requests']))
    assert discovered['requests'] == 9 and discovered['available'] == 0, discovered
    assert sum(bool(r.get('erased_callback')) for r in discovered['calls']) == 2, discovered
    assert {r['arity'] for r in discovered['calls']} == {1,2,3,4,5,6}, discovered
    (w / 'inside.members').write_text('entry\nfirst\ncb_a\n')
    inside = json.loads(run('inventory-inside', [inventory, w / 'native.bc', w / 'native.o',
                                                 w / 'native.def', w / 'inside.members', w / 'inside.requests']))
    assert inside['requests'] == 4, inside
    report = json.loads(run('export', [a.exporter, w / 'native.bc', w / 'native.o', w / 'native.def',
                                     w / 'requests', w / 'exported.bc', w / 'fragment.def']))
    assert report['exported'] == 9, report
    run('exported-object', ['llc-18', '-filetype=obj', w / 'exported.bc', '-o', w / 'exported.o'])
    run('exported-btf', [a.pahole, '-J', '-j1', w / 'exported.o'])
    (w / 'complete.def').write_bytes((w / 'native.def').read_bytes() + (w / 'fragment.def').read_bytes())
    unlinked = json.loads(run('inventory-unlinked', [inventory, w / 'native.bc', w / 'native.o',
                                                    w / 'complete.def', w / 'members', w / 'unlinked.requests']))
    assert unlinked['requests'] == 9 and unlinked['available'] == 0, unlinked
    assert run('bind', [a.binder, w / 'exported.bc', w / 'exported.o', w / 'complete.def',
                        w / 'bound.bc']).strip() == '9'
    assert run('normalized-bind', [a.binder, w / 'exported.bc', w / 'exported.o', w / 'complete.def',
                                   w / 'normalized-bound.bc', 'normalize']).strip() == '9'
    assert run('normalize-native', [a.binder, w / 'native.bc', w / 'native.o', w / 'native.def',
                                    w / 'normalized-native.bc', 'normalize-only']).strip() == '0'
    (w / 'erased.requests').write_text('erased 1 cb_a\nerased_first 0 cb_b\n')
    normalized = json.loads(run('normalized-export', [a.exporter, w / 'normalized-native.bc', w / 'native.o',
                                                     w / 'native.def', w / 'erased.requests',
                                                     w / 'normalized-export.bc', w / 'normalized-export.def']))
    assert normalized['exported'] == 2, normalized
    run('normalized-export-object', ['llc-18', '-filetype=obj', w / 'normalized-export.bc', '-o', w / 'normalized-export.o'])
    run('normalized-export-btf', [a.pahole, '-J', '-j1', w / 'normalized-export.o'])
    (w / 'normalized-complete.def').write_bytes((w / 'native.def').read_bytes() + (w / 'normalized-export.def').read_bytes())
    assert run('normalized-export-bind', [a.binder, w / 'normalized-export.bc', w / 'normalized-export.o',
                                         w / 'normalized-complete.def', w / 'normalized-export-bound.bc']).strip() == '0'
    repeated = json.loads(run('inventory-existing', [inventory, w / 'native.bc', w / 'exported.o',
                                                    w / 'complete.def', w / 'members', w / 'repeat.requests']))
    assert repeated['requests'] == 0 and repeated['available'] == 9, repeated
    assert run('repeat', [a.binder, w / 'bound.bc', w / 'exported.o', w / 'complete.def',
                          w / 'repeat.bc']).strip() == '0'
    run('unchanged-originals', ['llvm-diff-18', w / 'native.bc', w / 'bound.bc',
                               'first', 'last', 'short_call', 'middle', 'solo', 'four', 'five', 'cb_a', 'cb_b', 'other', 'dynamic',
                               'null_callback', 'wrong_callback'])
    text = run('bound-ir', ['llvm-dis-18', w / 'bound.bc', '-o', '-'])
    assert 'call i64 @__ebpfos_native_callback_0_5_first_cb_a(' in text
    assert 'call i64 @__ebpfos_native_callback_5_4_last_cb_b(' in text
    assert 'call void @__ebpfos_native_callback_1_6_erased_cb_a(' in text
    native_original = run('native-original-ir', ['llvm-dis-18', w / 'native.bc', '-o', '-'])
    special = native_original.replace('@cb_a(ptr ', '@cb_a(ptr inreg ', 1)
    assert special != native_original
    (w / 'special-callback.ll').write_text(special)
    result = json.loads(run('special-export', [a.exporter, w / 'special-callback.ll', w / 'native.o',
                                             w / 'native.def', w / 'requests',
                                             w / 'special-export.bc', w / 'special-export.def']))
    assert result['exported'] == 5, result
    original = run('original-ir', ['llvm-dis-18', w / 'exported.bc', '-o', '-'])
    (w / 'special-source.ll').write_text(original.replace('@cb_a(ptr ', '@cb_a(ptr inreg ', 1))
    assert run('special-bind', [a.binder, w / 'special-source.ll', w / 'exported.o',
                                w / 'complete.def', w / 'special-bound.bc']).strip() == '5'
    for name, request in [('wrong-prototype', 'first 0 wrong\n'), ('non-callback', 'first 1 cb_a\n')]:
        (w / (name + '.requests')).write_text(request)
        result = json.loads(run(name, [a.exporter, w / 'native.bc', w / 'native.o', w / 'native.def',
                                       w / (name + '.requests'), w / (name + '.bc'), w / (name + '.def')]))
        assert result['exported'] == 0, result
    for name, request in [('erased-wrong-identity', 'erased 1 cb_b\n'),
                          ('erased-wrong-slot', 'erased 0 cb_a\n')]:
        (w / (name + '.requests')).write_text(request)
        result = json.loads(run(name, [a.exporter, w / 'native.bc', w / 'native.o', w / 'native.def',
                                       w / (name + '.requests'), w / (name + '.bc'), w / (name + '.def')]))
        assert result['exported'] == 0, result
    annotated = original.replace('define internal fastcc void @erased(ptr nocapture noundef ',
                                 'define internal fastcc void @erased(ptr nocapture noundef "ebpfos.inferred.nonnull" ')
    assert annotated != original
    (w / 'annotated.ll').write_text(annotated)
    assert run('annotated-bind', [a.binder, w / 'annotated.ll', w / 'exported.o', w / 'complete.def',
                                  w / 'annotated-bound.bc']).strip() == '9'
    (w / 'contracted.def').write_text((w / 'native.def').read_text() + 'NATIVE_ARG(first, 1, "nonnull")\n')
    result = json.loads(run('contracted', [a.exporter, w / 'native.bc', w / 'native.o', w / 'contracted.def',
                                         w / 'requests', w / 'contracted.bc', w / 'contracted-exports.def']))
    assert result['exported'] == 8, result
    (w / 'contracted-bind.def').write_text((w / 'complete.def').read_text() + 'NATIVE_ARG(first, 1, "nonnull")\n')
    assert run('contracted-bind', [a.binder, w / 'exported.bc', w / 'exported.o', w / 'contracted-bind.def',
                                   w / 'contracted-bound.bc']).strip() == '8'
    (w / 'erased-contracted.def').write_text((w / 'native.def').read_text() + 'NATIVE_ARG(erased, 0, "nonnull")\n')
    result = json.loads(run('erased-contracted', [a.exporter, w / 'native.bc', w / 'native.o', w / 'erased-contracted.def',
                                                w / 'requests', w / 'erased-contracted.bc', w / 'erased-contracted-exports.def']))
    assert result['exported'] == 8, result
    run('candidate-object', ['llc-18', '-filetype=obj', w / 'bound.bc', '-o', w / 'candidate.o'])
    symbols = run('symbols', ['llvm-nm-18', '--extern-only', '--defined-only', '--format=posix', w / 'native.o'])
    (w / 'renames').write_text(''.join(x.split()[0] + ' before_' + x.split()[0] + '\n' for x in symbols.splitlines()))
    run('oracle-rename', ['llvm-objcopy-18', '--redefine-syms=' + str(w / 'renames'), w / 'native.o', w / 'oracle.o'])
    (w / 'driver.c').write_text(r'''
#include <stdio.h>
#include <string.h>
typedef unsigned long word;
struct state { word words[4]; };
extern word entry(struct state *,word),before_entry(struct state *,word);
extern word read_counter(void),before_read_counter(void);
extern void reset_counter(void),before_reset_counter(void);
extern void erased_entry(struct state *),before_erased_entry(struct state *);
int main(void) {
  word seed=0x1275938374591UL; reset_counter();before_reset_counter();
  for(unsigned i=0;i<16384;i++) {
    seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
    struct state a={{seed,~seed,seed>>9,seed*7}},b=a;
    word x=seed^0x93756a;
    word av=before_entry(&a,x),bv=entry(&b,x);
    before_erased_entry(&a);erased_entry(&b);
    if(av!=bv || before_read_counter()!=read_counter() || memcmp(&a,&b,sizeof(a)))return 1;
  }
  puts("result_store_pairs,16384\ndifferences,0"); return 0;
}
''')
    run('link', ['clang-18', '-O2', '-static', w / 'driver.c', w / 'oracle.o', w / 'candidate.o', '-o', w / 'family'])
    assert run('host', [w / 'family']) == 'result_store_pairs,16384\ndifferences,0\n'
    (w / 'summary.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))

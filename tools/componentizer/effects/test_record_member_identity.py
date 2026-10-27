#!/usr/bin/env python3
"""A complete sole record member supplies its own source nominal identity."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = '''
struct leaf {unsigned long value,other;};
typedef struct leaf leaf_type;
struct envelope {leaf_type member;};
struct unrelated {unsigned long value,other;};
union payload {struct leaf record;unsigned long raw[2];};
struct union_holder {union payload member;};
struct array_holder {struct leaf member[1];};
void child(struct envelope *p){p->member.value=1;}
void cast_other(struct unrelated *p){((struct leaf *)p)->value=1;}
void union_child(struct union_holder *p){p->member.record.value=1;}
void array_child(struct array_holder *p){p->member[0].value=1;}
void ordinary(struct leaf *p){p->value=1;}
void opaque(void *p){*(unsigned long *)p=1;}
void joined_children(struct envelope *p,struct envelope *q,unsigned pick){
 struct leaf *slot=pick?&p->member:&q->member;slot->value=1;}
void mixed_children(struct envelope *p,struct unrelated *q,unsigned pick){
 struct leaf *slot=pick?&p->member:(struct leaf *)q;slot->value=1;}
'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'authority', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    for name in ['reader', 'checker']:
        p.add_argument('--' + name, type=Path)
    a = p.parse_args()
    if bool(a.reader) != bool(a.checker):
        p.error('--reader and --checker must be supplied together')
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands, results = [], []

    def run(argv):
        r = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=r.args, rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        r.check_returncode(); return r.stdout

    (out/'source.c').write_text(SOURCE)
    run(['clang-18', '-O1', '-g', '-target', 'bpf', '-c', out/'source.c', '-o', out/'types.o'])
    erased = SOURCE[:SOURCE.index('void child(')] + '''
void keep_envelope(struct envelope *p){p->member.value=1;}
void keep_unrelated(struct unrelated *p){p->value=1;}
void keep_union(struct union_holder *p){p->member.record.value=1;}
void keep_array(struct array_holder *p){p->member[0].value=1;}
void child(void *p){} void cast_other(void *p){} void union_child(void *p){}
void array_child(void *p){} void ordinary(void *p){} void opaque(void *p){}
void joined_children(void *p,void *q,unsigned pick){}
void mixed_children(void *p,void *q,unsigned pick){}
'''
    (out/'erased.c').write_text(erased)
    run(['clang-18', '-O1', '-g', '-target', 'bpf', '-c', out/'erased.c', '-o', out/'erased.o'])
    run(['clang-18', '-O1', '-g', '-Xclang', '-disable-llvm-passes', '-emit-llvm',
         '-c', out/'source.c', '-o', out/'frontend.bc'])
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out/'frontend.bc', '-S', '-o', out/'source.ll'])
    original = (out/'source.ll').read_text()
    folded = '\n'.join(l for l in original.splitlines()
                       if not l.startswith('%struct.envelope =')).replace('%struct.envelope', '%struct.leaf')
    assert folded != original
    expected = dict(child=True, cast_other=False, union_child=False, array_child=False,
                    ordinary=True, opaque=False, joined_children=True, mixed_children=False)
    for layout, ir in [('original', original), ('folded', folded)]:
        for binding, image in [('bound', out/'types.o'), ('erased', out/'erased.o')]:
            folder = out/(layout+'-'+binding); folder.mkdir(exist_ok=True)
            unit = folder/'source.ll'; unit.write_text(ir); tables = {}
            for arm in ['before', 'after']:
                prefix = folder/arm
                run([getattr(a, arm).resolve(), '--input', unit, '--btf', image,
                     '--table', prefix.with_suffix('.scalar.tsv'),
                     '--report', prefix.with_suffix('.sites.tsv'),
                     '--load-table', prefix.with_suffix('.fields.tsv'),
                     '--write-types', prefix.with_suffix('.types.tsv')])
                tables[arm] = list(csv.DictReader(prefix.with_suffix('.types.tsv').open(), delimiter='\t'))
            leaf = next(r['btf_id'] for r in tables['after'] if r['type'] == 'leaf')
            for function, allowed in expected.items():
                eligibility = {}
                request = folder/(function+'.tsv')
                request.write_text(f'function\tbtf_id\toffset\tsize\n{function}\t{leaf}\t8\t8\n')
                for arm in ['before', 'after']:
                    prefix = folder/(function+'-'+arm)
                    facts = json.loads(run([a.authority.resolve(), folder/(arm+'.types.tsv'),
                        folder/(arm+'.fields.tsv'), request, prefix.with_suffix('.fields.tsv'),
                        prefix.with_suffix('.tiers.csv')]))
                    eligibility[arm] = bool(facts['eligible_requests'])
                assert eligibility['after'] == allowed, (layout, binding, function, eligibility)
                if binding == 'erased' and function in ['child', 'joined_children']:
                    assert not eligibility['before'], (layout, binding, function, eligibility)
                results.append(dict(layout=layout, binding=binding, function=function,
                    before_eligible=eligibility['before'], after_eligible=eligibility['after'],
                    expected_after=allowed, passed=True, verifier_runs=0))
    with (out/'results.csv').open('w') as h:
        d = csv.DictWriter(h, list(results[0]), lineterminator='\n'); d.writeheader(); d.writerows(results)
    effects = []
    if a.reader:
        folder = out/'effects'; folder.mkdir(exist_ok=True)
        changed = SOURCE.replace('void child(struct envelope *p){p->member.value=1;}',
                                 'void child(struct envelope *p){p->member.other=1;}')
        assert changed != SOURCE
        models = {}
        for arm, text in [('old', SOURCE), ('new', changed)]:
            prefix = folder/arm; prefix.with_suffix('.c').write_text(text)
            run(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes',
                 '-emit-llvm', '-c', prefix.with_suffix('.c'), '-o', prefix.with_suffix('.frontend.bc')])
            run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', prefix.with_suffix('.frontend.bc'),
                 '-o', prefix.with_suffix('.bc')])
            model = prefix.with_suffix('.model.json')
            run([a.reader.resolve(), '--input', prefix.with_suffix('.bc'), '--function', 'child',
                 '--shared-state', '--differential', '--output', model])
            models[arm] = json.loads(model.read_text())
        run([a.after.resolve(), '--input', folder/'old.bc', '--btf', out/'types.o',
             '--table', folder/'old.scalar.tsv', '--report', folder/'old.sites.tsv',
             '--load-table', folder/'old.fields.tsv', '--write-types', folder/'old.types.tsv'])
        types = csv.DictReader((folder/'old.types.tsv').open(), delimiter='\t')
        leaf = next(r['btf_id'] for r in types if r['type'] == 'leaf')
        request = folder/'request.tsv'
        request.write_text(f'function\tbtf_id\toffset\tsize\nchild\t{leaf}\t8\t8\n')
        policy = json.loads(run([a.authority.resolve(), folder/'old.types.tsv',
            folder/'old.fields.tsv', request, folder/'supplemented.tsv', folder/'tiers.csv']))
        assert policy['eligible_requests'] == 1 and policy['added_rows'] == 1
        for case, arm in [('same_source', 'old'), ('new_child_field', 'new')]:
            payload = json.dumps(dict(old=models['old'], new=models[arm]))
            result = subprocess.run([str(a.checker.resolve())], input=payload, capture_output=True, text=True)
            commands.append(dict(argv=result.args, rc=result.returncode, stdin=payload,
                                 stdout=result.stdout, stderr=result.stderr))
            (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
            result.check_returncode(); decision = json.loads(result.stdout)
            assert decision['checkable'] and decision['allowed'] == (arm == 'old'), decision
            effects.append(dict(case=case, source_child_F_eligible=True, F_added_rows=1,
                effects_allowed=decision['allowed'], reason=decision['reason'], passed=True, verifier_runs=0))
        with (out/'effects-results.csv').open('w') as h:
            d = csv.DictWriter(h, list(effects[0]), lineterminator='\n'); d.writeheader(); d.writerows(effects)
    print(json.dumps(dict(controls=len(results), effects_controls=len(effects), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()

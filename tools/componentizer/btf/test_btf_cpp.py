#!/usr/bin/env python3
"""Run compiled BTF/version and field-owner tools on real Clang BTF fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import csv
import sys
from tools import toolchain
from tools.componentizer.btf.btf_report import read_btf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('tools', type=Path, nargs='?')
    parser.add_argument('--compiled', type=Path)
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--source-root', type=Path)
    parser.add_argument('--native-before', type=Path)
    parser.add_argument('--native-after', type=Path)
    parser.add_argument('--results', type=Path)
    args = parser.parse_args()
    tools = args.tools.resolve() if args.tools else toolchain.path('btf-versions').parent
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        source = '''
struct sample {
 union { unsigned value; unsigned alias; };
 unsigned words[2];
 struct sample *next;
 ADDED
};
typedef struct { unsigned long token; } wrapped;
struct bits { unsigned asid:16; unsigned need_flush:1; };
struct sample object;
wrapped wrapper;
struct bits flags;
int access(struct sample *p) { return p->value; }
'''
        outputs = []
        for label, added in [('old', ''), ('new', 'unsigned epoch;')]:
            c = work / (label + '.c')
            c.write_text(source.replace('ADDED', added))
            obj = work / (label + '.o')
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c,
                            '-o', obj], check=True)
            out = work / (label + '.json')
            subprocess.run([tools/'btf-versions', '--btf', obj, '--elf', obj,
                            '--out', out], check=True, stdout=subprocess.DEVNULL)
            outputs.append(json.loads(out.read_text()))
            # Consumers need a JSON-only stdout stream, with diagnostics separate.
            assert read_btf(obj, elf=obj, tool=tools/'btf-versions') == outputs[-1]
        old, new = (item['type_versions'] for item in outputs)
        def source_identity(path):
            return json.loads(subprocess.check_output([tools/'btf-versions', '--btf', path,
                '--elf', path, '--source-cache', '--out', '-'], text=True))
        original_identity = source_identity(work/'old.o')
        assert original_identity != source_identity(work/'new.o')
        changed = work/'changed.c'
        changed.write_text(source.replace('ADDED', '').replace('return p->value;', 'return p->value + 1;'))
        subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', changed,
                        '-o', work/'changed.o'], check=True)
        assert original_identity == source_identity(work/'changed.o')
        # A pointee's layout is in the unit closure even though its pointer
        # shape is nominal. A local variable named after an unrelated record
        # does not reference that BTF type or invalidate this unit.
        from tools.eval.whole_image.source_cache import SourceCache
        from tools.eval.whole_image.cache import Cache
        cache = object.__new__(SourceCache)
        Cache.__init__(cache, work/'cache', work/'receipts')
        cache.btf_reader = tools/'btf-versions'
        try:
            identities = {}
            for label, body in [('used', 'int probe(struct sample *p) { return p->value; }'),
                                ('unrelated', 'int probe(struct bits *p) { int sample = p->asid; asm volatile("" : "+r"(sample)); return sample; }')]:
                unit = work/(label+'.bc')
                c = work/(label+'.c')
                c.write_text(source.replace('ADDED', '').split('struct sample object;')[0]+body)
                subprocess.run(['clang', '-g', '-O2', '-emit-llvm', '-c', c, '-o', unit], check=True)
                identity = cache.blob_file(unit)
                for native in ('old', 'new'):
                    cache.native = work/(native+'.o')
                    cache.native_projection = None
                    cache.native_keys = {}
                    identities[label, native] = cache.native_identity(identity)
            assert identities['used', 'old'] != identities['used', 'new']
            assert identities['unrelated', 'old'] == identities['unrelated', 'new']
        finally:
            cache.close()
        assert old['sample'][0]['version'] != new['sample'][0]['version']
        assert old['wrapped'] == new['wrapped']
        assert old['bits'][0]['fields'][0][3] == 16
        assert old['bits'][0]['fields'][1][3] == 1
        assert outputs[0]['functions']['access'][0]['type_versions']['sample'] == old['sample'][0]['version']
        tagged = []
        for tag in ('user', 'rcu'):
            c, obj = work/(tag+'.c'), work/(tag+'.o')
            c.write_text('struct tagged { unsigned long __attribute__((btf_type_tag("'+tag+'"))) *value; };\n'
                         'struct tagged object;\n'
                         'int access(unsigned long __attribute__((btf_type_tag("'+tag+'"))) *p) { return p != 0; }\n')
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c, '-o', obj], check=True)
            tagged.append(read_btf(obj, elf=obj, tool=tools/'btf-versions'))
        assert tagged[0]['type_versions']['tagged'][0]['version'] != tagged[1]['type_versions']['tagged'][0]['version']
        for tag, report in zip(('user', 'rcu'), tagged):
            assert 'type_tag '+tag+'(' in report['type_versions']['tagged'][0]['fields'][0][1]
            assert 'type_tag '+tag+'(' in report['functions']['access'][0]['canonical_prototype']
        # Real Clang BTF emits FWD for a pointer target when its complete
        # definition is absent. The containing layout must retain the same
        # nominal pointer contract, without confusing struct and union tags.
        nominal = {}
        for label, declaration, kind, tag in [
            ('forward', 'struct target;', 'struct', ''),
            ('complete', 'struct target { unsigned value; };', 'struct', ''),
            ('changed', 'struct target { unsigned long values[3]; };', 'struct', ''),
            ('union', 'union target;', 'union', ''),
            ('tagged', 'struct target;', 'struct', '__attribute__((btf_type_tag("rcu")))'),
        ]:
            c, obj = work/(label+'.c'), work/(label+'.o')
            c.write_text(declaration+'\nstruct holder { '+kind+' target '+tag+' *next; };\n'
                         'struct holder object;\n'+
                         ('struct target backing;\n' if label in ('complete', 'changed') else ''))
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c, '-o', obj], check=True)
            report = read_btf(obj, elf=obj, tool=tools/'btf-versions')
            nominal[label] = report['type_versions']['holder'][0]['version']
            if label == 'forward':
                assert 'target' not in report['type_versions']
            elif label in ('complete', 'changed'):
                assert report['type_versions']['target'][0]['size'] == (4 if label == 'complete' else 24)
        assert nominal['forward'] == nominal['complete'] == nominal['changed']
        assert nominal['union'] != nominal['forward'] != nominal['tagged']
    print('Compiled BTF: bit widths, add-field versions, anonymous typedefs, interfaces: OK')

    if args.compiled:
        qualify_cache(args)


def qualify_cache(args):
    """Read the campaign's completed units, migrate and compare actual bytes."""
    from tools.eval.whole_image.source_cache import SourceCache
    sys.path.insert(0, str(toolchain.ROOT/'tools/eval/whole_image'))
    import run as runner
    from compile_results import CompileResults
    work = args.results.resolve()
    work.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in (args.compiled/'compilation.partial.jsonl').read_text().splitlines()]
    available = [row for row in rows if row['stage']=='compiled' and
                 (args.compiled/row['id']/'source.bc').is_file() and
                 (args.compiled/row['id']/'program.o').is_file()]
    # Sample completed outputs across the extraction range, without touching
    # the live producer or extracting/compiling another Source.
    selected = available[::max(1,len(available)//8)][:8]
    assert selected, 'campaign has no completed sample yet'
    reports = []
    caches = [SourceCache(work/label, args.source_root or toolchain.ROOT, compiler=args.compiler, native=native)
              for label,native in [('before',args.native_before),('after',args.native_after)]]
    runner.BPF_CPU = 'v4'
    runner.FROZEN_STAGES = None
    try:
        outcomes = []
        for label, cache, native in zip(('before','after'),caches,(args.native_before,args.native_after)):
            image = work/label/'native-image'; image.mkdir(parents=True,exist_ok=True)
            (image/'vmlinux').unlink(missing_ok=True)
            (image/'vmlinux').symlink_to(native.resolve())
            runner.KERNEL_BUILD = image
            runner.CACHE = cache
            outcomes.append(CompileResults(runner,args.compiler,identify=cache.identify,
                checkpoint=runner.stages(args.compiler,None,None)[-1][0]))
        for row in selected:
            source = args.compiled/row['id']
            identity = caches[1].blob_file(source/'source.bc')
            from tools.eval.whole_image.cache import key
            legacy = key(dict(kind='function-compilation',input=identity,
                              pipeline=outcomes[1].legacy_prefixes[-2]))
            (work/'prefixes.json').write_text(json.dumps(dict(function=row['function'],
                expected_legacy=row['lowering_cache_key'],actual_legacy=legacy,
                source_root=str(args.source_root or toolchain.ROOT)),indent=2)+'\n')
            projected = [cache.native_identity(identity) for cache in caches]
            restored = work/'restored'/row['id']
            outputs = dict(object=restored/'program.o',unit=restored/'lowered.bc')
            saved = outcomes[1].restore(identity,row['id'],row['function'],work/'after',
                raw_outputs=outputs,logdir=restored/'logs')
            assert saved is not None and saved['compiled'], row
            for name in ('program.o','lowered.bc'):
                assert (source/name).read_bytes() == (restored/name).read_bytes(), (row['function'],name)
            if projected[0] == projected[1]:
                before = work/'before-restored'/row['id']
                assert outcomes[0].restore(identity,row['id'],row['function'],work/'before',
                    raw_outputs=dict(object=before/'program.o',unit=before/'lowered.bc'),
                    logdir=before/'logs') is not None
                assert (before/'program.o').read_bytes() == (source/'program.o').read_bytes()
                assert (before/'lowered.bc').read_bytes() == (source/'lowered.bc').read_bytes()
            else:
                assert outcomes[0].identity(identity,outcomes[0].prefixes[-1]) != outcomes[1].identity(identity,outcomes[1].prefixes[-1])
            reports.append(dict(function=row['function'],id=row['id'],
                closure_unchanged=projected[0]==projected[1],bytes_equal=True,
                reused=saved['compilation_cache_key']))
        (work/'samples.json').write_text(json.dumps(reports,indent=2)+'\n')
        print(json.dumps(dict(source_samples=reports)))
    finally:
        for cache in caches:cache.close()
        runner.CACHE = None


if __name__ == '__main__':
    main()

"""Compare complete upstream translation units with the shared effects checker.

These are host source-compatibility controls, not verifier or execution claims.
Use pinned commits; retain the parent, full source, IR, failures and verdicts.
"""
import argparse
import csv
import gzip
from functools import partial
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import os
import re
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.tools.componentizer.effects.contract import compare as compare_contract


def inventory_source(request):
    """Read pinned source in memory through the producer's existing scanner."""
    from importlib import import_module
    scan = import_module('experiments.usecases.component-composition.alternate').scan
    repo, revision, path, kernel, queries = request
    result = dict(repo=repo, revision=revision, path=path, functions=[], features=[], error='')
    try:
        if repo == 'local':
            environment = dict(os.environ, GIT_NO_LAZY_FETCH='1')
            text = subprocess.check_output(['git','-C',kernel,'show',revision+':'+path],
                env=environment,stderr=subprocess.PIPE,text=True)
        else:
            url='https://raw.githubusercontent.com/'+repo+'/'+revision+'/'+path
            with urllib.request.urlopen(url,timeout=30) as response:
                text=response.read().decode()
        result['bytes']=len(text.encode())
        result['functions']=[dict(name=name,first=text.count('\n',0,begin)+1,
            last=text.count('\n',0,end)+1) for name,begin,end in scan(text)]
        lines=text.splitlines()
        for name,needle in queries:
            matches=[dict(line=index+1,text=line.strip()) for index,line in enumerate(lines) if needle in line]
            result['features'].append(dict(name=name,present=bool(matches),matches=matches[:8]))
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        result['error']=str(error)
        result['features']=[dict(name=name,present=None,matches=[])for name,_ in queries]
    return result


def changed_lines(patch):
    """Exact added/deleted coordinates of a retained unified diff."""
    result={'old':set(),'new':set()};old=new=0
    for line in patch.splitlines():
        header=re.match(r'^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@',line)
        if header:old,new=map(int,header.groups());continue
        if line.startswith('\\'):continue
        if line.startswith('-'):result['old'].add(old);old+=1
        elif line.startswith('+'):result['new'].add(new);new+=1
        elif line.startswith(' '):old+=1;new+=1
    return result


def inventory_main(argv):
    """Host-only series/function inventory; no compiler or effect verdict."""
    parser=argparse.ArgumentParser(description=inventory_main.__doc__)
    parser.add_argument('--inventory',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--kernel',type=Path,default=ROOT/'kernel')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--collect-only',action='store_true',help='reuse retained spans and feature observations, without fetching source again')
    parser.add_argument('--observations',type=Path,help='retained source observations for a new collection output')
    args=parser.parse_args(argv);config=json.loads(args.inventory.read_text())
    records=[json.loads(path.read_text()) for path in sorted(args.inventory.parent.glob(config['commits']))]
    requests={};files={}
    for commit in records:
        for item in commit.get('files',[]):
            path=item['filename']
            if not path.endswith(('.c','.h')):continue
            for version,revision in [('old',commit['parents'][0]['sha']),('new',commit['sha'])]:
                source=item.get('previous_filename',path) if version=='old' else path
                if (version=='old' and item['status']=='added') or (version=='new' and item['status']=='removed'):continue
                key=(config['repository'],revision,source)
                requests[key]=(*key,str(args.kernel.resolve()),[])
                files[commit['sha'],path,version]=key
    for version in config.get('versions',[]):
        for path in config['paths']:
            key=(version['repo'],version['ref'],path)
            requests[key]=(*key,str(args.kernel.resolve()),[(q['name'],q['needle'])for q in config['queries'] if q['path']==path])
    if args.dry_run:
        print(json.dumps(dict(commits=len(records),source_reads=len(requests),compile=False,guest=False,
            source_storage='memory only; no second source tree')));return
    args.out.mkdir(parents=True,exist_ok=True)
    if args.collect_only:
        results=json.loads((args.observations or args.out/'source-observations.json').read_text())
    else:
        with ProcessPoolExecutor(max_workers=os.cpu_count() or 1)as pool:
            results=list(pool.map(inventory_source,requests.values()))
    indexed={(r['repo'],r['revision'],r['path']):r for r in results}
    rows=[]
    for commit in records:
        for item in commit.get('files',[]):
            path=item['filename'];patch=item.get('patch');changed=changed_lines(patch or '')
            found={};unmapped=0;errors=[]
            for version in ('old','new'):
                record=indexed.get(files.get((commit['sha'],path,version)))
                if record is None:
                    if changed[version]:errors.append(version+': no C/header source observation')
                    continue
                if record['error']:errors.append(version+': '+record['error'])
                mapped=set()
                for function in record['functions']:
                    inside={line for line in changed[version] if function['first']<=line<=function['last']}
                    if inside:
                        found.setdefault(function['name'],set()).add(version);mapped.update(inside)
                unmapped+=len(changed[version]-mapped)
            component=config.get('components',{}).get(path,'/'.join(path.split('/')[:2]))
            for function,versions in sorted(found.items()):
                rows.append(dict(commit=commit['sha'],subject=commit['commit']['message'].splitlines()[0],
                    path=path,component=component,function=function,coordinates=';'.join(sorted(versions)),
                    kind='function',unmapped_lines=unmapped,error='; '.join(errors)))
            if not found or unmapped or not patch:
                rows.append(dict(commit=commit['sha'],subject=commit['commit']['message'].splitlines()[0],
                    path=path,component=component,function='',coordinates='',kind='file_scope_or_unresolved',
                    unmapped_lines=unmapped,error='; '.join(errors) if patch else 'patch absent from upstream API capture'))
    # Macro-generated wrappers are named by the retained patch itself. Keep
    # them distinct from parsed C definitions and from operation-table fields.
    for commit in records:
        for item in commit.get('files',[]):
            if not item['filename'].endswith('.c'):continue
            for macro in config.get('macro_functions',[]):
                names=re.findall(r'^\+\s*'+re.escape(macro['macro'])+r'\(\s*(\w+)\s*\)',item.get('patch',''),re.M)
                for name in names:
                    rows.append(dict(commit=commit['sha'],subject=commit['commit']['message'].splitlines()[0],
                        path=item['filename'],component=config.get('components',{}).get(item['filename'],'/'.join(item['filename'].split('/')[:2])),
                        function=name+macro['suffix'],coordinates='new macro invocation',kind='macro_generated_function',unmapped_lines=0,error=''))
    membership={}
    for path in config.get('producer_entries',[]):
        source=Path(path)
        with (gzip.open(source,'rt') if source.suffix=='.gz' else source.open()) as stream:
            entries=json.load(stream)
        for entry in entries:
            for name in entry.get('members',[]):
                membership.setdefault(name,set()).add(entry.get('component_id')or entry['target'])
    fields=['commit','subject','path','component','function','coordinates','kind','unmapped_lines','error']
    with (args.out/'functions.csv').open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    names=sorted({(r['component'],r['path'],r['function'])for r in rows if r['function']})
    with (args.out/'component-membership.csv').open('w',newline='')as stream:
        member_column=config.get('membership_column','retained_ext4_component_ids')
        writer=csv.DictWriter(stream,['component','path','function',member_column,'basis'],lineterminator='\n');writer.writeheader()
        for component,path,name in names:
            writer.writerow(dict(component=component,path=path,function=name,
                **{member_column:';'.join(sorted(membership.get(name,())))},
                basis='exact spelling in producer declared members; source-file identity unrecorded, not a physical-copy census'if name in membership else config.get('missing_membership_reason','no member in supplied ext4 package; global VFS/dcache producer catalog not yet restored')))
    features=[]
    for version in config.get('versions',[]):
        for path in config['paths']:
            record=indexed[version['repo'],version['ref'],path]
            for query in record['features']:
                features.append(dict(version=version['name'],path=path,feature=query['name'],
                    present=query['present'],matches=query['matches'],error=record['error']))
    (args.out/'features.json').write_text(json.dumps(features,indent=2)+'\n')
    (args.out/'source-observations.json').write_text(json.dumps(results,indent=2)+'\n')
    summary=dict(commits=len(records),source_reads=len(requests),source_errors=sum(bool(r['error'])for r in results),
        function_rows=sum(r['kind']=='function'for r in rows),unresolved_or_file_rows=sum(r['kind']=='file_scope_or_unresolved'for r in rows),
        macro_function_rows=sum(r['kind']=='macro_generated_function'for r in rows),
        compile=False,guest=False,source_storage='Only spans/selected evidence lines retained; source bytes parsed in memory',
        limits='Existing producer lexical function scanner, not a complete C AST; file-scope/header changes and unreadable sources stay explicit')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))


def main(argv=None):
    argv=sys.argv[1:] if argv is None else argv
    if '--inventory' in argv:return inventory_main(argv)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'reader', 'host', 'source-command', 'kernel-build', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--cache-root', type=Path)
    args = parser.parse_args(argv)
    compare = partial(compare_contract, cache_root=args.cache_root)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text())
    (out / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    command = json.loads(args.source_command.read_text())
    (out / 'kernel-source-command.json').write_text(json.dumps(command) + '\n')
    commands, rows = [], []

    def run(label, argv, data=None, cwd=ROOT, expected=0):
        argv = list(map(str, argv))
        p = subprocess.run(argv, input=data, cwd=cwd, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, cwd=str(cwd), rc=p.returncode,
                             stdout=p.stdout, stderr=p.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert p.returncode == expected, (label, p.returncode, p.stderr)
        return p.stdout

    def fetched(url, path):
        # A retained source also supports an offline readback of the same run.
        if not path.exists():
            with urllib.request.urlopen(url, timeout=30) as response:
                path.write_bytes(response.read())
        return path.read_bytes()

    for index, pair in enumerate(config['pairs']):
        prefix = str(index) + '-' + pair['commit'][:12]
        metadata = json.loads(fetched('https://api.github.com/repos/torvalds/linux/commits/' + pair['commit'],
                                      out / (prefix + '-commit.json')))
        revisions = dict(old=metadata['parents'][0]['sha'], new=metadata['sha'])
        effects, baseline = {}, {}
        inputs = {}
        for version, revision in revisions.items():
            stem = prefix + '-' + version
            source, raw, bitcode = [out / (stem + suffix) for suffix in ['.c', '-raw.bc', '.bc']]
            fetched('https://raw.githubusercontent.com/torvalds/linux/' + revision + '/' + pair['path'], source)
            run(stem + '-compile', ['clang-18', *command, '-O1', '-g', '-fno-discard-value-names',
                '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', raw], cwd=args.kernel_build.resolve())
            run(stem + '-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', raw, '-o', bitcode])
            inputs[version] = bitcode
            for reader_name, reader in [('candidate', args.reader), *([('baseline', args.baseline)] if args.baseline else [])]:
                path = out / (stem + '-' + reader_name + '.json')
                run(stem + '-' + reader_name, [reader.resolve(), '--input', bitcode, '--function', pair['function'],
                    '--shared-state', '--linux-primitives', '--output', path])
                (effects if reader_name == 'candidate' else baseline)[version] = json.loads(path.read_text())
        verdict = compare(effects['old'], effects['new'], pair.get('extensions'))
        host = json.loads(run(prefix + '-host', [args.host.resolve()],
                              json.dumps(dict(old=effects['old'], new=effects['new'], extensions=pair.get('extensions')))))
        expected = bool(pair['expected'])
        assert verdict['allowed'] == host['allowed'] == expected, (prefix, verdict, host)
        if 'expected_complete' in pair:
            assert all(effect['complete'] == pair['expected_complete'] for effect in effects.values()), (prefix, effects)
        if 'expected_reason' in pair:
            assert verdict['reason'] == pair['expected_reason'], (prefix, verdict)
        # An actual effect difference must be distinguished from an unknown
        # analysis that refuses even its own input. Exercise the same host
        # linker on both self comparisons, not just the before/after pair.
        self_allowed = {}
        for version, effect in effects.items():
            own = compare(effect, effect)
            actual = json.loads(run(prefix + '-' + version + '-self-host', [args.host.resolve()],
                                     json.dumps(dict(old=effect, new=effect))))
            assert own['allowed'] == actual['allowed'] == effect['complete'], (prefix, version, own, actual)
            self_allowed[version] = int(own['allowed'])
        baseline_verdict = compare(baseline['old'], baseline['new']) if baseline else None
        if baseline_verdict is not None and 'baseline_expected' in pair:
            assert baseline_verdict['allowed'] == bool(pair['baseline_expected']), baseline_verdict
        (out / (prefix + '-comparison.json')).write_text(json.dumps(dict(tool=verdict, host=host,
            baseline=baseline_verdict, self_allowed=self_allowed), indent=2))
        # The same real pair goes through RT's public batch preflight as well.
        runtime_out = out / (prefix + '-runtime')
        runtime_command = [sys.executable, ROOT / 'tools/rt.py', 'compatibility',
            '--old', inputs['old'], '--new', inputs['new'], '--reader', args.reader.resolve(),
            '--shared-state', '--linux-primitives', '--function', pair['function'], '--out', runtime_out]
        if pair.get('extensions') is not None:
            declaration = out / (prefix + '-extensions.json')
            declaration.write_text(json.dumps({pair['function']: pair['extensions']}))
            runtime_command += ['--extensions', declaration]
        run(prefix + '-runtime', runtime_command, expected=0 if expected else 1)
        receipt = json.loads((runtime_out / 'comparison.json').read_text())
        assert receipt['allowed'] == expected
        rows.append(dict(case=prefix, expected=int(expected), tool=int(verdict['allowed']), host=int(host['allowed']),
            checked_write_ranges=verdict.get('checked_write_ranges', 0), extension_used=int(verdict.get('extension_used', False)),
            compared=host['compared'], kvm_runs=0, commit=metadata['sha'], source_function=pair['function'],
            baseline_allowed='' if baseline_verdict is None else int(baseline_verdict['allowed']),
            old_complete=int(effects['old']['complete']), new_complete=int(effects['new']['complete']),
            self_old=self_allowed['old'], self_new=self_allowed['new'], reason=verdict['reason']))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(history_pairs=len(rows), accepted=sum(row['tool'] for row in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Collect a recorded write-closure pilot and replay its C++ source extraction.

Report orchestration only: no parsing or generation of source, IR or ELF.
"""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
from canonical import digest, selection

ROOT=Path(__file__).resolve().parents[2]


def replace_values(argv, replacements):
    result=list(argv)
    for option,value in replacements.items():
        index=result.index(option)
        result[index+1]=str(value)
    return result


def data_replay(commands,canonical_ir):
    """Recorded tool/CLI selections only; never inspect source or IR text."""
    sources=[r['argv'] for r in commands if r['label']=='source-data']
    extracts=[r['argv'] for r in commands if r['label']=='extract-data']
    if not sources and not extracts:return None
    if len(sources)!=1 or len(extracts)!=1:
        raise ValueError('one source-data and extract-data pair required')
    source,extract=sources[0],extracts[0]
    if (source[source.index('--input')+1]!=canonical_ir or
        extract[0]!='llvm-extract-18' or extract[-2]!='-o' or
        extract[-3]!=source[source.index('--out')+1]):
        raise ValueError('data extraction does not follow the canonical C++ selection')
    members=[v[len('--func='):] for v in extract if v.startswith('--func=')]
    if not members or len(set(members))!=len(members):
        raise ValueError('data extraction requires unique selected source bodies')
    return source,extract,members


def lifting_replay(commands,source_input,contract_input):
    """Follow the producer's actual two-pass IR chain, not an inferred lowering."""
    chosen={label:[r['argv'] for r in commands if r['label']==label]
            for label in ('build-sections','build-x86','sections','lift')}
    if any(len(rows)!=1 for rows in chosen.values()):
        raise ValueError('one recorded section/instruction pass chain required')
    chosen={label:rows[0] for label,rows in chosen.items()}
    section,lift=chosen['sections'],chosen['lift']
    if (section[0]!='opt-18' or lift[0]!='opt-18' or
        section[-3]!=source_input or lift[-3]!=section[-1] or
        lift[-1]!=contract_input or section[-2]!='-o' or lift[-2]!='-o'):
        raise ValueError('recorded lowering does not feed the write analysis')
    for label,invocation in [('build-sections',section),('build-x86',lift)]:
        output=chosen[label][chosen[label].index('-o')+1]
        if '-load-pass-plugin='+output not in invocation:
            raise ValueError('recorded lowering uses a different pass build')
    return chosen


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--prefix',default='final-artifact')
    p.add_argument('--producer-build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fixture-case-group',action='append')
    p.add_argument('--tested-function',action='append',
                   help='Actual source export called by the fixture; helpers remain closure members')
    p.add_argument('--source-only-replay',action='store_true',
                   help='Replay source/write/BTF declarations when producer intermediate IR was deleted; no intermediate-lowering equality claim')
    p.add_argument('--replay-lifting',action='store_true',
                   help='Build and replay the recorded C++ section and instruction passes before write analysis')
    p.add_argument('--build',type=Path,default=ROOT/'.build/m2-idiom-census')
    args=p.parse_args(); raw=args.out.resolve(); raw.mkdir(parents=True,exist_ok=True)
    build=args.build.resolve(); build.mkdir(parents=True,exist_ok=True)
    manifest,_=selection()
    for key in ['ir','btf','image','config']:
        if digest(Path(manifest[key]))!=manifest[key+'_sha256']:
            raise ValueError('saved canonical input changed: '+key)
    with tarfile.open(args.archive) as archive:
        for name in ['commands.json','identities.json','summary.json','native-kvm.log','bpf-kvm.log',
                     'compiler.log','kernel-pin.log','writes.tsv']:
            member=next(m for m in archive.getmembers() if m.name.endswith('/'+args.prefix+'/'+name) or m.name==args.prefix+'/'+name)
            (raw/name).write_bytes(archive.extractfile(member).read())
    recorded=json.loads((raw/'commands.json').read_text())
    identities=json.loads((raw/'identities.json').read_text())
    for key in ['ir','btf','image','config']:
        if identities.get(manifest[key])!=manifest[key+'_sha256']:
            raise ValueError('producer source identity differs: '+key)
    producer=args.producer_build.resolve()
    for name in ['closure.o','final.bc','types.h']:
        if digest(producer/name)!=identities[str(producer/name)]:
            raise ValueError('producer final artifact changed: '+name)
    for name in ['closure.o','final.bc','types.h','source.bc']+([] if args.source_only_replay else ['closure.bc']):
        shutil.copyfile(producer/name,raw/name)
    source=ROOT/'tools/componentizer/idioms/write_contract.cpp'
    if digest(source)!=identities[str(source)]:
        raise ValueError('recorded C++ write analysis changed before replay')
    shutil.copyfile(source,raw/source.name)
    # Keep recorded local compiler headers beside the source snapshot. The
    # aggregate-return rule now depends on one; compiling a lone .cpp would
    # either fail or replay a different rule from the recorded object.
    for recorded_path,expected in identities.items():
        dependency=Path(recorded_path)
        if dependency.parent==source.parent and dependency.suffix=='.h':
            if digest(dependency)!=expected:
                raise ValueError('recorded C++ header changed before replay: '+str(dependency))
            shutil.copyfile(dependency,raw/dependency.name)
    (raw/'input-identities.json').write_text(json.dumps(identities,indent=2)+'\n')
    commands=[]
    def run(label,argv,output=None,**kwargs):
        argv=list(map(str,argv)); commands.append({'label':label,'argv':argv})
        (raw/'replay-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (raw/(label+'.log')).open('w') as log:
            if output:
                with Path(output).open('w') as out:
                    subprocess.run(argv,stdout=out,stderr=log,check=True,**kwargs)
            else: subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True,**kwargs)
    compiler=next(r['argv'] for r in recorded if r['label']=='build-contract')
    compiler=[str(raw/source.name) if v==str(source) else v for v in compiler]
    tool=build/'write-contract-recheck'
    run('build-recheck',replace_values(compiler,{'-o':tool}))
    extract=next(r['argv'] for r in recorded if r['label']=='extract')
    if extract[-3]!=manifest['ir'] or extract[-2]!='-o':
        raise ValueError('unexpected recorded original-module extraction')
    run('source-extract-recheck',replace_values(extract,{'-o':raw/'replayed-source.bc'}))
    data=data_replay(recorded,manifest['ir'])
    if data:
        source_data,extract_data,members=data
        producer_tool=Path(source_data[0])
        if digest(producer_tool)!=identities[str(producer_tool)]:
            raise ValueError('recorded C++ data selector changed before replay')
        selector=build/'component-link-recheck';shutil.copyfile(producer_tool,selector)
        selector.chmod(producer_tool.stat().st_mode)
        member_file=raw/'members.txt';member_file.write_text('\n'.join(members)+'\n')
        source_data[0]=str(selector)
        run('source-data-recheck',replace_values(source_data,{'--members':member_file,
            '--out':raw/'replayed-source-data.bc','--graph':raw/'replayed-data-calls.tsv'}))
        extract_data[-3]=str(raw/'replayed-source-data.bc')
        run('extract-data-recheck',replace_values(extract_data,{'-o':raw/'replayed-source.bc'}))
        # Byte equality below covers the retained initializer definitions too.
        (raw/'replayed-source-data.bc').unlink()
    contract=next(r['argv'] for r in recorded if r['label']=='write-contract')
    contract_input=raw/'replayed-source.bc'
    if args.replay_lifting:
        chain=lifting_replay(recorded,str(producer/'source.bc'),
                             contract[contract.index('--input')+1])
        for label,leaf in [('build-sections','sections'),('build-x86','x86')]:
            argv=list(chain[label])
            inputs=[Path(v) for v in argv if v.endswith('.cpp')]
            if len(inputs)!=1:raise ValueError('one recorded C++ pass source required')
            original=inputs[0]
            if digest(original)!=identities[str(original)]:
                raise ValueError('recorded lowering source changed: '+str(original))
            snapshot=raw/'lowering-sources'/leaf;snapshot.mkdir(parents=True,exist_ok=True)
            for path,expected in identities.items():
                dependency=Path(path)
                if dependency==original or (dependency.parent==original.parent and dependency.suffix=='.h'):
                    if digest(dependency)!=expected:
                        raise ValueError('recorded lowering dependency changed: '+path)
                    shutil.copyfile(dependency,snapshot/dependency.name)
            # Older producer reports did not hash every local pass header.
            # Retain the actual dependencies used now, and mark that historical
            # comparison as unavailable rather than silently omitting them.
            dependencies=[]
            for dependency in sorted(original.parent.glob('*.h')):
                current=digest(dependency);expected=identities.get(str(dependency))
                if expected is not None and current!=expected:
                    raise ValueError('recorded lowering dependency changed: '+str(dependency))
                shutil.copyfile(dependency,snapshot/dependency.name)
                dependencies.append({'path':str(dependency),'replay_sha256':current,
                                     'producer_sha256':expected})
            (snapshot/'header-identities.json').write_text(json.dumps(dependencies,indent=2)+'\n')
            argv=[str(snapshot/original.name) if v==str(original) else v for v in argv]
            run(label+'-recheck',replace_values(argv,{'-o':build/(leaf+'-write-recheck.so')}))
        for label,leaf in [('sections','sections'),('lift','x86')]:
            argv=list(chain[label])
            plugin=next(v for v in argv if v.startswith('-load-pass-plugin='))
            argv=[('-load-pass-plugin='+str(build/(leaf+'-write-recheck.so'))) if v==plugin else v for v in argv]
            argv[-3]=str(contract_input)
            contract_input=raw/('replayed-'+label+'.bc')
            if label=='lift':
                if (producer/'opcodes.tsv').read_bytes():
                    raise ValueError('this replay supports the recorded empty opcode table only')
                table=raw/'empty-opcodes.tsv';table.write_text('')
                run(label+'-recheck',replace_values(argv,{'-o':contract_input}),
                    env=dict(os.environ,P_X86_TABLE=str(table)))
            else:run(label+'-recheck',replace_values(argv,{'-o':contract_input}))
    contract[0]=str(tool)
    run('write-recheck',replace_values(contract,{'--input':contract_input,
        '--out':raw/'replayed-closure.bc','--report':raw/'replayed-writes.tsv',
        '--btf':manifest['btf'],'--header':raw/'replayed-types.h'}))
    comparisons={}
    projections=[('source.bc','replayed-source.bc'),('types.h','replayed-types.h'),
                 ('writes.tsv','replayed-writes.tsv')]
    if not args.source_only_replay:projections.append(('closure.bc','replayed-closure.bc'))
    for name,replayed in projections:
        before=digest(raw/name); after=digest(raw/replayed)
        if before!=after: raise ValueError('original-source replay differs: '+name)
        comparisons[name]=before
        (raw/replayed).unlink()
    if args.source_only_replay:(raw/'replayed-closure.bc').unlink()
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags',
                                             '--libs','core','irreader'],text=True))
    body_source=ROOT/'tools/componentizer/idioms/inlined_bodies.cpp'
    shutil.copyfile(body_source,raw/body_source.name)
    body_tool=build/'inlined-bodies'
    run('build-body-census',['clang++-18','-O2',body_source,*flags,'-o',body_tool])
    for label,input_file in [('source','source.bc'),('final','final.bc')]:
        run(label+'-graph',[body_tool,'--graph',raw/input_file],raw/(label+'-closure.tsv'))
    summary=json.loads((raw/'summary.json').read_text())
    (raw/'producer-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.fixture_case_group: summary['fixture_case_groups']=args.fixture_case_group
    if args.tested_function: summary['tested_functions']=args.tested_function
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    execution=next(r['argv'] for r in recorded if r['label']=='bpf-kvm')
    image=execution[execution.index('-kernel')+1]
    (raw/'test-image-source.json').write_text(json.dumps({'image':image,
        'image_sha256':identities[image], 'source_revision':(raw/'kernel-pin.log').read_text().strip(),
        'verifier_sha256':identities[str(ROOT/'kernel/kernel/bpf/verifier.c')],
        'evidence':str(args.archive)+':'+args.prefix+'/', 'canonical_load_separate':True},indent=2)+'\n')
    (raw/'collection.json').write_text(json.dumps({'producer_archive':str(args.archive),
        'producer_prefix':args.prefix, 'final_artifacts_match_recorded_hashes':True,
        'byte_identical_original_source_replay':comparisons,
        'producer_intermediate_IR_replayed':not args.source_only_replay,
        'recorded_cpp_lifting_replayed':args.replay_lifting,
        'scope':'Selected original source and private fixture only; no caller/subsystem/switching coverage.'},indent=2)+'\n')
    print(json.dumps({'source_replay':comparisons,'functions':summary['functions']}))


if __name__=='__main__': main()

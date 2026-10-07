#!/usr/bin/env python3
"""Collect a recorded write-closure pilot and replay its C++ source extraction.

Report orchestration only: no parsing or generation of source, IR or ELF.
"""
import argparse
import json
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


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--prefix',default='final-artifact')
    p.add_argument('--producer-build',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fixture-case-group',action='append')
    p.add_argument('--source-only-replay',action='store_true',
                   help='Replay source/write/BTF declarations when producer intermediate IR was deleted; no intermediate-lowering equality claim')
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
    def run(label,argv,output=None):
        argv=list(map(str,argv)); commands.append({'label':label,'argv':argv})
        (raw/'replay-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (raw/(label+'.log')).open('w') as log:
            if output:
                with Path(output).open('w') as out:
                    subprocess.run(argv,stdout=out,stderr=log,check=True)
            else: subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True)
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
    contract[0]=str(tool)
    run('write-recheck',replace_values(contract,{'--input':raw/'replayed-source.bc',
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
        'scope':'Selected original source and private fixture only; no caller/subsystem/switching coverage.'},indent=2)+'\n')
    print(json.dumps({'source_replay':comparisons,'functions':summary['functions']}))


if __name__=='__main__': main()

#!/usr/bin/env python3
"""Report nominal local layout users from read-only C++ LLVM/libbpf analysis."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
from canonical import digest,selection
ROOT=Path(__file__).resolve().parents[2]


def join(census,partition):
    previous={r['btf_record']:set(r['readers'])|set(r['writers'])|set(r.get('addresses',[]))
              for r in partition['btf_layout_users']['layouts']}
    locals_by_type=defaultdict(set)
    for function in census['functions']:
        for local in function['locals']:
            if not local['mapped']:continue
            if len(local['matching_btf_records'])!=1:raise ValueError('mapped local must select one BTF record')
            locals_by_type[local['matching_btf_records'][0]].add(function['function'])
    records=partition['btf_embedding_updates']['records']
    if not set(locals_by_type)<={r['btf_record'] for r in records}:
        raise ValueError('local BTF record absent from saved containment graph')
    rows=[]
    for record in records:
        key=record['btf_record'];direct=locals_by_type[key]
        required=set(direct)
        for parent in record['containing_layouts']:required.update(locals_by_type[parent])
        extra=required-set(record['required_known_users'])
        if direct or required:
            rows.append({'btf_record':key,'name':record['name'],
                'local_functions':sorted(direct),
                'additional_direct_functions':sorted(direct-previous.get(key,set())),
                'local_and_containing_functions':sorted(required),
                'additional_required_functions':sorted(extra)})
    return {'aggregate_variables':census['aggregate_variables'],
        'mapped_variables':census['mapped_variables'],
        'unresolved_variables':census['unresolved_variables'],
        'excluded_pointer_variables':census['excluded_pointer_variables'],
        'mapped_function_count':len(set().union(*locals_by_type.values())),
        'direct_local_layouts':sum(bool(r['local_functions']) for r in rows),
        'additional_direct_pairs':sum(len(r['additional_direct_functions']) for r in rows),
        'additional_required_pairs':sum(len(r['additional_required_functions']) for r in rows),
        'additional_required_function_count':len({f for r in rows for f in r['additional_required_functions']}),
        'layouts':rows,
        'scope':'Potential local/containing-layout quiescence obligations beyond prior reads/writes/addresses and containment. Debug locations may be scalarized, fragmented, undef or optimized out. No live storage, complete update set, pointer authority, admission or switching proof.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--access-archive',type=Path,default=ROOT/'results/m2-code-copy-census-20261007.tar.gz')
    p.add_argument('--reuse-census',action='store_true')
    p.add_argument('--publish',action='store_true')
    args=p.parse_args();raw=args.out.resolve();raw.mkdir(parents=True,exist_ok=True)
    manifest,_=selection()
    for key in ('ir','btf'):
        if digest(Path(manifest[key]))!=manifest[key+'_sha256']:raise ValueError('saved canonical input changed: '+key)
    if not args.reuse_census:
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','support'],text=True))
        source=ROOT/'tools/componentizer/idioms/local_layouts.cpp';tool=ROOT/'.build/m2-idiom-census/local-layouts'
        tool.parent.mkdir(parents=True,exist_ok=True)
        commands=[['clang++-18','-O2',*flags,'-std=c++17','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',source,
                   manifest['libbpf_static'],'-lelf','-lz','-lzstd','-o',tool],
                  [tool,manifest['ir'],manifest['btf'],raw/'locals.json']]
        (raw/'commands.json').write_text(json.dumps(commands,default=str,indent=2)+'\n')
        for i,command in enumerate(commands):
            with (raw/f'command-{i}.log').open('w') as log:
                subprocess.run(list(map(str,command)),stdout=log,stderr=subprocess.STDOUT,check=True)
        shutil.copy2(source,raw/source.name)
        (raw/'canonical.json').write_text(json.dumps(manifest,indent=2)+'\n')
    saved=json.loads((raw/'canonical.json').read_text())
    for key in ('ir','btf'):
        if saved[key+'_sha256']!=manifest[key+'_sha256'] or digest(Path(manifest[key]))!=manifest[key+'_sha256']:
            raise ValueError('local census source differs: '+key)
    with tarfile.open(args.access_archive) as archive:
        def get(name):
            candidates=[m for m in archive.getmembers() if m.isfile() and m.name.count('/')==1 and m.name.endswith('/'+name)]
            if len(candidates)!=1:raise ValueError('one saved archive member required: '+name)
            return archive.extractfile(candidates[0]).read()
        access_manifest=json.loads(get('canonical.json'))
        for key in ('ir','btf'):
            if access_manifest[key+'_sha256']!=manifest[key+'_sha256']:raise ValueError('saved access census differs: '+key)
        partition=json.loads(get('partition.json'))
    summary=join(json.loads((raw/'locals.json').read_text()),partition)
    (raw/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (raw/'access-input.json').write_text(json.dumps({'archive':str(args.access_archive),'sha256':digest(args.access_archive)},indent=2)+'\n')
    lines=['# Nominal local aggregates and layout-update obligations','',
      f"Canonical `{manifest['cohort']}` original LLVM18.1.3 IR and saved raw BTF. Read-only analysis; no source admission or switch executed.",'',
      f"**{summary['mapped_variables']:,}/{summary['aggregate_variables']:,} debug aggregate variables match a unique complete BTF record; {summary['unresolved_variables']:,} remain unresolved.** Matches occur in {summary['mapped_function_count']:,} functions and {summary['direct_local_layouts']:,} root layouts. {summary['excluded_pointer_variables']:,} pointer variables are excluded; a pointer declaration alone does not embed the referent.",'',
      f"Joining the prior access and by-value containment census adds {summary['additional_direct_pairs']:,} direct function/layout pairs. Propagating through containing layouts adds {summary['additional_required_pairs']:,} potential type-update pairs across {summary['additional_required_function_count']:,} functions beyond the earlier containment-expanded users. These sets cannot certify a drain or live-object inventory.",'',
      '## Matching and limits','',
      'C++ reads debug declare/value/assignment locations (including inlined variables) inside each containing LLVM function. It matches complete source record tag/name/size, all declared member names/offsets, nested type geometry and integer encoding against BTF; multiple complete matches stay ambiguous. Qualifiers and typedefs are stripped for layout comparison. Pointer members require nominal referent agreement but do not add referent-layout users. Array variables contribute their by-value record element; the element count is not a live-object census. Enum, bitfield, function-pointer and multidimensional-array members are outside this subset. Anonymous root tags, missing/incomplete declarations and unsupported geometry remain unresolved. No folded LLVM record spelling is used.','',
      'Debug value records can describe fragments in registers, undef locations or optimized-out values. A match is a potential compilation/quiescence obligation, not proof of an actual stack allocation, escape, live reference, extent, ownership or liveness. Missing debug locations, erased layout constants, assembly and unrecognized source types remain gaps. An unchanged layout must not be selected merely because these conservative lists contain it. Neither previous nor additional users may be excluded without resolving the real change.','',
      '## Largest additional potential update sets','',
      '| Changed BTF declaration | Direct local functions | Additional functions after containment |',
      '| --- | ---: | ---: |']
    for row in sorted(summary['layouts'],key=lambda r:(-len(r['additional_required_functions']),r['btf_record']))[:20]:
        lines.append(f"| {row['name']} ({row['btf_record']}) | {len(row['local_functions'])} | {len(row['additional_required_functions'])} |")
    lines+=['',f"Raw:`results/{raw.name}.tar.gz` retains all per-function variables, complete matches/unresolved declarations and joined obligations. Prior access/containment:`results/m2-code-copy-census-20261007.tar.gz`. Stock source admissions and complete subsystem/switch counts remain those in [STATUS.md](STATUS.md).",'']
    report='\n'.join(lines);(raw/'LOCAL-LAYOUTS.md').write_text(report)
    if args.publish:Path(__file__).with_name('LOCAL-LAYOUTS.md').write_text(report)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('layouts','scope')}))


if __name__=='__main__':main()

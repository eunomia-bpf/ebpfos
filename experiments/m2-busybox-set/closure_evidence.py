"""Join recorded source/final graphs, verified body records and KVM outcomes.

This is report accounting. It neither generates code nor certifies a lowering.
"""
import argparse
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import tarfile
from canonical import selection


def graph(text):
    rows=list(csv.DictReader(io.StringIO(text),delimiter='\t'))
    definitions={r['caller'] for r in rows if r['kind']=='definition'}
    edges=defaultdict(set)
    for r in rows:
        if r['kind']=='direct': edges[r['caller']].add(r['callee'])
        elif r['kind'] not in ('definition','inline_assembly'):
            raise ValueError('unresolved/unsupported closure graph row: '+str(r))
    if any(c not in definitions for cs in edges.values() for c in cs):
        raise ValueError('graph has an external source dependency')
    return definitions,edges


def reachable(edges,root):
    seen=set(); work=[root]
    while work:
        name=work.pop()
        if name in seen: continue
        seen.add(name); work.extend(edges[name])
    return seen


def cases(text,marker='CASE',base=10):
    result={}
    for line in text.splitlines():
        if line.startswith(marker+' '):
            fields=line.split()
            if len(fields)<4: raise ValueError('incomplete paired case')
            _,function,seed,*values=fields
            key=(int(function),int(seed))
            if key in result: raise ValueError('duplicate native/BPF case '+str(key))
            result[key]=tuple(int(value,base) for value in values)
    return result


def loaded_symbols(final_graph, name_rows, verified_bodies):
    """Join exact C++ final-module symbol/debug names to actual FUNC records.

    LTO symbols can differ from emitted BTF debug names. Never strip a suffix
    or match a whole-image name; this table belongs to the exact loaded IR.
    """
    definitions, _ = graph(final_graph)
    by_name = {}
    symbols = set()
    for row in name_rows:
        symbol, name = row['symbol'], row['btf_name']
        if not symbol or not name or symbol in symbols or name in by_name:
            raise ValueError('missing or ambiguous final-module function name')
        symbols.add(symbol)
        by_name[name] = symbol
    if symbols != definitions:
        raise ValueError('function-name table differs from final-module definitions')
    mapped = {}
    for entry, bodies in verified_bodies.items():
        if entry not in by_name or any(body not in by_name for body in bodies):
            raise ValueError('loaded FUNC name absent from final-module table')
        if len(bodies) != len(set(bodies)):
            raise ValueError('ambiguous duplicate loaded FUNC name')
        mapped[by_name[entry]] = [by_name[body] for body in bodies]
    return mapped


def archived_inputs(path,names,anchor):
    with tarfile.open(path) as archive:
        prefix=next(m.name.rsplit('/',1)[0]+'/' for m in archive.getmembers()
                    if m.name.count('/')==1 and m.name.endswith('/'+anchor))
        return {name:archive.extractfile(prefix+name).read() for name in names}


def join(source_graph,final_graph,verified_bodies,native_log,bpf_log,summary,inlined=(),
         markers=('V_CPUS=4','V_CLOSURE_RC=0'),replayed_source=()):
    # A caller may supply this set only after replaying the original canonical
    # extraction and recorded compiler chain through the exact loaded object.
    # Debug-scope rows alone still cannot qualify an omitted/probe-only root.
    source,source_edges=graph(source_graph)
    final,final_edges=graph(final_graph)
    replayed_source=set(replayed_source)
    if replayed_source and replayed_source!=source:
        raise ValueError('inlining replay omits or adds a source closure body')
    roots=set(summary['functions'])
    tested=summary.get('tested_functions',summary['functions'])
    if not tested or len(set(tested))!=len(tested) or not set(tested)<=roots:
        raise ValueError('invalid tested source roots')
    if not roots or not roots<=source:
        raise ValueError('measured roots absent from source graph')
    if set().union(*(reachable(source_edges,name) for name in tested))!=source:
        raise ValueError('tested roots omit a source closure body')
    if any(summary[key]!=len(roots) for key in ['compiled','admitted','running']):
        raise ValueError('incomplete source selection')
    external=summary.get('external_source_dependencies',summary.get('external_source_implementations'))
    if external is None or external or summary['differences']:
        raise ValueError('external dependency or differential failure')
    for log in [native_log,bpf_log]:
        if any(marker not in log for marker in markers):
            raise ValueError('four-vCPU KVM test did not complete')
    native,bpf=cases(native_log),cases(bpf_log)
    if len(native)!=summary['cases'] or native!=bpf:
        raise ValueError('missing/different paired KVM cases')
    groups=summary.get('fixture_case_groups')
    if groups is not None and (not isinstance(groups,list) or not groups or
            any(not isinstance(g,str) or not g for g in groups) or len(set(groups))!=len(groups)):
        raise ValueError('invalid fixture case groups')
    if {function for function,_ in native}!=set(range(len(groups) if groups is not None else len(tested))):
        raise ValueError('paired inputs omit a measured root')
    native_states,bpf_states=cases(native_log,'STATE',16),cases(bpf_log,'STATE',16)
    if native_states or bpf_states or summary.get('state_rows'):
        width=summary.get('state_words_per_row',0)
        if (not width or summary.get('state_differences')!=0 or native_states!=bpf_states or
            set(native_states)!=set(native) or len(native_states)!=summary.get('state_rows') or
            any(len(row)!=width or any(word<0 or word>=1<<64 for word in row)
                for row in native_states.values())):
            raise ValueError('missing/different full-width paired KVM states')
    accepted=[]
    for entry,verified in verified_bodies.items():
        if entry not in final: raise ValueError('verified entry absent from final graph')
        members=reachable(final_edges,entry)
        present=source & members & set(verified)
        embedded={r['inlined_source'] for r in inlined
                  if r['containing_function'] in members & set(verified)
                  and int(r['instructions'])>0}
        if not roots<=present | (embedded & replayed_source):
            raise ValueError('measured source root absent from verified program')
        present |= source & embedded
        if present!=source or not members<=set(verified):
            raise ValueError('source body absent from verified program (probe-only or omitted dependency)')
        if any(not reachable(source_edges,n)<=present for n in present):
            raise ValueError('source closure omitted')
        # The complete loaded program also proves actual generated helpers.
        # Keep them separate so a probe wrapper cannot become a source body.
        auxiliary = members - source - {entry}
        accepted.append({'compiled_source_functions':sorted(present),
            'admitted_source_functions':sorted(present),
            'compiled_auxiliary_functions':sorted(auxiliary),
            'admitted_auxiliary_functions':sorted(auxiliary),
            'external_native_dependencies':[], 'unresolved_indirect_calls':0,
            'entry':entry,'verified_program_functions':sorted(verified),
            'inlined_source_functions':sorted(source & embedded),
            'scope':summary.get('scope','Caller-checked private fixtures; no claim of general MM lifetime or admission in other caller contexts.'),
            'paired_cases':len(native),
            'tested_source_functions':tested,
            'differences':0})
        if groups is None:
            accepted[-1]['paired_cases_per_function_index']={str(index):sum(function==index for function,_ in native)
                                                             for index in range(len(tested))}
        else:
            # A linked fixture can call several source exports in one case.
            # Keep its input modes distinct from the source-function census;
            # same-program reachability and actual BTF bodies remain required.
            accepted[-1]['fixture_case_groups']=groups
            accepted[-1]['paired_cases_per_fixture_group']={group:sum(index==i for index,_ in native)
                                                            for i,group in enumerate(groups)}
        if native_states:
            accepted[-1].update({'state_rows':len(native_states),'state_words_per_row':width,
                                 'state_differences':0})
    if not accepted: raise ValueError('no verified program recorded')
    return accepted


def source_btf_matches(identities,manifest):
    # A fresh raw-BTF extraction must match that input, even if an ELF also matches.
    if manifest['btf'] in identities:
        if identities[manifest['btf']]!=manifest['btf_sha256']:
            raise ValueError('source evidence does not match canonical raw BTF')
        return True
    return identities.get(manifest['vmlinux'])==manifest['vmlinux_sha256']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    load=p.add_mutually_exclusive_group(required=True)
    load.add_argument('--canonical-load',type=Path)
    load.add_argument('--canonical-load-archive',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--inlined-bodies',type=Path,
                   help='read-only C++ instruction/debug-scope census of the paired final IR')
    p.add_argument('--merge-existing',type=Path,
                   help='retain previous independent component admissions without combining programs')
    p.add_argument('--cpu-marker',default='V_CPUS=4')
    p.add_argument('--completion-marker',default='V_CLOSURE_RC=0')
    p.add_argument('--source-btf-recheck',type=Path,
                   help='replay archived C++ extraction using saved raw BTF when source ELF differs')
    args=p.parse_args(); manifest,_=selection()
    selected=['source-closure.tsv','final-closure.tsv','summary.json','native-kvm.log',
              'bpf-kvm.log','input-identities.json','closure.o','test-image-source.json']
    inputs=archived_inputs(args.archive,selected,'summary.json')
    identities=json.loads(inputs['input-identities.json'])
    for key in ['ir','image','config']:
        if identities[manifest[key]]!=manifest[key+'_sha256']:
            raise ValueError('source evidence does not match canonical '+key)
    source_recheck=None
    if not source_btf_matches(identities,manifest) and not args.source_btf_recheck:
        raise ValueError('source evidence does not match canonical vmlinux; saved-BTF projection recheck required')
    # Honor an explicit replay even when the producer recorded matching raw
    # BTF. Its selected source bodies still need comparison after ELF drift.
    if args.source_btf_recheck:
        from source_btf_recheck import recheck
        projection=archived_inputs(args.archive,
            ['commands.json','closure_tool.cpp','closure.bc','types.h','source-closure.tsv'],'summary.json')
        source_recheck=recheck(manifest,projection,args.source_btf_recheck)
        source_recheck['observed_source_vmlinux_sha256']=identities.get(manifest['vmlinux'])
    names=['canonical.json','closure.o','load-kvm.log','verified-bodies.json']
    loaded=archived_inputs(args.canonical_load_archive,names,'canonical.json') if args.canonical_load_archive else {
        name:(args.canonical_load/name).read_bytes() for name in names}
    load_manifest=json.loads(loaded['canonical.json'])
    if load_manifest['cohort']!=manifest['cohort'] or load_manifest['image_sha256']!=manifest['image_sha256']:
        raise ValueError('admission evidence uses another image')
    if inputs['closure.o']!=loaded['closure.o']:
        raise ValueError('loaded object differs from paired source test')
    load_log=loaded['load-kvm.log'].decode()
    if 'M2_CPUS=4' not in load_log or 'M2_LOAD_RC=0' not in load_log or 'LOAD_COMPLETE' not in load_log:
        raise ValueError('matching-image admission did not finish')
    results=join(inputs['source-closure.tsv'].decode(),inputs['final-closure.tsv'].decode(),
                 json.loads(loaded['verified-bodies.json']),
                 inputs['native-kvm.log'].decode(),inputs['bpf-kvm.log'].decode(),
                 json.loads(inputs['summary.json']),
                 list(csv.DictReader(args.inlined_bodies.read_text().splitlines(),delimiter='\t'))
                 if args.inlined_bodies else [],(args.cpu_marker,args.completion_marker))
    for result in results:
        result.update({'source_evidence':str(args.archive),
            'canonical_admission_evidence':str(args.canonical_load_archive) if args.canonical_load_archive else
                'results/'+args.canonical_load.name+'.tar.gz',
            'execution_verifier':json.loads(inputs['test-image-source.json'])})
        if source_recheck:
            result['source_btf_recheck']=source_recheck
    output={'canonical_cohort':manifest['cohort'],'execution_form':'component_closure','results':results}
    if args.merge_existing:
        previous=json.loads(args.merge_existing.read_text())
        if (previous['canonical_cohort'],previous['execution_form'])!=(manifest['cohort'],'component_closure'):
            raise ValueError('previous measurements use another cohort/form')
        output['results']=previous['results']+results
    args.out.write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps({'source_functions':sorted({n for r in results for n in r['admitted_source_functions']}),
                      'paired_cases':json.loads(inputs['summary.json'])['cases']}))


if __name__=='__main__': main()

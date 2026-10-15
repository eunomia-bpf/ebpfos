#!/usr/bin/env python3
"""Read saved KVM verdicts and a read-only canonical LLVM module census."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
import io
from pathlib import Path
import re

REQUESTED = ['drivers/virtio','drivers/block/virtio_blk.c','drivers/char/mem.c',
 'drivers/tty/serial/8250','fs/ramfs','mm/shmem.c','fs/pipe.c','fs/minix',
 'fs/ext2','drivers/block/loop.c','net/unix']
# These files implement complete pseudo-filesystems rather than shared VFS helpers.
FILESYSTEM_FILES = {'fs/pipe.c','fs/pidfs.c','fs/nsfs.c','fs/anon_inodes.c'}

def path(value):
    return value.split('kernel-src/')[-1]

def group(source):
    parts=source.split('/')
    if source.startswith('fs/'):
        return '/'.join(parts[:2]) if len(parts)>2 else source
    if source.startswith('drivers/'):
        if len(parts)==3 or (parts[:3]==['drivers','tty','serial'] and len(parts)==4): return source
        if parts[1]=='tty' and parts[2]=='serial' and len(parts)>4:
            return '/'.join(parts[:4])
        return '/'.join(parts[:-1])
    if source.startswith('net/') and len(parts)>2: return '/'.join(parts[:2])
    return source

def candidate(module):
    return (module.startswith(('drivers/','net/')) or
            (module.startswith('fs/') and not module.endswith('.c')) or
            module in FILESYSTEM_FILES or module=='mm/shmem.c')

def cause(row):
    if row is None: return 'not measured'
    if row.get('admitted'): return 'admitted'
    if row.get('compilation_attempted') is False: return 'not requested; no own-body verdict'
    if not row.get('compiled'):
        return row.get('compiler_cause') or row.get('failure_cause') or row.get('compiler_stage') or 'compile failure'
    if row.get('own_body_verdict')=='not_checked':
        return 'not checked: '+(row.get('dependency_status') or row.get('verification') or 'no named body check')
    if row.get('failure_cause'): return row['failure_cause']
    text=row.get('verifier_message') or ''
    text=re.sub(r'0x[0-9a-fA-F]+|\b\d+\b|R\d+|r\d+', '#',text)
    return (row.get('verifier_class') or row.get('verification') or 'not admitted')+(': '+text[:100] if text else '')

def admitted(row): return bool(row and row.get('admitted') and not row.get('native_entry'))
def attempted(row): return row is not None and row.get('compilation_attempted') is not False

def table(filename, rows, fields=None):
    if fields is None: fields=list(rows[0]) if rows else ['module']
    with filename.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    if filename.stat().st_size>1_000_000: raise ValueError('CSV exceeds 1 MB: '+str(filename))


def table_parts(directory, prefix, records):
    if not records:return
    fields=list(records[0]);chunks=[];chunk=[];size=0
    for record in records:
        stream=io.StringIO();csv.DictWriter(stream,fieldnames=fields,lineterminator='\n').writerow(record)
        length=len(stream.getvalue().encode())
        if size+length>900000 and chunk:chunks.append(chunk);chunk=[];size=0
        chunk.append(record);size+=length
    if chunk:chunks.append(chunk)
    for index,chunk in enumerate(chunks,1):table(directory/f'{prefix}-{index:02d}.csv',chunk,fields)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--raw',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    root=Path(__file__).resolve().parents[2];raw=args.raw;out=args.out;out.mkdir(parents=True,exist_ok=True)
    records=[json.loads(line) for line in gzip.open(raw/'source-inventory.jsonl.gz','rt')]
    functions={x['function']:x for x in records if x['kind']=='function'}
    full=json.load(gzip.open(raw/'full-verdicts.json.gz','rt'));opened=json.load(gzip.open(raw/'open-verdicts.json.gz','rt'))
    assert len(functions)==20965 and set(functions)==set(full)
    trace={r['function']:r for r in csv.DictReader((root/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')};assert len(trace)==1012
    groups=defaultdict(set);owner={}
    for name,f in functions.items():
        f['source']=path(f['source']);f['unit']=path(f['unit']);owner[name]=group(f['unit'] or f['source']);groups[owner[name]].add(name)
    for name in REQUESTED: groups.setdefault(name,set())
    metadata=json.load(gzip.open(root/'results/wk-busybox-open-scope-20261015T003254Z/candidate-definition.json.gz','rt'))
    declared={r['source'] for r in metadata['sources']}
    summary=[];failure=[];boundaries=[];entries=[]
    for module,names in sorted(groups.items()):
        if not (candidate(module) or module in REQUESTED): continue
        boundary=defaultdict(set)
        for name in sorted(names):
            for callee in functions[name]['calls']:
                if callee not in names: boundary[callee].add(name)
        hardware={}
        for callee,callers in sorted(boundary.items()):
            f=functions.get(callee,{});source=f.get('unit') or f.get('source','')
            # An intentionally narrow, auditable lower bound, not an assembly-name guess.
            low=bool(f.get('assembly_sites') and not f.get('calls') and source.startswith(('arch/x86/','drivers/clocksource/','drivers/irqchip/')))
            if low: hardware[callee]='assembly-bearing leaf in architecture/clock/interrupt implementation'
            boundaries.append(dict(module=module,callee=callee,source=source,declared_native=callee in declared,
                confirmed_hardware_primitive=low,hardware_reason=hardware.get(callee,''),module_callers=len(callers)))
        module_entries=[]
        for rec in records:
            if rec.get('target') not in names: continue
            if rec['kind']=='initializer':
                obj=rec['object']
                if obj.startswith(('llvm.','__UNIQUE_ID_addressable_')) or not (any(t in obj for t in ('ops','operations','fops','driver','console','ldisc','file_system_type','_fs_type')) or obj.startswith('__initcall')): continue
                entry=dict(module=module,function=rec['target'],kind='ops/driver/init initializer',source=obj)
            elif rec['kind']=='callback_argument':
                if rec['caller'] in names and rec['callee'] in names: continue
                entry=dict(module=module,function=rec['target'],kind='callback passed across boundary',source=rec['caller']+' -> '+rec['callee']+' arg'+str(rec['argument']))
            else: continue
            module_entries.append(entry)
        for caller,f in functions.items():
            if caller in names: continue
            for callee in sorted(set(f['calls'])&names):
                module_entries.append(dict(module=module,function=callee,kind='outside direct caller',source=caller))
        entries.extend(module_entries)
        for arm,data in [('full historical',full),('latest open checked',opened)]:
            counts=Counter(cause(data.get(n)) for n in names if arm=='full historical' or attempted(data.get(n)))
            for category,match in [('inline assembly',lambda c:'assembly' in c or 'inline asm' in c),('unimplemented opcode',lambda c:'unimplemented opcode' in c),('dependency not compiled',lambda c:'dependency not compiled' in c)]:
                if not any(match(c) for c in counts): counts[category]=0
            for why,count in sorted(counts.items(),key=lambda x:(-x[1],x[0])):
                failure.append(dict(module=module,cohort=arm,cause=why,functions=count))
        runtime=names&trace.keys();selected=[opened[n] for n in names if attempted(opened.get(n))]
        summary.append(dict(module=module,functions=len(names),full_compiled=sum(bool(full[n]['compiled']) for n in names),
            full_own_body_admitted=sum(admitted(full[n]) for n in names),
            full_own_body_percent=round(100*sum(admitted(full[n]) for n in names)/len(names),2) if names else 0,
            full_not_checked=sum(full[n].get('own_body_verdict')=='not_checked' for n in names),
            latest_open_compilation_attempted=len(selected),latest_open_own_body_checked=sum(x.get('own_body_verdict') in {'admitted','rejected'} for x in selected),latest_open_compiled=sum(bool(x['compiled']) for x in selected),
            latest_open_own_body_admitted=sum(admitted(x) for x in selected),
            known_direct_native_boundary=len(boundary),boundary_indirect_targets_complete=not any(functions[n]['indirect_calls'] for n in names),module_assembly_bodies=sum(bool(functions[n]['assembly_sites']) for n in names),outside_declared_native=sum(n in declared for n in boundary),
            confirmed_hardware_primitives=len(hardware),unresolved_indirect_sites=sum(functions[n]['indirect_calls'] for n in names),
            entry_functions=len({x['function'] for x in module_entries}),busybox_trace_functions=len(runtime),
            busybox_trace_events=sum(int(trace[n]['events']) for n in runtime),
            runtime_use='observed in canonical KVM BusyBox trace' if runtime else ('absent from configured IR' if not names else 'not observed in BusyBox window'),
            eligible=len(names)>=30 and bool(runtime),module_cut_verification='not measured; outside calls not automatically registered'))
    eligible=sorted((x for x in summary if x['eligible']),key=lambda x:(-x['full_own_body_percent'],x['known_direct_native_boundary'],x['module']))
    ranks={x['module']:i+1 for i,x in enumerate(eligible)}
    for row in summary:row['rank']=ranks.get(row['module'],'')
    table(out/'modules.csv',sorted(summary,key=lambda x:(x['rank'] or 10000,x['module'])))
    table(out/'failure-classes.csv',failure)
    focused=set(REQUESTED)|{x['module'] for x in eligible[:3]}
    table(out/'native-boundaries.csv',[x for x in boundaries if x['module'] in focused])
    table(out/'entrypoints.csv',[x for x in entries if x['module'] in focused])
    table_parts(out,'all-entrypoints',entries)
    table_parts(out,'all-native-boundaries',boundaries)
    detail=[]
    for n,f in sorted(functions.items()):
        if owner[n] not in focused:continue
        a=full[n];b=opened.get(n)
        detail.append(dict(module=owner[n],function=n,unit=f['unit'],source=f['source'],busybox_trace=n in trace,
            full_compiled=bool(a['compiled']),full_own_body_admitted=admitted(a),full_cause=cause(a),
            full_first_instruction=a.get('verifier_instruction'),latest_open_compilation_attempted=attempted(b),latest_open_own_body_checked=bool(b and b.get('own_body_verdict') in {'admitted','rejected'}),
            latest_open_compiled=bool(b and attempted(b) and b['compiled']),latest_open_own_body_admitted=admitted(b),
            latest_open_cause=cause(b),latest_open_first_instruction=b.get('verifier_instruction') if b else None))
    table(out/'functions.csv',detail)
    result=dict(top3=eligible[:3],eligible_modules=len(eligible),modules=len(summary),canonical_functions=len(functions),
        source='canonical original IR compile units; header-origin functions owned by their original translation unit',
        full='results/wk-20261013T221458Z',latest_open='results/wk-busybox-open-scope-20261015T003254Z',
        scope='saved named KVM checks; no new module-cut verification or execution')
    (raw/'ranking.json.gz').write_bytes(gzip.compress(json.dumps(result,sort_keys=True).encode(),mtime=0))
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()

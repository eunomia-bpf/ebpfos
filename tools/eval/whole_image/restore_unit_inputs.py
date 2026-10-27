#!/usr/bin/env python3
"""Recover exact archived source units and retain them outside the offline cache."""
import argparse,gzip,hashlib,json,os,tarfile,tempfile
from pathlib import Path
from scope_body_records import read,packed,table


def sha(data):return hashlib.sha256(data).hexdigest()


def aggregate(units,ids):
    result=hashlib.sha256()
    for index in sorted(ids):
        result.update(str(index).encode())
        result.update(hashlib.sha256((units/f'{index}.bc.gz').read_bytes()).digest())
    return result.hexdigest()


def atomic(path,data):
    descriptor,name=tempfile.mkstemp(prefix=path.name+'.retain-',dir=path.parent)
    try:
        os.fchmod(descriptor,0o644)
        with os.fdopen(descriptor,'wb') as stream:stream.write(data)
        os.replace(name,path)
    finally:Path(name).unlink(missing_ok=True)


def restore(config,archive,manifest,raw,out,jobs=2):
    raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    entries=read(manifest)
    archived={row['path']:row['sha256'] for row in entries
              if row['kind']=='file' and Path(row['path']).name=='component-final.bc'}
    functions={};units={};before={};links={};receipts=[]
    for label,spec in config['inputs'].items():
        functions[label]={int(index):row for index,row in read(spec['rows']).items() if row['compiled']}
        units[label]=Path(spec['units']);links[label]={}
        present=0;regular=0
        for index in functions[label]:
            path=units[label]/f'{index}.bc.gz';present+=path.exists();regular+=path.exists() and not path.is_symlink()
            if path.is_symlink():links[label][index]=str(path.readlink())
            elif not path.exists():raise ValueError('missing retained content identity: '+str(path))
        before[label]=dict(readable=present,regular=regular,symlinks=len(links[label]))
    packed(raw/'before-links.json.gz',dict(before=before,links=links))
    # The original link identities survive retries after regular-file retention.
    initial=raw/'initial-links.json.gz'
    if not initial.exists():packed(initial,dict(before=before,links=links))
    original=read(initial)
    for label,items in original['links'].items():
        links[label].update({int(index):target for index,target in items.items()})
    known={};missing={};identities={}
    for label in functions:
        for index in functions[label]:
            path=units[label]/f'{index}.bc.gz'
            target=links[label].get(index);expected=Path(target).stem if target else None
            if not path.exists():
                if expected is None:raise ValueError('missing content identity: '+str(path))
                missing.setdefault(expected,[]).append((label,index));identities[label,index]=expected
                continue
            data=path.read_bytes();identity=sha(gzip.decompress(data))
            if expected is not None:assert identity==expected,(label,index,'retained content identity')
            if path.is_symlink():atomic(path,data)
            known.setdefault(identity,path);identities[label,index]=identity
    def restore_bytes(identity,data,action):
        assert sha(gzip.decompress(data))==identity,('restoration content identity',identity)
        for label,index in missing.pop(identity,[]):
            path=units[label]/f'{index}.bc.gz'
            if path.exists():raise ValueError('input appeared during recovery: '+str(path))
            atomic(path,data)
            receipts.append(dict(input=label,id=index,function=functions[label][index]['function'],
                action=action,plain_sha256=identity,packed_sha256=sha(data)))
    # Copies use identities, never coincident function IDs from another archive.
    for identity in list(missing):
        if identity in known:restore_bytes(identity,known[identity].read_bytes(),'restored_retained_identical_input')
    with tarfile.open(archive,'r|gz') as source:
        for member in source:
            if not member.isfile() or member.name not in archived:continue
            identity=archived[member.name]
            if identity not in missing:continue
            data=source.extractfile(member).read()
            assert sha(data)==identity,(member.name,'archive content identity')
            restore_bytes(identity,gzip.compress(data,compresslevel=1,mtime=0),'restored_archive_input')
    summaries=[];frozen_rows=[];missing_rows=[];frozen=read(config['frozen_file']);archive_identities=set(archived.values())
    for label,spec in config['inputs'].items():
        ids=functions[label];readable={index for index in ids if (units[label]/f'{index}.bc.gz').exists()}
        complete=len(readable)==len(ids)
        actual=aggregate(units[label],ids) if complete else None
        if complete:assert actual==spec['input_aggregate_sha256'],(label,'published compressed aggregate',actual)
        remaining=sum((units[label]/f'{index}.bc.gz').is_symlink() for index in ids)
        summary=dict(input=label,compiled=len(ids),readable_initial=original['before'][label]['readable'],
            readable_before=before[label]['readable'],readable_after=len(readable),
            missing_inputs_restored=len(readable)-before[label]['readable'],missing_after=len(ids)-len(readable),
            cache_links_before=before[label]['symlinks'],cache_links_after=remaining,
            all_inputs_recovered=complete,matches_published_input_aggregate=True if complete else None,input_aggregate=actual,
            new_compiler_calls=0,new_KVM_runs=0,new_admissions=0)
        summaries.append(summary);print(json.dumps(summary),flush=True)
        for index,row in ids.items():
            if index not in readable:missing_rows.append(dict(input=label,id=index,function=row['function'],
                expected_plain_sha256=identities[label,index],archive_has_exact_content=identities[label,index] in archive_identities))
        by_name={row['function']:(index,row) for index,row in ids.items()}
        for cohort,names in frozen.items():
            part=[by_name[name] for name in names if name in by_name]
            frozen_rows.append(dict(input=label,cohort=cohort,names=len(names),compiled_before=len(part),
                compiled_after=len(part),compile_losses=0,historical_body_before=sum(row['admitted'] for _,row in part),
                historical_body_after=sum(row['admitted'] for _,row in part),body_losses=0,
                inputs_missing=sum(index not in readable for index,_ in part),entry_bindings_replayed=False))
    table(out/'results.csv',summaries);table(out/'frozen.csv',frozen_rows)
    for stem,rows in [('inputs',receipts),('missing',missing_rows)]:
        rows.sort(key=lambda row:(row['input'],row['id']))
        for offset in range(0,len(rows),2000):table(out/f'{stem}-{offset//2000:02d}.csv',rows[offset:offset+2000])
    packed(raw/'summary.json.gz',summaries);packed(raw/'restored-inputs.json.gz',receipts)
    packed(raw/'missing-inputs.json.gz',missing_rows)
    return summaries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['config','archive','manifest','raw','out']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=2)
    args=parser.parse_args();config=json.loads(args.config.read_text())
    import subprocess
    memory=subprocess.check_output(['free','-g']);assert int(memory.splitlines()[1].split()[-1])>=6
    args.raw.mkdir(parents=True,exist_ok=True);packed(args.raw/'memory-before.txt.gz',memory)
    packed(args.raw/'reader.py.gz',Path(__file__).read_bytes());packed(args.raw/'config.json.gz',args.config.read_bytes())
    restore(config,args.archive,args.manifest,args.raw,args.out,args.jobs)


if __name__=='__main__':main()

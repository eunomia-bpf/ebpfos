#!/usr/bin/env python3
"""Join retained WK cohorts in one execution image before static linking.

Each cohort supplies its source manifest/archive, source BTF and complete
source authority table. The first cohort owns overlapping original names;
every duplicate is reported. LLVM/BTF tools perform all relocations. This
script changes no source instructions, permissions or native call contracts.
"""
import argparse,csv,gzip,hashlib,io,json,subprocess,zipfile
from pathlib import Path

def unpack(path):
    data=path.read_bytes()
    return gzip.decompress(data) if path.suffix=='.gz' else data

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cohort',nargs=3,action='append',required=True,
                   metavar=('MANIFEST_OR_ZIP','SOURCE_BTF','AUTHORITY_TSV'))
    for name in ['btf','image-link','field-relocator','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();w=a.work.resolve();o=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
    owners={};joined=[];duplicates=[];commands=[];authority=set()
    def command(label,args):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True)
        record=dict(argv=args,rc=r.returncode);commands.append(record)
        (o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+r.stdout+r.stderr))
        (o/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1600:])
    for index,inputs in enumerate(a.cohort):
        manifest,source_btf,fields=map(lambda x:Path(x).resolve(),inputs)
        archive=zipfile.ZipFile(manifest) if manifest.suffix=='.zip' else None
        rows=json.loads(archive.read('manifest.json') if archive else unpack(manifest))
        if not rows or any(row['status']!='retained' for row in rows):
            raise ValueError('cohort has missing retained inputs: '+str(manifest))
        selected=set()
        for row in rows:
            name=row['function']
            if name in owners:
                duplicates.append(dict(function=name,selected_cohort=owners[name],omitted_cohort=str(manifest),
                                       omitted_ir_sha256=row['ir_sha256']))
                continue
            owners[name]=str(manifest);selected.add(name)
            data=gzip.decompress(archive.read(row['member'])) if archive else unpack(manifest.parent/(str(row['id'])+'.bc'))
            if hashlib.sha256(data).hexdigest()!=row['ir_sha256']:raise ValueError('source differs: '+name)
            identifier=len(joined);source=w/(str(identifier)+'-source.bc');source.write_bytes(data)
            target=w/(str(identifier)+'.bc')
            command('image-'+str(identifier),[a.image_link.resolve(),source,source_btf,a.btf.resolve(),target])
            joined.append(dict(row,id=identifier,source_id=row['id'],source_ir_sha256=row['ir_sha256'],
                               source_manifest=str(manifest),source_btf=str(source_btf),
                               ir_sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
        if archive:archive.close()
        columns=['function','btf_id','offset','size']
        supplied={tuple(row[key] for key in columns) for row in csv.DictReader(io.StringIO(unpack(fields).decode()),delimiter='\t')
                  if row['function'] in selected}
        before=w/('authority-'+str(index)+'-source.tsv')
        with before.open('w') as stream:
            writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns);writer.writerows(sorted(supplied))
        after=w/('authority-'+str(index)+'.tsv')
        command('authority-'+str(index),[a.field_relocator.resolve(),source_btf,a.btf.resolve(),before,after,
                                       w/('types-'+str(index)+'.csv'),'--percpu-symbols'])
        authority.update(tuple(row[key] for key in columns) for row in csv.DictReader(after.open(),delimiter='\t'))
    with (w/'source-fields.tsv').open('w') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns);writer.writerows(sorted(authority))
    # Only complete, successfully rebound inputs become the component manifest.
    (w/'artifact-manifest.json.gz').write_bytes(gzip.compress(json.dumps(joined).encode()))
    (o/'duplicates.json.gz').write_bytes(gzip.compress(json.dumps(duplicates).encode()))
    (o/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(cohorts=a.cohort,btf=str(a.btf.resolve()),
        selected=len(joined),duplicates=len(duplicates),authority_rows=len(authority))).encode()))
    print(json.dumps(dict(selected=len(joined),duplicates=len(duplicates),authority_rows=len(authority))),flush=True)

if __name__=='__main__':main()

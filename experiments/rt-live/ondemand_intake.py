#!/usr/bin/env python3
"""Select own-admitted originals across all modules from completed WK verdicts.

Source archives and later compiled-unit directories supply actual IR; refreshed
sources require the ordinary runtime preparation and kernel checks again.
Missing inputs remain explicit, with no cohort or module allowlist.
"""
import argparse,csv,gzip,hashlib,io,json,re,subprocess,tarfile,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def packed(path, value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))


def source_location(unit, name):
 text=subprocess.check_output(['llvm-dis-18',str(unit),'-o','-'],text=True)
 lines=text.splitlines()
 root=next((s for s in lines if s.startswith('define ') and '@'+name+'(' in s),None)
 if root is None:raise ValueError('selected source has no actual definition')
 dbg=re.search(r'!dbg !(\d+)',root)
 if not dbg:return '', 'unknown'
 metadata={s.split(' = ',1)[0][1:]:s.split(' = ',1)[1] for s in lines if re.match(r'!\d+ = ',s)}
 node=metadata[dbg[1]];unit_ref=re.search(r'unit: !(\d+)',node)
 if unit_ref:node=metadata[unit_ref[1]]
 file=re.search(r'file: !(\d+)',node)
 if not file:return '', 'unknown'
 file=metadata[file[1]];filename=re.search(r'filename: "([^"]*)"',file);directory=re.search(r'directory: "([^"]*)"',file)
 if not filename:return '', 'unknown'
 full=str(Path(directory[1] if directory else '')/filename[1])
 for marker in ['kernel-src/','/source/kernel/']:
  if marker in full:full=full.split(marker,1)[1];break
 return full,str(Path(full).parent)


def intake(verdict, archives, source_runs, out, jobs=4):
 out.mkdir(parents=True,exist_ok=True);units=out/'units';units.mkdir(exist_ok=True)
 if verdict.is_dir():data=gzip.decompress((verdict/'per-function.jsonl.gz').read_bytes())
 else:
  with tarfile.open(verdict)as t:data=gzip.decompress(t.extractfile('per-function.jsonl.gz').read())
 rows=[json.loads(line) for line in data.splitlines()]
 selected={r['function']:r for r in rows if r.get('own_body_verdict')=='admitted' and not r.get('native_entry')}
 available={}
 for archive in archives:
  with zipfile.ZipFile(archive)as z:
   for row in json.loads(z.read('manifest.json')):
    if row['function'] in selected and row['status']=='retained':available[row['function']]=dict(row,archive=str(archive))
 for run in source_runs:
  table=list(csv.DictReader(io.StringIO(gzip.decompress((run/'functions.tsv.gz').read_bytes()).decode()),delimiter='\t'))
  for row in table:
   unit=run/'units'/(row['id']+'.bc.gz')
   if row['function'] in selected and unit.is_file():available[row['function']]=dict(row,unit=str(unit))
 names=sorted(selected)
 def capture(item):
  index,name=item;original=selected[name];record=dict(id=index,function=name,source_own_admitted=True,verdict=str(verdict),status='missing',module='unknown',source_file='')
  if name not in available:return record
  row=available[name]
  try:
   if 'archive' in row:
    with zipfile.ZipFile(row['archive'])as z:payload=gzip.decompress(z.read(row['member']))
    if hashlib.sha256(payload).hexdigest()!=row['ir_sha256']:raise ValueError('retained source digest differs')
    origin=row['archive']+':'+row['member']
   else:payload=gzip.decompress(Path(row['unit']).read_bytes());origin=row['unit']
   unit=units/(str(index)+'.bc');unit.write_bytes(payload)
   file,module=source_location(unit,name)
   record.update(status='retained',ir_sha256=hashlib.sha256(payload).hexdigest(),source=origin,source_file=file,module=module)
  except (OSError,ValueError,subprocess.CalledProcessError,KeyError)as e:record.update(status='source_refused',reason=str(e))
  return record
 with ThreadPoolExecutor(max_workers=jobs)as pool:manifest=list(pool.map(capture,enumerate(names)))
 packed(out/'manifest.json.gz',manifest)
 counts=dict(own_admitted=len(selected),retained=sum(x['status']=='retained'for x in manifest),missing=sum(x['status']=='missing'for x in manifest),source_refused=sum(x['status']=='source_refused'for x in manifest),module_filter=False)
 packed(out/'intake.json.gz',counts);print(json.dumps(counts),flush=True)
 return manifest


def materialized_names(records):
 """An unavailable source is not a completed preparation attempt.

 Old census candidates can predate publication of their actual unit or field
 authority. Excluding those names forever drops later completed offers. Actual
 materialized attempts still suppress duplicate intake; this does not turn a
 failed preparation or load into an admission.
 """
 return {row['function'] for row in records
         if row.get('status') not in ['missing', 'source_refused']}


def intake_offers(offers, image, out, previous=()):
 """Materialize WK's actual final units and owning writer rows for cold linking."""
 out.mkdir(parents=True,exist_ok=True);units=out/'units';units.mkdir(exist_ok=True)
 attempted=set()
 for path in previous:
  data=path.read_bytes()
  attempted.update(materialized_names(json.loads(
   gzip.decompress(data) if path.suffix=='.gz' else data)))
 selected={}
 for offer in offers:
  with offer.open() as stream:
   for row in csv.DictReader(stream):
    if row['complete_load_admitted']=='1' and row['function'] not in attempted:
     selected[row['function']]=dict(row,verdict=str(offer))
 manifest=[];source_image_digest=None;identities={}
 for index,(name,row) in enumerate(sorted(selected.items())):
  record=dict(id=index,function=name,source_own_admitted=True,verdict=row['verdict'],status='source_refused',module='unknown',source_file='')
  try:
   # Final units carry image-relative BTF/kfunc IDs. An older source-producer
   # image can be layout-compatible yet silently renumber those identities.
   # Use the producer's recorded final-unit image when that receipt exists.
   identity=Path(row['unit']).parent.parent/'identity.json.gz'
   if identity.is_file():
    if identity not in identities:
     identities[identity]=json.loads(gzip.decompress(identity.read_bytes()))['input']['btf']
    if source_image_digest is None:source_image_digest=hashlib.sha256(image.read_bytes()).hexdigest()
    if identities[identity]!=source_image_digest:
     raise ValueError('final-unit source BTF differs from producer image: '+str(identity))
   payload=gzip.decompress(Path(row['unit']).read_bytes());unit=units/(str(index)+'.bc');unit.write_bytes(payload)
   file,module=source_location(unit,name)
   # These are already-lowered units. Their actual authority and type image
   # travel with them; the cold linker still checks every type and entry.
   authority=Path(row['fields']).resolve();gzip.decompress(authority.read_bytes())
   record.update(status='retained',ir_sha256=hashlib.sha256(payload).hexdigest(),source=row['unit'],source_file=file,module=module,
                 source_btf=str(image.resolve()),source_authority=str(authority))
  except (OSError,ValueError,subprocess.CalledProcessError,KeyError,EOFError)as e:record['reason']=str(e)
  manifest.append(record)
 packed(out/'manifest.json.gz',manifest)
 packed(out/'intake.json.gz',dict(complete_offers=len(selected),retained=sum(r['status']=='retained'for r in manifest),module_filter=False))
 return manifest


def intake_cohorts(cohorts, authorities, image, out):
 """Consume a lane's retained source cohort without waiting for a WK census.

 The existing cohort manifest identifies source units,not ready bindings.
 Every retained original still goes through ordinary preparation,stock
 admission and cold linking. Field authority is copied from the producer;
 this importer infers no permissions or native-call contracts.
 """
 if len(cohorts)!=len(authorities):raise ValueError('each source cohort needs its field authority')
 out.mkdir(parents=True,exist_ok=True);units=out/'units';units.mkdir(exist_ok=True)
 manifest=[];seen=set()
 for cohort,authority in zip(cohorts,authorities):
  data=authority.read_bytes();gzip.decompress(data)if authority.suffix=='.gz'else data.decode()
  with zipfile.ZipFile(cohort)as z:
   for original in json.loads(z.read('manifest.json')):
    if original.get('status')!='retained':continue
    name=original['function']
    if name in seen:raise ValueError('duplicate source original: '+name)
    seen.add(name);index=len(manifest)
    record=dict(id=index,function=name,status='source_refused',module=original.get('module','unknown'),source=str(cohort)+':'+original['member'],source_btf=str(image.resolve()),source_authority=str(authority.resolve()))
    try:
     payload=gzip.decompress(z.read(original['member']))
     if hashlib.sha256(payload).hexdigest()!=original['ir_sha256']:raise ValueError('retained source digest differs')
     unit=units/(str(index)+'.bc');unit.write_bytes(payload)
     file,module=source_location(unit,name)
     record.update(status='retained',ir_sha256=original['ir_sha256'],source_file=file,module=module)
    except (OSError,ValueError,subprocess.CalledProcessError,KeyError,EOFError)as e:record['reason']=str(e)
    manifest.append(record)
 packed(out/'manifest.json.gz',manifest)
 packed(out/'intake.json.gz',dict(cohort_originals=len(manifest),retained=sum(r['status']=='retained'for r in manifest),module_filter=False,source_admission_claim=False))
 return manifest


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verdict',type=Path);p.add_argument('--offers',type=Path,action='append',default=[]);p.add_argument('--offer-image',type=Path);p.add_argument('--previous-intake',type=Path,action='append',default=[]);p.add_argument('--archive',type=Path,action='append',default=[]);p.add_argument('--source-run',type=Path,action='append',default=[]);p.add_argument('--cohort',type=Path,action='append',default=[]);p.add_argument('--cohort-authority',type=Path,action='append',default=[]);p.add_argument('--out',type=Path,required=True);p.add_argument('--jobs',type=int,default=4);a=p.parse_args()
 if a.previous_intake and not a.offers:p.error('--previous-intake requires --offers')
 if a.cohort:
  if a.verdict or a.offers or not a.offer_image or len(a.cohort)!=len(a.cohort_authority):p.error('--cohort requires --offer-image and one --cohort-authority per cohort;no verdict/offers')
  intake_cohorts(a.cohort,a.cohort_authority,a.offer_image,a.out)
 elif a.cohort_authority:p.error('--cohort-authority requires --cohort')
 elif a.offers:
  if a.verdict or not a.offer_image:p.error('--offers requires --offer-image and no --verdict')
  intake_offers(a.offers,a.offer_image,a.out,a.previous_intake)
 else:
  if not a.verdict:p.error('provide --verdict or --offers')
  intake(a.verdict,a.archive,a.source_run,a.out,a.jobs)
if __name__=='__main__':main()

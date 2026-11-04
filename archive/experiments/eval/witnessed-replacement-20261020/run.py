#!/usr/bin/env python3
"""Measure original, unchanged BPF replacement and detach on witnessed callers."""
import argparse,csv,gzip,importlib.util,io,json,shlex,subprocess,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,CANONICAL
ACTIVE=None
COHORTS={'pure':'wk-witnessed-pure-20261020-16','memory':'wk-witnessed-memory-20261020-02','signal':'wk-witnessed-signal-20261020-01'}
def function_code(path):
 obj=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data','--symbols',str(path)]))[0]
 sections={s['Section']['Index']:bytes(s['Section'].get('SectionData',{}).get('Bytes',[]))for s in obj['Sections']};result={}
 for item in obj['Symbols']:
  symbol=item['Symbol']
  if symbol['Type']['Name']=='Function':result[symbol['Name']['Name']]=sections[symbol['Section']['Value']][symbol['Value']:symbol['Value']+symbol['Size']]
 return result
def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--cohorts',nargs='+',choices=list(COHORTS),default=list(COHORTS));p.add_argument('--image',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage'))
 p.add_argument('--functions',nargs='+',help='price only these retained fixture names')
 for name,default in COHORTS.items():p.add_argument('--'+name+'-run',type=Path,default=ROOT/'results'/default)
 a=p.parse_args();out=a.out.resolve();out.mkdir();ACTIVE=out;work=out/'work';work.mkdir()
 for name in ['run.py','extension.cpp','control.cpp','report.py']:packed(out/(name+'.gz'),(HERE/name).read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(cohorts={name:str(getattr(a,name+'_run').resolve())for name in a.cohorts},selected_functions=a.functions,image=str(a.image),scope='retained callers and native code; unchanged source function bytes; original/attached/detached in same guest; attachment and loads outside call timing; host libbpf management, no native kernel bindings')).encode())
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],'llvm-flags').decode())
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'extension.cpp','-o',work/'extension'],'build-extension-packager')
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_replacement_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 for cohort in a.cohorts:
  raw=out/cohort;raw.mkdir();w=work/cohort;w.mkdir();source=getattr(a,cohort+'_run').resolve()
  manifest=gzip.decompress((source/'manifest.csv.gz').read_bytes())
  if a.functions:
   reader=csv.DictReader(manifest.decode().splitlines());fields=reader.fieldnames;selected=list(reader)
   for row in selected:
    if row['function']not in a.functions and row['status']=='ready':row.update(status='not_selected',reason='outside selected replacement timing cohort')
   text=io.StringIO();writer=csv.DictWriter(text,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(selected);manifest=text.getvalue().encode()
  (w/'manifest.csv').write_bytes(manifest);packed(raw/'manifest.csv.gz',manifest)
  rows=[r for r in csv.DictReader(manifest.decode().splitlines())if r['status']=='ready']
  need={'native.o','native-source.o',*[r['id']+'/body/prepared.bc'for r in rows]}
  with tarfile.open(source/'work.tar.gz','r:gz')as archive:
   for member in archive:
    name=member.name.removeprefix('work/')
    if name in need:
     target=w/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.extractfile(member).read());need.remove(name)
  if need:raise RuntimeError('retained source inputs missing: '+str(need))
  comparisons=[]
  for row in rows:
   id,name=row['id'],row['function'];(w/(id+'.o')).write_bytes(gzip.decompress((source/(id+'.o.gz')).read_bytes()));(w/(id+'-body.o')).write_bytes(gzip.decompress((source/(id+'-body.o.gz')).read_bytes()))
   command(raw,[work/'extension',w/id/'body/prepared.bc',name,w/(id+'-replacement.bc')],id+'-package-extension')
   command(raw,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(id+'-replacement.bc'),'-o',w/(id+'-replacement.o')],id+'-emit-extension')
   original=function_code(w/(id+'-body.o'));replacement=function_code(w/(id+'-replacement.o'));same=original==replacement
   comparisons.append(dict(id=id,function=name,identical_source_bytes=same,instruction_slots=sum(len(v)//8 for v in original.values()),source_entry_slots=len(original[name])//8,retained_helpers=len(original)-1))
   packed(raw/'source-code-comparison.json.gz',json.dumps(comparisons,indent=2).encode())
   if not same:raise RuntimeError('packaging changed a function body: '+name)
   packed(raw/(id+'-replacement.o.gz'),(w/(id+'-replacement.o')).read_bytes())
  packed(raw/'source-code-comparison.json.gz',json.dumps(comparisons,indent=2).encode())
  relocations=command(raw,['llvm-readelf-18','--relocs',w/'native-source.o'],'native-relocations')
  if b'__fentry__'in relocations:raise RuntimeError('native profiling entry calls present')
  includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
  command(raw,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',w/'native.o',w/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control'],'build-control')
  for repeat in (1,2):
   for mode in ('native','compiled'):
    label=f'{mode}-{repeat}';files={'control':w/'control','manifest.csv':w/'manifest.csv'}
    if mode=='compiled':
     for row in rows:
      for suffix in ['.o','-replacement.o']:files[row['id']+suffix]=w/(row['id']+suffix)
    transport.guest(raw,w,a.image,files,f'/control {mode} {repeat} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=900)
    if gzip.decompress((raw/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(cohort+'/'+label+' failed')
    print(cohort+'/'+label+' complete',flush=True)
 spec=importlib.util.spec_from_file_location('wk_replacement_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out)
if __name__=='__main__':
 started=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0]else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    archive.add(ACTIVE/'work',arcname='work',filter=lambda entry:None if any(part.endswith('-guest')for part in Path(entry.name).parts)else entry)

#!/usr/bin/env python3
"""Host-only inspection of emitted BTF, with identical C/C++ declarations."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);a=p.parse_args()
 rows=[]
 for name in ['tag-control.c','tags.py']:(a.run/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes(),mtime=0))
 for lang,compiler in [('c','clang-18'),('c++','clang++-18')]:
  for placement,flags in [('before_pointer',[]),('after_field',['-DTAG_AFTER_FIELD'])]:
   stem='tag-'+lang.replace('+','p')+'-'+placement;obj=a.run/'work'/(stem+'.o')
   argv=[compiler,'-x',lang,'-O2','-g','-target','bpf','-mcpu=v3','-I/usr/include/x86_64-linux-gnu',*flags,'-c',str(HERE / 'tag-control.c'),'-o',str(obj)]
   r=subprocess.run(argv,capture_output=True);assert r.returncode==0
   dump=subprocess.check_output([str(ROOT/'kernel/tools/bpf/bpftool/bpftool'),'btf','dump','file',str(obj),'format','raw'])
   (a.run/(stem+'-compile.log.gz')).write_bytes(gzip.compress(json.dumps({'argv':argv,'rc':r.returncode}).encode()+b'\n'+r.stdout+r.stderr,mtime=0))
   (a.run/(stem+'-btf.log.gz')).write_bytes(gzip.compress(dump,mtime=0));(a.run/(stem+'.o.gz')).write_bytes(gzip.compress(obj.read_bytes(),mtime=0))
   rows.append(dict(run=a.run.name,language=lang,placement=placement,kptr_type_tags=dump.count(b"TYPE_TAG 'kptr'"),ignored_attribute_warning=int(b'attribute ignored' in r.stderr),execution_claim=0))
 with (HERE / 'tags.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert [r['kptr_type_tags'] for r in rows]==[1,0,1,0]
 print('BTF tags before pointer: C=1, C++=1; after field: C=0, C++=0. C++ before-pointer warning does not remove its BTF tag.')
if __name__=='__main__':main()

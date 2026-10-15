#!/usr/bin/env python3
"""Check unused externs without allowing live objects or private definitions."""
from pathlib import Path
import argparse,json,subprocess,gzip,os,re

def main():
 p=argparse.ArgumentParser(__doc__)
 for key in ['generator','before','after','image','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve())));commands.append(dict(label=label,argv=args,rc=r.returncode));(a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));return r
 cases=['scalar','pointer','array','record','cpu','plain']+['definition-'+x for x in ['scalar','pointer','array','record','cpu']]+['load','call','initializer','alias']
 for case in cases:
  source=a.out/(case+'.bc');run(case+'-generate',[a.generator,case,source]).check_returncode()
  for arm,plugin in [('before',a.before),('after',a.after)]:
   out=a.out/(case+'-'+arm+'.bc');r=run(case+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-kernel-globals,verify',source,'-o',out]);expected=case=='plain'or(arm=='after'and case in ['scalar','pointer','array','record','cpu']);assert (r.returncode==0)==expected,(case,arm,r.stderr[-1000:])
   if expected:
    run(case+'-'+arm+'-body',['llvm-diff-18',source,out,'observe']).check_returncode();obj=a.out/(case+'-'+arm+'.o');run(case+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out,'-o',obj]).check_returncode();sections=run(case+'-'+arm+'-sections',['llvm-readelf-18','-S',obj]);sections.check_returncode();assert not re.search(rb'\s\.(?:data|bss|rodata|maps)(?:\s|\.)',sections.stdout),sections.stdout
   rows.append(dict(case=case,arm=arm,accepted=r.returncode==0,private_storage_emitted=False if expected else "",source_body_unchanged=True if expected else "",executed_original=False))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()

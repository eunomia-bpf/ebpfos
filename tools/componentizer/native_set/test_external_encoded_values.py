#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Whole-image compressed external declarations retain their native cells."""
import argparse,gzip,json,re,subprocess
from pathlib import Path
from test_encoded_values import SOURCE

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['encoder','reader','before','after','fields','out']:
  p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];summary=[]
 def run(label,cmd,fail=False):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True)
  commands.append(dict(label=label,argv=cmd,rc=q.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr))
  if not fail:q.check_returncode()
  return q
 names={'ordinary','inverse','offset','negative','wide'}
 source=out/'source.c';source.write_text(SOURCE.replace('static int ','int '))
 exports=','.join(['read_'+n for n in sorted(names)]+['set_'+n for n in sorted(names)]+['via_ordinary','main'])
 for target in ['native','bpf']:
  flags=[]if target=='native'else['-target','bpf']
  run(target+'-source',['clang-18',*flags,'-O2','-g','-gdwarf-5','-emit-llvm','-c',source,'-o',out/(target+'.bc')])
  # The ordinary whole-image optimizer can compress a C external declaration
  # once its writers are closed. Debug linkage remains that of the source C.
  run(target+'-prepare',['opt-18','-passes=internalize,globalopt','-internalize-public-api-list='+exports,out/(target+'.bc'),'-o',out/(target+'-prepared.bc')])
 run('native-image',['clang-18','-no-pie',out/'native-prepared.bc','-o',out/'native'])
 run('vocabulary',[a.reader.resolve(),'vocabulary',out/'native','values',out/'old.btf'])
 marker=out/'orc-marker';marker.write_bytes(b'\0')
 run('image',['llvm-objcopy-18','--add-section=.BTF='+str(out/'old.btf'),'--add-section=.orc_unwind='+str(marker),'--add-section=.orc_unwind_ip='+str(marker),out/'native',out/'image'])
 run('encode',[a.encoder.resolve(),out/'image',out/'old.btf',out/'native.btf'])
 run('encoded-image',['llvm-objcopy-18','--update-section=.BTF='+str(out/'native.btf'),out/'image',out/'typed-image'])
 run('disassemble',['llvm-dis-18',out/'bpf-prepared.bc','-o',out/'original.ll'])
 original=(out/'original.ll').read_text()
 assert all(re.search(r'^@'+n+r' = .*global i1 ',original,re.M)for n in names)
 assert all(re.search(r'!DIGlobalVariable\(name: "'+n+r'"[^\n]*isLocal: false',original)for n in names)
 for case in ['external','wrong-linkage','checksum','scope','escape','volatile','duplicate-declaration']:
  text=original;expected=names
  if case=='wrong-linkage':
   text,n=re.subn(r'(!DIGlobalVariable\(name: "ordinary",)',r'\1 linkageName: "another_symbol",',text);assert n==1;expected=names-{'ordinary'}
  if case=='checksum':text=re.sub(r'checksum: "[0-9a-f]{32}"','checksum: "'+('d'*32)+'"',text);expected=set()
  if case=='scope':
   scope=re.search(r'^!(\d+) = distinct !DISubprogram\(',text,re.M)[1]
   text,n=re.subn(r'(!DIGlobalVariable\(name: "ordinary"[^\n]*scope: )!\d+',r'\g<1>!'+scope,text);assert n==1;expected=names-{'ordinary'}
  if case=='escape':text+='\ndeclare void @sink(ptr)\ndefine void @escape(){\n'+''.join('call void @sink(ptr @'+n+')\n'for n in sorted(names))+'ret void\n}\n';expected=set()
  if case=='volatile':text=text.replace('load i1,','load volatile i1,').replace('store i1 ','store volatile i1 ');expected=set()
  if case=='duplicate-declaration':
   line=next(l for l in text.splitlines()if l.startswith('@ordinary = '));text+='\n'+line.replace('@ordinary = ','@ordinary_duplicate = ',1)+'\n';expected=names-{'ordinary'}
  src=out/(case+'.ll');src.write_text(text);run(case+'-verify',['opt-18','-passes=verify',src,'-disable-output'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   q=run(case+'-'+arm,[tool.resolve(),src,out/'typed-image',out/(case+'-'+arm+'.bc')]);bindings=json.loads(q.stdout)
   bound={x['symbol']for x in bindings if x.get('encoded_value')and x['status']=='typed kernel symbol'}
   assert bound==(expected if arm=='after'else set()),(case,arm,bound,expected,bindings)
   summary.append(dict(case=case,arm=arm,bound=len(bound),checked_loads=sum(x.get('checked_loads',0)for x in bindings),widened_stores=sum(x.get('widened_stores',0)for x in bindings)))
   if arm=='after'and case=='external':
    run('external-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',out/(case+'-'+arm+'.bc'),'-o',out/'external.o'])
    # Each widened store is rechecked by the normal field-authority reader.
    table=out/'fields.tsv';run('external-writers',[a.fields.resolve(),'--input',out/(case+'-'+arm+'.bc'),'--btf',out/'typed-image','--table',out/'scalar.tsv','--report',out/'sites.tsv','--load-table',table])
    import csv
    rows=list(csv.DictReader(table.open(),delimiter='\t'))
    assert {x['function']for x in rows}=={'set_'+n for n in names}|{'main'},rows
    assert all(x['offset']=='0'and x['size']=='1'for x in rows)
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Host controls of access placement and conservative word identification."""
import argparse,gzip,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work/controls';w.mkdir(exist_ok=True)
env=dict(os.environ,EBPFOS_TYPE_BTF=json.load(gzip.open(out/'identity.json.gz'))['image']+'/vmlinux')
tests=[('load',8,True,'i64 %index','load volatile i64, ptr %p',1),
 ('store',8,True,'i64 %index','store volatile i64 9, ptr %p',1),
 ('larger',16,True,'i64 %index','load i64, ptr %p',0),
 ('private',8,False,'i64 %index','load i64, ptr %p',0),
 ('constant',8,True,'i64 0','load i64, ptr %p',0),
 ('atomic',8,True,'i64 %index','load atomic i64, ptr %p seq_cst, align 8',0),
 ('escape',8,True,'i64 %index','load i64, ptr %p',0),
 ('early',8,True,'i64 %index','load volatile i64, ptr %p',1)]
rows=[]
for name,size,ksym,index,access,expected in tests:
 source='@g = external global '+('i64' if size==8 else '[2 x i64]')+(', section ".ksyms"' if ksym else '')+'\ndeclare void @escape(ptr)\n'
 source+='define i64 @worker(i64 %index, i1 %skip) {\n%p = getelementptr i64, ptr @g, '+index+'\n'
 if name=='early':source+='br i1 %skip, label %exit, label %read\nread:\n'
 if name=='escape':source+='call void @escape(ptr %p)\n'
 source+=('' if name=='store' else '%value = ')+access+'\nret i64 '+('9' if name=='store' else '%value')+'\n'
 if name=='early':source+='exit:\nret i64 7\n'
 source+='}\n';(w/(name+'.ll')).write_text(source)
 args=['opt-18','-load-pass-plugin='+str(out/'work/word.so'),'-passes=proto-global-word-checks,verify',str(w/(name+'.ll')),'-S','-o',str(w/(name+'-after.ll'))]
 result=subprocess.run(args,env=env,capture_output=True);assert result.returncode==0,(name,result.stderr.decode());d=json.loads(result.stdout);assert d['word_checks']==expected,(name,d)
 after=(w/(name+'-after.ll')).read_text()
 if expected:
  assert 'ret i64 -34' in after and 'global.word.outside = icmp ne i64 %index, 0' in after
  assert 'getelementptr i64, ptr @g, i64 %index' not in after
  assert ('volatile' in after)==('volatile' in source)
  if name=='early':assert after.index('br i1 %skip')<after.index('global.word.outside')
 second=subprocess.run(['opt-18','-load-pass-plugin='+str(out/'work/word.so'),'-passes=proto-global-word-checks,verify',str(w/(name+'-after.ll')),'-disable-output'],env=env,capture_output=True);assert second.returncode==0 and json.loads(second.stdout)['word_checks']==0
 rows.append(dict(case=name,checks=expected,idempotent=True))
(out/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print(len(rows),'host controls pass')

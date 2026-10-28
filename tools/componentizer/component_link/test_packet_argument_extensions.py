#!/usr/bin/env python3
"""Private compiled packets retain narrow inputs across independent BPF ABIs."""
import argparse,ctypes,hashlib,json,subprocess,tempfile
from pathlib import Path
from tools.componentizer.component_link.test_compiled_argument_extensions import source

def packet_source(width,extension,mode):
 caller,provider=source(width,extension);ty='i'+str(width)
 if mode=='register':
  descriptor='r1;0:i64;';word=' %word = ptrtoint ptr %p to i64\n';decl=ty+' '+extension+', ptr nocapture readonly';args=ty+' '+extension+' %narrow, ptr nocapture readonly %packet'
 else:
  descriptor='r0;1:'+ty+('z'if extension=='zeroext'else's')+';';word=' %word = '+('zext'if extension=='zeroext'else'sext')+' '+ty+' %narrow to i64\n';decl='ptr, ptr nocapture readonly';args='ptr %p, ptr nocapture readonly %packet'
 caller=caller.replace(' %result = call i64 @provider(ptr %p, '+ty+' '+extension+' %narrow)',' %packet = alloca [1 x i64], align 8\n'+word+' store i64 %word, ptr %packet, align 8\n %result = call i64 @provider('+args+') #0')
 caller=caller.replace('i64 @provider(ptr, '+ty+' '+extension+')','i64 @provider('+decl+') #0')+'\nattributes #0 = { "ebpfos.scalar-tail"="'+descriptor+'" }\n'
 return caller,provider

def main():
 p=argparse.ArgumentParser();p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[];pairs=0
 with tempfile.TemporaryDirectory(prefix='packet-extensions-')as tmp:
  w=Path(tmp)
  def run(args):
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert not r.returncode,(args,r.stdout,r.stderr);return r
  def link(name,caller,provider,accept,tool=None,compiled=True):
   d=w/name;d.mkdir()
   for n,s in [('caller',caller),('provider',provider)]:
    (d/(n+'.ll')).write_text(s);run(['llvm-as-18',d/(n+'.ll'),'-o',d/(n+'.bc')])
   symbol='zz_provider'if '@zz_provider'in provider else'provider';(d/'members').write_text(symbol+'\nroot\n');(d/'units').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   args=[(tool or a.linker).resolve(),'--units',d/'units','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph']
   if compiled:args+=['--compiled-units']
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert(not r.returncode)==accept,(name,r.stdout,r.stderr);checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:run(['opt-18','-passes=verify',d/'linked.bc','-disable-output'])
   return d
  for width in [1,8,16,32,63]:
   for ext in ['signext','zeroext']:
    for mode in ['register','tail']:
     caller,provider=packet_source(width,ext,mode);name=f'{width}-{ext}-{mode}'
     link(name+'-before',caller,provider,False,a.previous_linker);d=link(name,caller,provider,True)
     run(['llvm-diff-18',d/'provider.bc',d/'linked.bc','provider'])
     text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout;assert 'inttoptr'not in text and 'ebpfos.scalar-tail'not in text
     for arm in ['provider','linked']:run(['llc-18','-mcpu=v3','-filetype=asm',d/(arm+'.bc'),'-o',d/(arm+'.s')])
     def body(arm):return(d/(arm+'.s')).read_text().split('provider:',1)[1].split('.Lfunc_end',1)[0]
     assert body('provider')==body('linked');checks[-1].update(provider_body_equal=True,provider_bpf_sha256=hashlib.sha256(body('provider').encode()).hexdigest())
     mask=(1<<width)-1;sign=(1<<(width-1))if ext=='signext'else 0
     harness='''extern unsigned long root(unsigned long *, unsigned long);
int main(void){for(unsigned long i=0;i<1025;++i){unsigned long raw=i*18446744073709551557UL,old=i*170000003UL,value=old,bits=raw&MASKUL,expected=(bits^SIGNUL)-SIGNUL;if(root(&value,raw)!=old+expected||value!=old+1)return 1;}return 0;}
'''.replace('MASK',str(mask)).replace('SIGN',str(sign))
     (d/'oracle.c').write_text(harness);run(['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=1025
     target=a.out/name;target.mkdir()
     for n in ['caller.ll','provider.ll','oracle.c','provider.s','linked.s']:(target/n).write_bytes((d/n).read_bytes())
  for mode in ['register','tail']:
   c,b=packet_source(8,'zeroext',mode);name='refuse-'+mode+'-'
   link(name+'native-target',c.replace('"bpf"','"x86_64-pc-linux-gnu"'),b.replace('"bpf"','"x86_64-pc-linux-gnu"'),False)
   link(name+'provider-opposite',c,b.replace('i8 %value','i8 signext %value',1),False)
   link(name+'provider-new-promise',c.replace('i8 zeroext','i8').replace('1:i8z;','1:i8;'),b.replace('i8 %value','i8 zeroext %value',1),False)
   link(name+'result-contract',c.replace('i64 @provider','zeroext i64 @provider'),b,False)
   link(name+'source-layout',c,b.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
   link(name+'source-width',c,b.replace('name: "value", size: 8','name: "value", size: 16'),False)
   link(name+'capture',c.replace(' %result = call',' call void @escape(ptr %packet)\n %result = call')+'\ndeclare void @escape(ptr)\n',b,False)
   link(name+'duplicate-store',c.replace(' %result = call',' store i64 0, ptr %packet\n %result = call'),b,False)
   link(name+'volatile',c.replace('store i64 %word','store volatile i64 %word'),b,False)
   link(name+'address-escape',c+'\n@escaped = global ptr @provider\n',b,False)
   link(name+'native-import',c.replace(') #0\n\n!llvm',') #0 section ".ksyms"\n\n!llvm'),b,False)
   link(name+'ordinary-mode',c,b,False,compiled=False)
   fullc,fullb=packet_source(63,'zeroext',mode);fullc=fullc.replace('i63','i64').replace(' %narrow = trunc i64 %raw to i64',' %narrow = add i64 %raw, 0').replace(' %word = zext i64 %narrow to i64',' %word = add i64 %narrow, 0').replace('name: "value", size: 63','name: "value", size: 64');fullb=fullb.replace('i63','i64').replace('%wide = zext i64 %value to i64','%wide = add i64 %value, 0').replace('name: "value", size: 63','name: "value", size: 64');link(name+'full-width',fullc,fullb,False)
   # Provider-before-caller and caller-before-provider use the same proof.
   link(mode+'-reverse-order',c.replace('@provider','@zz_provider'),b.replace('@provider','@zz_provider'),True)
  result=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0);(a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='checks'}))

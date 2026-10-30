"""Keep existing ksym calls distinct from same-named compiled source bodies."""

from pathlib import Path

import argparse,json,re,subprocess

commands=[]

cases=[]

def run(label,args,fail=False):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2))
 assert (q.returncode!=0)==fail,(label,q.returncode,q.stderr)
 return q.stdout


def main():
    global a, arm, collision, d, essential, expected_fail, imports, k, line, members, name, p, part, provider, s, source, symbol, text
    p=argparse.ArgumentParser()
    p.add_argument('--before',type=Path,help='optional retained baseline linker')
    for k in ['after','out']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,source,provider,collision in [
     ('plain','extern long primitive(long) __attribute__((section(".ksyms"))); long root(long x){return primitive(x);}','long primitive(long x){return x+19;}',True),
     ('reverse','extern long zprimitive(long) __attribute__((section(".ksyms"))); long root(long x){return zprimitive(x);}','long zprimitive(long x){return x+19;}',True),
     ('source-call','extern long primitive(long); long root(long x){return primitive(x);}','long primitive(long x){return x+19;}',False),
     ('prototype','extern long primitive(long,long) __attribute__((section(".ksyms"))); long root(long x){return primitive(x,x);}','long primitive(long x){return x+19;}',True),
     ('existing-flavor','extern long primitive___custom(long) __attribute__((section(".ksyms"))); long root(long x){return primitive___custom(x);}','long primitive___custom(long x){return x+19;}',True),
     ('trailing-underscore','extern long primitive_(long) __attribute__((section(".ksyms"))); long root(long x){return primitive_(x);}','long primitive_(long x){return x+19;}',True),
     ('literal-tag','extern long literal___tail_(long) __attribute__((section(".ksyms"),btf_decl_tag("ksym:name:literal___tail_"),btf_decl_tag("test:preserved"))); long root(long x){return literal___tail_(x);}','long literal___tail_(long x){return x+19;}',True),
     ('parameter-debug','extern long primitive(long value) __attribute__((section(".ksyms"))); long root(long x){return primitive(x);}','long primitive(long x){return x+19;}',True),
     ('retained-source','extern long primitive(long) __attribute__((section(".ksyms"))); extern long wrapper(long); long root(long x){return primitive(x)+wrapper(x);}','long primitive(long x){return x+19;} long wrapper(long x){return primitive(x);}',True),
     ('no-provider','extern long primitive(long) __attribute__((section(".ksyms"))); long root(long x){return primitive(x);}','long other(long x){return x+19;}',False),
    ]:
     d=a.out/name;d.mkdir(exist_ok=True)
     for part,text in [('caller',source),('provider',provider)]:
      (d/(part+'.c')).write_text(text);run(name+'-'+part,['clang-18','-O1','-fno-inline','-g','-target','bpf','-emit-llvm','-c',d/(part+'.c'),'-o',d/(part+'.bc')])
     symbol=re.search(r'long (\w+)\(',provider)[1];members=['root',symbol]+(['wrapper']if name=='retained-source'else[]);
     if name=='retained-source':
      (d/'wrapper.c').write_text('extern long primitive(long); long wrapper(long x){return primitive(x);}')
      (d/'provider.c').write_text('long primitive(long x){return x+19;}')
      for part in ['provider','wrapper']:run(name+'-'+part+'-split',['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',d/(part+'.c'),'-o',d/(part+'.bc')])
     (d/'members').write_text('\n'.join(members)+'\n');(d/'units.tsv').write_text('function\tunit\nroot\tcaller.bc\n'+''.join(s+'\t'+('wrapper.bc'if s=='wrapper'else'provider.bc')+'\n'for s in members[1:]))
     for arm in (['before','after'] if a.before else ['after']):
      expected_fail=(name=='prototype'and arm=='before')
      run(name+'-'+arm,[getattr(a,arm).resolve(),'--compiled-units','--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/(arm+'.bc'),'--graph',d/(arm+'.tsv')],fail=expected_fail)
      if expected_fail:continue
      text=run(name+'-'+arm+'-ir',['llvm-dis-18',d/(arm+'.bc'),'-o','-']);(d/(arm+'.ll')).write_text(text);run(name+'-'+arm+'-verify',['opt-18','-passes=verify',d/(arm+'.bc'),'-disable-output']);run(name+'-'+arm+'-obj',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
      imports=[line for line in text.splitlines()if line.startswith('declare ')and'section ".ksyms"'in line]
      assert bool(imports)==(arm=='after'and collision or name=='no-provider'),(name,arm,imports)
      if arm=='after'and collision:
       essential=symbol if name=='literal-tag' else symbol.split('___')[0];assert any('@'+essential+'___ebpfos_link_import('in line for line in imports),(name,imports)
       if name=='literal-tag':assert '!"ksym:name:literal___tail_"' in text and '!"test:preserved"' in text
       if name=='trailing-underscore':assert '!"ksym:name:primitive_"' in text
       if name=='retained-source':assert re.search(r'call[^\n]*@primitive\(',text),text
     cases.append(dict(case=name,passed=True))
    (a.out/'summary.json').write_text(json.dumps(dict(controls=len(cases),cases=cases),indent=2))
    print(len(cases),'namespace controls pass')

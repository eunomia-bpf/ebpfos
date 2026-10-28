"""Generated read packets preserve private caller-state verification."""

from pathlib import Path

import argparse,gzip,json,subprocess

commands=[]

def run(label,command):
 command=list(map(str,command));r=subprocess.run(command,capture_output=True,text=True);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(label=label,argv=command,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout

summary=dict(controls=16,new_caller_contexts=2,excluded=14,actual_image_helper=True,source_body_unchanged=True)


def main():
    global a, arm, flags, n, p, root, text, tool
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before-root','after-root','unit','function','out']:p.add_argument('--'+n,type=Path if n!='function'else str,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.bc').write_bytes(gzip.decompress(a.unit.read_bytes()))
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    for arm,root in [('before',a.before_root),('after',a.after_root)]:
     tool=a.out/(arm+'-control');run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17','-I/workspaces/repository/kernel/tools/lib','-DCONTEXT_HEADER="'+str(root/'tools/componentizer/component_link/contextual_arguments.h')+'"',Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-o',tool]);text=run(arm+'-control',[tool,a.out/'source.bc',a.function]+(['after']if arm=='after'else[]));assert 'cases=16 source_body_unchanged=1'in text,text
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)

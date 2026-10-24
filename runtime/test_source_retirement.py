"""Retiring one code owner preserves globals and other resident contracts."""
import argparse,csv,gzip,json,resource,shlex,shutil,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 w=a.work.resolve();out=a.out.resolve();w.mkdir();out.mkdir(parents=True)
 root=Path(__file__).resolve().parents[1];commands=[]
 include=w/'include'
 for name in ['runtime/host/source_compatibility.h','tools/componentizer/effects/contract.h']:
  path=include/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,path)
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 def run(argv):
  q=subprocess.run(list(map(str,argv)),cwd=w,capture_output=True,text=True)
  commands.append(dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr))
  (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
  if q.returncode:
   for path in w.iterdir():
    if path.suffix in ['.c','.bc','.cpp','.json']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
  q.check_returncode();return q.stdout
 inputs=[]
 for name,mask in [('global',7),('narrow',1),('middle',3),('wide',15)]:
  source=w/(name+'.c');bc=w/(name+'.bc');effects=w/(name+'.json')
  source.write_text('struct state {unsigned value;};\nvoid first(struct state *p,unsigned v){p->value=v&'+str(mask)+';}\n')
  run(['clang-18','-O1','-g','-Xclang','-disable-llvm-passes','-emit-llvm','-c',source,'-o',bc])
  run(['opt-18','-passes=sroa,mem2reg,simplifycfg',bc,'-o',bc])
  run([a.reader,'--input',bc,'--function','first','--shared-state','--linux-primitives','--output',effects])
  inputs.append(effects)
 harness=w/'retirement.cpp';harness.write_text(r'''
#include "runtime/host/source_compatibility.h"
#include <cassert>
#include <iostream>
int main(int argc,char **argv){
 assert(argc==5);using R=RtSourceCompatibility;
 auto old=R::read(argv[1]),narrow=R::read(argv[2]),middle=R::read(argv[3]),wide=R::read(argv[4]);
 R registry;registry.baseline({"first",old});registry.baseline({"second",old});
 std::cout<<"case,passed,compared_versions,removed_contracts\n";
 auto check=[&](const char *name,const std::vector<R::Member> &members,bool expected,unsigned count,unsigned removed=0){
  std::string reason;unsigned compared=0;int error=registry.check(members,reason,compared);
  if((!error)!=expected || compared!=count)std::cerr<<name<<": errno="<<error<<" reason="<<reason<<" compared="<<compared<<" expected="<<count<<"\n";
  assert((!error)==expected && compared==count);
  std::cout<<name<<",1,"<<compared<<","<<removed<<"\n";
 };
 check("global-containment",{{"first",middle}},true,1);
 registry.published({{"first",narrow}},"old-code");
 check("resident-conflict",{{"first",middle}},false,2);
 assert(!registry.retire("absent"));check("unknown-owner-retains-contract",{{"first",middle}},false,2);
 assert(!registry.retire(""));check("global-owner-cannot-retire",{{"first",middle}},false,2);
 assert(registry.retire("old-code")==1);check("released-owner-unblocks-subset",{{"first",middle}},true,1,1);
 check("baseline-still-refuses-wider-write",{{"first",wide}},false,1);
 registry.published({{"first",narrow},{"second",narrow}},"batch-code");
 assert(registry.retire("batch-code")==2);check("whole-batch-retired",{{"first",middle},{"second",middle}},true,2,2);
 registry.published({{"first",narrow}},"generation-one");registry.published({{"first",middle}},"generation-two");
 assert(registry.retire("generation-one")==1);check("other-generation-remains",{{"first",old}},false,2,1);
 assert(registry.retire("generation-two")==1);check("last-generation-released",{{"first",old}},true,1,1);
 assert(!registry.retire("generation-two"));check("repeat-retirement-is-empty",{{"first",old}},true,1);
 registry.published({{"first",narrow}});assert(!registry.retire(""));
 check("untracked-native-contract-retained",{{"first",middle}},false,2);
}
''')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--ldflags','--system-libs','--libs','support'],text=True))
 run(['clang++-18','-O2','-std=c++17','-I'+str(include),'-I/usr/lib/llvm-18/include',harness,*flags,'-o',w/'retirement'])
 result=run([w/'retirement',*inputs]);(out/'results.csv').write_text(result)
 for path in w.iterdir():
  if path.suffix in ['.c','.bc','.cpp','.json']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 print(json.dumps(dict(controls=len(list(csv.DictReader(result.splitlines()))),kvm_runs=0)))


if __name__=='__main__':main()

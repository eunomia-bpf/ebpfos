"""Retiring one code owner preserves globals and other resident contracts."""
import argparse,csv,gzip,json,resource,shlex,shutil,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--shared',action='store_true',help='also check persistence, independent processes and serialized publications')
 a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 w=a.work.resolve();out=a.out.resolve();w.mkdir();out.mkdir(parents=True)
 root=Path(__file__).resolve().parents[2];commands=[]
 include=w/'include'
 # The shared comparator includes the source resolver and sibling headers.
 shutil.copytree(root/'tools/componentizer',include/'tools/componentizer',
                 ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
 for name in ['runtime/link/host/source_compatibility.h','runtime/link/host/source_registry.h','tools/componentizer/effects/contract.h']:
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
#include "runtime/link/host/source_compatibility.h"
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
 // Serialization must preserve every contract, owner and nested field while
 // avoiding the extra whole-registry copy on the controller's save path.
 std::string bytes;llvm::raw_string_ostream output(bytes);registry.writeSnapshot(output);output.flush();
 auto parsed=llvm::json::parse(bytes);assert(parsed && *parsed==registry.snapshot());
 R restored;restored.restore(std::move(*parsed));assert(restored.snapshot()==registry.snapshot());
 std::string reason;unsigned compared=0;
 assert(restored.check({{"first",middle}},reason,compared)==-EPROTOTYPE && compared==2);
 std::cout<<"streamed-registry-preserves-contracts,1,"<<compared<<",0\n";
 bytes.clear();registry.writeEncodedSnapshot(output);output.flush();
 auto encoded=llvm::json::parse(bytes);assert(encoded);
 R compact;compact.restore(*encoded,true);assert(compact.snapshot()==registry.snapshot());
 assert(compact.check({{"first",middle}},reason,compared)==-EPROTOTYPE&&compared==2);
 std::cout<<"encoded-registry-preserves-contracts,1,"<<compared<<",0\n";
 (*encoded->getAsArray())[0].getAsObject()->operator[]("effects_json")="{";
 bool refused=false;try{compact.restore(std::move(*encoded),true);}catch(const std::exception &){refused=true;}
 assert(refused&&compact.snapshot()==registry.snapshot());
 std::cout<<"malformed-encoded-contract-refuses,1,0,0\n";
}
''')
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--ldflags','--system-libs','--libs','support'],text=True))
 run(['clang++-18','-O2','-pthread','-std=c++17','-I'+str(include),'-I/usr/lib/llvm-18/include',harness,*flags,'-o',w/'retirement'])
 result=run([w/'retirement',*inputs]);(out/'results.csv').write_text(result)
 if a.shared:
  shared=w/'shared.cpp';shared.write_text(r'''
#include "runtime/link/host/source_registry.h"
#include <cassert>
#include <sys/wait.h>
#include <iostream>
int main(int argc,char **argv){
 assert(argc==6);using R=RtSourceCompatibility;
 auto old=R::read(argv[1]),narrow=R::read(argv[2]),middle=R::read(argv[3]);
 std::string directory=argv[5];std::cout<<"case,passed,compared_versions,removed_contracts\n";
 {RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
  r.baseline({"first",old});r.published({{"first",narrow}},"first-controller");leases.push_back({"first-controller","same-name","program",{41}});shared.save(r,leases);}
 // A prior controller's format-1 snapshot must retain both the global and
 // resident contract when the new reader imports it.
 {auto state=R::read(directory+"/state.json");auto *object=state.getAsObject();assert(object->getInteger("format")==2);
  for(auto &row:*object->getArray("contracts")){auto *entry=row.getAsObject();auto value=llvm::json::parse(*entry->getString("effects_json"));assert(value);
   (*entry)["effects"]=std::move(*value);entry->erase("effects_json");}
  (*object)["format"]=1;std::ofstream(directory+"/state.json")<<llvm::formatv("{0}",state).str();}
 pid_t child=fork();assert(child>=0);
 if(!child){RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
  r.baseline({"first",old});std::string reason;unsigned count=0;
  assert(r.check({{"first",middle}},reason,count)==-EPROTOTYPE&&count==2);
  assert(leases.size()==1&&leases[0].ids==std::set<unsigned>{41});_exit(0);}
 int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
 std::cout<<"legacy-registry-retains-resident,1,2,0\n";
 std::cout<<"independent-controller-refuses-resident-conflict,1,2,0\n";
 {RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
  r.baseline({"first",old});std::string reason;unsigned count;
  assert(r.check({{"first",middle}},reason,count)==-EPROTOTYPE&&count==2);
  std::cout<<"repeated-baseline-retains-resident,1,2,0\n";
  bool refused=false;try{r.baseline({"first",narrow});}catch(const std::exception &){refused=true;}assert(refused);
  std::cout<<"different-global-baseline-refused,1,0,0\n";
  assert(r.retire("first-controller")==1);leases.clear();shared.save(r,leases);}
 {RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
  std::string reason;unsigned count;assert(!r.check({{"first",middle}},reason,count)&&count==1);
  std::cout<<"retired-contract-absent-in-next-controller,1,1,1\n";}
 std::vector<pid_t> children;
 for(unsigned i=0;i<16;++i){auto pid=fork();assert(pid>=0);if(!pid){
   RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
   std::string reason;unsigned count;assert(!r.check({{"first",narrow}},reason,count));
   auto owner="publisher-"+std::to_string(i);r.published({{"first",narrow}},owner);leases.push_back({owner,"same-name","program",{i+100}});shared.save(r,leases);_exit(0);
  }children.push_back(pid);}
 for(auto pid:children)assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status));
 child=fork();assert(child>=0);
 if(!child){RtSharedSourceRegistry shared(directory);_exit(0);}
 assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status));
 {RtSharedSourceRegistry shared(directory);R r;std::vector<RtSourceLease> leases;shared.load(r,leases);
  std::string reason;unsigned count;assert(!r.check({{"first",narrow}},reason,count)&&count==17&&leases.size()==16);
  assert(r.check({{"first",middle}},reason,count)==-EPROTOTYPE&&count==2);
  std::cout<<"sixteen-concurrent-publications-preserved,1,17,0\n";
  std::cout<<"dead-mutex-owner-recovers-retained-contracts,1,17,0\n";
  std::ofstream(directory+"/state.json")<<"{";
  bool refused=false;try{shared.load(r,leases);}catch(const std::exception &){refused=true;}assert(refused);
  std::cout<<"corrupt-registry-refuses,1,0,0\n";}
}
''')
  run(['clang++-18','-O2','-pthread','-std=c++17','-I'+str(include),'-I/usr/lib/llvm-18/include',shared,*flags,'-o',w/'shared'])
  shared_result=run([w/'shared',*inputs,w/'registry']);(out/'shared-results.csv').write_text(shared_result)
 for path in w.iterdir():
  if path.suffix in ['.c','.bc','.cpp','.json']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 print(json.dumps(dict(controls=len(list(csv.DictReader(result.splitlines()))),shared_controls=len(list(csv.DictReader(shared_result.splitlines()))) if a.shared else 0,kvm_runs=0)))


if __name__=='__main__':main()

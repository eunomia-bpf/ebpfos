// SPDX-License-Identifier: GPL-2.0-only
// Compare metadata availability and real frozen-name interface retention.
#include "../../tools/componentizer/btf/btf_model.h"
#include <bpf/libbpf.h>
#include <fstream>
#include <iostream>
#include <set>
#include <string>
using namespace llvm;
static std::set<std::string> contracts(e2::BtfModel &m,const std::string &name)
{
 std::set<std::string> result;
 auto found=m.functions.find(name);
 if(found==m.functions.end())return result;
 for(auto &r:found->second){
  auto prototype=r.getString("canonical_prototype");auto *versions=r.getObject("type_versions");
  auto id=r.getInteger("btf_id");
  if(!prototype||!versions||!id)throw std::runtime_error("missing interface metadata");
  result.insert(prototype->str()+e2::canonical(json::Object(*versions))+std::to_string(btf_vlen(m.type(*id))));
 }
 return result;
}
static std::string differences(e2::BtfModel &a,e2::BtfModel &b,const std::string &name)
{
 std::map<std::string,std::set<std::string>> left,right;
 auto collect=[&](e2::BtfModel &m,auto &out){
  for(auto &r:m.functions.at(name)){
   out["prototype"].insert(r.getString("canonical_prototype")->str());
   for(auto &entry:*r.getObject("type_versions"))out[entry.first.str()].insert(e2::canonical(entry.second));
   out["linkage"].insert(std::to_string(btf_vlen(m.type(*r.getInteger("btf_id")))));
  }
 };
 collect(a,left);collect(b,right);std::set<std::string> keys;
 for(auto &v:left)keys.insert(v.first);for(auto &v:right)keys.insert(v.first);
 std::string result="differs:";for(auto &key:keys)if(left[key]!=right[key])result+=" "+key;
 return result;
}
static std::pair<unsigned,unsigned> tables(const char *path)
{
 btf *b=btf__parse(path,nullptr);if(libbpf_get_error(b))throw std::runtime_error("cannot parse native image");
 unsigned variables=0,callable=0;
 for(unsigned i=1;i<btf__type_cnt(b);++i){
  auto *v=btf__type_by_id(b,i);if(!btf_is_var(v))continue;++variables;
  int id=btf__resolve_type(b,v->type);if(id<=0)continue;
  auto *r=btf__type_by_id(b,id);if(!btf_is_struct(r))continue;
  auto *members=btf_members(r);bool methods=false;
  for(unsigned j=0;j<btf_vlen(r);++j){
   int pi=btf__resolve_type(b,members[j].type);if(pi<=0)continue;
   auto *p=btf__type_by_id(b,pi);if(!btf_is_ptr(p))continue;
   int fi=btf__resolve_type(b,p->type);if(fi<=0)continue;
   if(btf_is_func_proto(btf__type_by_id(b,fi)))methods=true;
  }
  callable+=methods;
 }
 btf__free(b);return {variables,callable};
}
int main(int argc,char **argv)try{
 if(argc!=6){std::cerr<<"old-vmlinux new-vmlinux cohorts.json summary.csv changed.csv\n";return 2;}
 e2::BtfModel before(argv[1]),after(argv[2]);auto cohorts=e2::readJson(argv[3]);
 auto *object=cohorts.getAsObject();if(!object)throw std::runtime_error("expected cohort object");
 std::ofstream out(argv[4]),changes(argv[5]);
 out<<"cohort,names,before_present,after_present,unchanged_interfaces,lost,changed,gained,scope\n";
 changes<<"cohort,function,before_present,after_present,reason\n";
 unsigned bad=0;
 for(auto &entry:*object){
  auto *names=entry.second.getAsArray();if(!names)throw std::runtime_error("expected name array");
  unsigned old=0,next=0,same=0,lost=0,changed=0,gained=0;
  for(auto &value:*names){
   auto n=value.getAsString();if(!n)throw std::runtime_error("expected function name");
   auto a=contracts(before,n->str()),b=contracts(after,n->str());old+=!a.empty();next+=!b.empty();
   if(!a.empty()&&a==b)++same;
   if(!a.empty()&&b.empty()){++lost;changes<<entry.first.str()<<','<<n->str()<<",1,0,missing function\n";}
   else if(!a.empty()&&a!=b){++changed;changes<<entry.first.str()<<','<<n->str()<<",1,1,"<<differences(before,after,n->str())<<'\n';}
   if(a.empty()&&!b.empty())++gained;
   if(a.empty()&&b.empty())changes<<entry.first.str()<<','<<n->str()<<",0,0,absent in both input images\n";
  }
  bad+=lost+changed;
  out<<entry.first.str()<<','<<names->size()<<','<<old<<','<<next<<','<<same<<','<<lost<<','<<changed<<','<<gained<<",native BTF metadata only; no verifier or binding replay\n";
 }
 auto a=tables(argv[1]),b=tables(argv[2]);
 std::cout<<"VARs "<<a.first<<" -> "<<b.first<<"; structures with direct methods "<<a.second<<" -> "<<b.second<<"; changed or lost frozen interfaces "<<bad<<'\n';
 return bad?1:0;
}catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}

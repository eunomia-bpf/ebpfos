// SPDX-License-Identifier: GPL-2.0-only
// Refresh retained image storage without replacing its nominal type graph.
#include "../btf_image.h"
#include "static_data_identity.h"
#include "global_storage_views.h"
#include "computed_scalar_vars.h"
#include <algorithm>
#include <cstdio>
using namespace ebpfos;
struct Cell { std::string name; unsigned value,bytes,offset,id; };
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  BTF old(argv[1]),fresh(argv[2]);if(!old.data || !fresh.data)return 3;
  unsigned total=btf__type_cnt(old.data),size;
  const void *raw=btf__raw_data(old.data,&size);
  btf *combined=btf__new(raw,size);if(libbpf_get_error(combined))return 4;
  int base=btf__add_btf(combined,fresh.data);if(base<0)return 4;
  raw=btf__raw_data(combined,&size);FILE *temp=tmpfile();if(!temp)return 4;
  if(fwrite(raw,1,size,temp)!=size || fflush(temp))return 4;
  std::string path="/proc/self/fd/"+std::to_string(fileno(temp));BTF both(path.c_str());
  if(!both.data)return 4;
  native_set::StaticDataIdentities locals(argv[1]);std::vector<Cell> cells;
  std::set<std::string> selected;
  std::map<unsigned,std::vector<btf_var_secinfo>> additions;
  std::map<unsigned,std::vector<btf_var_secinfo>> retained;
  std::map<unsigned,unsigned> extents;
  std::map<unsigned,bool> uniqueRecords;
  for(unsigned s=1;s<btf__type_cnt(fresh.data);++s) {
    auto *area=fresh.type(s);if(!btf_is_datasec(area))continue;
    std::string section=fresh.name(s);
    if(section.rfind(".init",0)==0 || section.rfind(".exit",0)==0 ||
        section.rfind(".tdata",0)==0 || section.rfind(".tbss",0)==0 ||
        section.find("percpu")!=std::string::npos)continue;
    auto sections=old.find(BTF_KIND_DATASEC,section);if(sections.size()!=1)continue;
    unsigned sec=sections.front();auto *oldArea=old.type(sec);
    uint64_t extent;
    if(!locals.sectionExtent(section,extent) || extent>UINT32_MAX)continue;
    // Section coordinates are link output, not part of a nominal type ABI.
    // Rebase every retained allocation by exact symbol and extent before
    // admitting new descriptions; never guess a displacement or resize one.
    std::vector<btf_var_secinfo> live;bool valid=true;
    for(unsigned k=0;k<btf_vlen(oldArea);++k) {
      auto c=btf_var_secinfos(oldArea)[k];auto *var=old.type(c.type);uint64_t offset;
      if(!var || !btf_is_var(var) || btf__resolve_size(old.data,var->type)!=c.size ||
          !locals.location(old.name(c.type),section,c.size,offset) ||
          offset>=extent || c.size>extent-offset) {valid=false;break;}
      c.offset=offset;live.push_back(c);
    }
    std::sort(live.begin(),live.end(),[](auto a,auto b){return a.offset<b.offset;});
    for(unsigned k=1;k<live.size();++k)
      if(uint64_t(live[k-1].offset)+live[k-1].size>live[k].offset)valid=false;
    if(!valid)continue;
    retained[sec]=std::move(live);extents[sec]=extent;
    for(unsigned j=0;j<btf_vlen(area);++j) {
      auto c=btf_var_secinfos(area)[j];auto *var=fresh.type(c.type);
      if(!var || !btf_is_var(var))return 5;
      std::string name=fresh.name(c.type);
      if(btf_var(var)->linkage!=BTF_VAR_STATIC || !old.find(BTF_KIND_VAR,name).empty() ||
          fresh.find(BTF_KIND_VAR,name).size()!=1 || selected.count(name) ||
          !locals.matches(name,section,c.offset,c.size) ||
          btf__resolve_size(fresh.data,var->type)!=c.size || fresh.storageDeclTags.count(c.type))continue;
      auto *root=fresh.type(var->type);if(!root)continue;
      unsigned match=0;bool ambiguous=false;
      std::map<unsigned,unsigned> records;
      for(unsigned id:old.find(btf_kind(root),fresh.name(var->type))) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!both.sameGraph(id,base+var->type-1,seen))continue;
        // Equivalent scalar spellings are interchangeable; native record IDs
        // are not. Require one mapping for every record anywhere in the graph.
        for(auto [a,b]:seen) {
          auto *type=both.type(a);
          if(btf_is_struct(type) || btf_is_union(type)) {
            if(!uniqueRecords.count(b)) {
              auto candidates=old.find(btf_kind(type),both.name(b));
              // The current successful graph already proves one mapping.
              // Revisit it only when another nominal record could match.
              unsigned count=candidates.size()==1 ? 1:0;
              if(candidates.size()!=1)for(unsigned candidate:candidates) {
                std::set<std::pair<unsigned,unsigned>> graph;
                if(both.sameGraph(candidate,b,graph) && ++count==2)break;
              }
              uniqueRecords[b]=count==1;
            }
            if(!uniqueRecords[b]){ambiguous=true;break;}
            auto [where,inserted]=records.emplace(b,a);
            if(!inserted && where->second!=a){ambiguous=true;break;}
          }
        }
        if(ambiguous)break;
        if(!match)match=id;
      }
      if(!match || ambiguous)continue;
      bool overlap=false;
      auto overlaps=[&](btf_var_secinfo x) {
        return uint64_t(c.offset)<uint64_t(x.offset)+x.size &&
            uint64_t(x.offset)<uint64_t(c.offset)+c.size;
      };
      for(auto x:retained[sec])overlap|=overlaps(x);
      for(auto x:additions[sec])overlap|=overlaps(x);
      if(overlap || !c.size || c.offset>=extent || c.size>extent-c.offset)continue;
      unsigned id=total+cells.size();cells.push_back({name,match,c.size,c.offset,id});
      additions[sec].push_back({id,c.offset,c.size});selected.insert(name);
      printf("%s\t%u\t%s\t%u\t%u\t%u\n",name.c_str(),id,section.c_str(),c.offset,c.size,match);
    }
  }
  for(auto scalar:native_set::computedScalarVariables(argv[1],old,locals)) {
    auto a=scalar.allocation;
    if(!old.find(BTF_KIND_VAR,a.name).empty() || selected.count(a.name))continue;
    auto sections=old.find(BTF_KIND_DATASEC,a.section);if(sections.size()!=1)continue;
    unsigned sec=sections.front();if(!retained.count(sec))continue;
    auto overlaps=[&](btf_var_secinfo c) {
      return a.offset<uint64_t(c.offset)+c.size && uint64_t(c.offset)<a.offset+a.bytes;
    };
    if(std::any_of(retained[sec].begin(),retained[sec].end(),overlaps) ||
        std::any_of(additions[sec].begin(),additions[sec].end(),overlaps))continue;
    unsigned id=total+cells.size();
    cells.push_back({a.name,scalar.type,unsigned(a.bytes),unsigned(a.offset),id});
    additions[sec].push_back({id,unsigned(a.offset),unsigned(a.bytes)});selected.insert(a.name);
    printf("%s\t%u\t%s\t%llu\t%llu\t%u\n",a.name.c_str(),id,a.section.c_str(),
        (unsigned long long)a.offset,(unsigned long long)a.bytes,scalar.type);
  }
  btf *out=btf__new_empty();if(libbpf_get_error(out))return 5;
  for(unsigned id=1;id<total;++id) {
    auto *type=old.type(id);int added;
    if(btf_is_datasec(type)) {
      added=btf__add_datasec(out,old.name(id).c_str(),extents.count(id)?extents[id]:type->size);
      std::vector<btf_var_secinfo> all;
      if(retained.count(id))all=retained[id];
      else for(unsigned k=0;k<btf_vlen(type);++k)all.push_back(btf_var_secinfos(type)[k]);
      for(auto c:additions[id])all.push_back(c);
      std::sort(all.begin(),all.end(),[](auto a,auto b){return a.offset<b.offset;});
      for(auto c:all)if(btf__add_datasec_var_info(out,c.type,c.offset,c.size)<0)return 5;
    } else added=btf__add_type(out,old.data,type);
    if(added<0 || unsigned(added)!=id)return 5;
  }
  for(auto c:cells)
    if(btf__add_var(out,c.name.c_str(),BTF_VAR_STATIC,c.value)!=int(c.id))return 5;
  if(native_set::describeGlobalStorageViews(out)<0)return 6;
  raw=btf__raw_data(out,&size);FILE *file=fopen(argv[3],"wb");
  if(!file || fwrite(raw,1,size,file)!=size || fclose(file))return 6;
  btf__free(out);btf__free(combined);fclose(temp);return 0;
}

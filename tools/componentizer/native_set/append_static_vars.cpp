// SPDX-License-Identifier: GPL-2.0-only
// Refresh retained image storage without replacing its nominal type graph.
#include "../btf_image.h"
#include "static_data_identity.h"
#include "global_storage_views.h"
#include "computed_scalar_vars.h"
#include "source_scalar_vars.h"
#include "flexible_storage_extent.h"
#include "finalize_btf.h"
#include <algorithm>
#include <cstdio>
#include "llvm/IR/Operator.h"
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf/btf_storage_types.h"
#include "diagnostic_native_contracts.h"
using namespace ebpfos;
struct Cell { std::string name; unsigned value,bytes,offset,id,linkage=BTF_VAR_STATIC; bool encoded=false;
  std::vector<ebpfos::native_set::SourceStorageType> shape; std::string encodedSource; };
int main(int argc,char **argv) {
  if(argc==4 && StringRef(argv[1])=="--diagnostic-native-contracts")
    return diagnosticNativeContracts(argv[2],argv[3]);
  bool freshStorage=argc>=5 && llvm::StringRef(argv[4])=="--fresh-storage";
  bool retainedStorage=argc>=5 && llvm::StringRef(argv[4])=="--retained-storage";
  llvm::StringRef sourceStorage=argc==6?argv[5]:"";
  if(argc<4 || argc>6 || (argc>=5 && !freshStorage && !retainedStorage) ||
      (argc==6 && (!sourceStorage.consume_front("--source-storage=") || sourceStorage.empty())))return 2;
  // Fresh detached BTF has not yet been attached to the ELF. Complete it
  // against that actual ELF, then finalize before any numeric ID is resolved.
  // The legacy attached-image invocation remains unchanged.
  // Both link paths consume the new machine ELF for allocation identity.
  // Retained metadata keeps its original numeric IDs, including prototypes.
  BTF old(freshStorage || retainedStorage?argv[2]:argv[1]),fresh(argv[2]);if(!old.data || !fresh.data)return 3;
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
  std::map<std::string,unsigned> newSections;
  for(unsigned s=1;s<btf__type_cnt(fresh.data);++s) {
    auto *area=fresh.type(s);if(!btf_is_datasec(area))continue;
    std::string section=fresh.name(s);
    if(section.rfind(".init",0)==0 || section.rfind(".exit",0)==0 ||
        section.rfind(".tdata",0)==0 || section.rfind(".tbss",0)==0 ||
        section.find("percpu")!=std::string::npos)continue;
    auto sections=old.find(BTF_KIND_DATASEC,section);
    if(sections.size()>1) {
      if(retainedStorage) {
        for(unsigned sec:sections) {retained[sec]={};extents[sec]=0;}
        fprintf(stderr,"omitted ambiguous retained section %s\n",section.c_str());
      }
      continue;
    }
    uint64_t extent;
    if(!locals.sectionExtent(section,extent) || extent>UINT32_MAX) {
      if(retainedStorage && !sections.empty()) {
        unsigned sec=sections.front();
        retained[sec]={};extents[sec]=0;
        fprintf(stderr,"omitted unresolved retained section %s\n",section.c_str());
      }
      continue;
    }
    // Original images can retain nominal types without allocation sections.
    // Share the same final section emitter used by recovered scalar storage.
    unsigned sec;
    if(sections.empty()) {
      auto [where,inserted]=newSections.try_emplace(section,UINT32_MAX-newSections.size());
      sec=where->second;
    } else sec=sections.front();
    auto *oldArea=sections.empty()?nullptr:old.type(sec);
    // Section coordinates are link output, not part of a nominal type ABI.
    // Rebase every retained allocation by exact symbol and extent before
    // admitting new descriptions; never guess a displacement or resize one.
    std::vector<btf_var_secinfo> live;bool valid=true;
    for(unsigned k=0;oldArea && k<btf_vlen(oldArea);++k) {
      auto c=btf_var_secinfos(oldArea)[k];auto *var=old.type(c.type);uint64_t offset;
      if(!var || !btf_is_var(var) || !native_set::allocatedStorageExtent(old,var->type,c.size)) {
        if(retainedStorage)continue;
        valid=false;break;
      }
      // Linking or symbol stripping can leave a BTF VAR without ELF identity.
      // Remove only its allocation description, preserving nominal/function IDs.
      // An orphan VAR grants no persistent storage binding. Never infer absence
      // from stripped symbols, ambiguity, a changed extent or another section.
      if(retainedStorage && locals.absent(old.name(c.type))) {
        fprintf(stderr,"retired absent allocation %s in section %s\n",
            old.name(c.type).c_str(),section.c_str());continue;
      }
      // Pahole can describe the logical flexible record in DATASEC while
      // ELF carries its initialized tail. Rebase the allocation extent,
      // preserving the nominal record and every retained type ID.
      // LTO can localize a C global without changing the BTF VAR linkage.
      // The retained binding already uses exact named ELF storage, so its
      // flexible extent follows that same identity for both ELF bindings.
      if(auto actual=locals.namedAllocation(old.name(c.type));
          actual && actual->section==section && actual->bytes<=UINT32_MAX &&
          native_set::flexibleStorageElement(old,var->type,actual->bytes))
        c.size=actual->bytes;
      if(!locals.location(old.name(c.type),section,c.size,offset) ||
          offset>=extent || c.size>extent-offset) {
        if(retainedStorage)continue;
        valid=false;break;
      }
      c.offset=offset;live.push_back(c);
    }
    std::sort(live.begin(),live.end(),[](auto a,auto b){return a.offset<b.offset;});
    for(unsigned k=1;k<live.size();++k)
      if(!retainedStorage && uint64_t(live[k-1].offset)+live[k-1].size>live[k].offset)valid=false;
    if(!valid) {
      // Do not publish stale coordinates or stop compilation when an optional
      // allocation description no longer matches the native ELF. The source
      // importer emits ordinary symbol references without this typed view.
      if(retainedStorage) {
        retained[sec]={};extents[sec]=extent;
        fprintf(stderr,"omitted unresolved retained allocations in section %s\n",section.c_str());
      }
      continue;
    }
    retained[sec]=std::move(live);extents[sec]=extent;
    for(unsigned j=0;j<btf_vlen(area);++j) {
      auto c=btf_var_secinfos(area)[j];auto *var=fresh.type(c.type);
      if(!var || !btf_is_var(var))return 5;
      std::string name=fresh.name(c.type);
      unsigned linkage=btf_var(var)->linkage;
      bool flexible=native_set::flexibleStorageElement(fresh,var->type,c.size);
      auto allocation=linkage==BTF_VAR_GLOBAL_ALLOCATED ?
          locals.externalAllocation(name,c.size):locals.namedAllocation(name,c.size);
      bool identity=(linkage==BTF_VAR_GLOBAL_ALLOCATED || flexible) ?
          allocation && allocation->section==section && allocation->offset==c.offset :
          locals.matches(name,section,c.offset,c.size);
      if((linkage!=BTF_VAR_STATIC && linkage!=BTF_VAR_GLOBAL_ALLOCATED) || !old.find(BTF_KIND_VAR,name).empty() ||
          fresh.find(BTF_KIND_VAR,name).size()!=1 || selected.count(name) ||
          !identity || !native_set::allocatedStorageExtent(fresh,var->type,c.size) || fresh.storageDeclTags.count(c.type))continue;
      auto *root=fresh.type(var->type);if(!root)continue;
      unsigned match=0;bool ambiguous=false;
      std::map<unsigned,unsigned> records;
      // A unique complete named record fixes its child IDs through its own
      // fields. Identical records elsewhere in the image cannot change those
      // edges. Pointer/array roots have no such nominal anchor and still need
      // the independent unique-record mapping below.
      bool anchored=(btf_is_struct(root) || btf_is_union(root)) && !fresh.name(var->type).empty();
      if(anchored) {
        unsigned count=0;
        for(unsigned candidate:old.find(btf_kind(root),fresh.name(var->type))) {
          std::set<std::pair<unsigned,unsigned>> graph;
          if(both.sameGraph(candidate,base+var->type-1,graph) && ++count==2)break;
        }
        if(count!=1)continue;
      }
      for(unsigned id:old.find(btf_kind(root),fresh.name(var->type))) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!both.sameGraph(id,base+var->type-1,seen))continue;
        // Equivalent scalar spellings are interchangeable; native record IDs
        // are not. Require one mapping for every record anywhere in the graph.
        for(auto [a,b]:seen) {
          auto *type=both.type(a);
          if(btf_is_struct(type) || btf_is_union(type)) {
            if(!anchored && !uniqueRecords.count(b)) {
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
            if(!anchored && !uniqueRecords[b]){ambiguous=true;break;}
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
      unsigned id=total+cells.size();cells.push_back({name,match,c.size,c.offset,id,linkage});
      additions[sec].push_back({id,c.offset,c.size});selected.insert(name);
      printf("%s\t%u\t%s\t%u\t%u\t%u\n",name.c_str(),id,section.c_str(),c.offset,c.size,match);
    }
  }
  auto computed=native_set::computedScalarVariables(argv[1],old,locals);
  if(!sourceStorage.empty())for(auto scalar:native_set::sourceScalarVariables(
      sourceStorage.str().c_str(),freshStorage || retainedStorage?argv[2]:argv[1],locals,
      [](ImageTypes &types,Type *storage,unsigned id){return matchesStorage(types,storage,id);}))computed.push_back(scalar);
  for(auto scalar:computed) {
    auto a=scalar.allocation;
    if(!old.find(BTF_KIND_VAR,a.name).empty() || selected.count(a.name))continue;
    // Fresh explicit descriptions retain their own layout/contract refusals.
    // Direct DWARF fills omissions; it does not override those descriptions.
    if(scalar.direct && !fresh.find(BTF_KIND_VAR,a.name).empty())continue;
    if(llvm::StringRef(a.section).starts_with(".init") ||
        llvm::StringRef(a.section).starts_with(".exit") ||
        llvm::StringRef(a.section).contains("percpu"))continue;
    auto sections=old.find(BTF_KIND_DATASEC,a.section);if(sections.size()>1)continue;
    unsigned sec;
    if(sections.empty()) {
      uint64_t extent;
      if(!locals.sectionExtent(a.section,extent) || extent>UINT32_MAX)continue;
      auto [where,inserted]=newSections.try_emplace(a.section,UINT32_MAX-newSections.size());
      sec=where->second;extents[sec]=extent;retained.try_emplace(sec);
    } else {sec=sections.front();if(!retained.count(sec))continue;}
    auto overlaps=[&](btf_var_secinfo c) {
      return a.offset<uint64_t(c.offset)+c.size && uint64_t(c.offset)<a.offset+a.bytes;
    };
    if(std::any_of(retained[sec].begin(),retained[sec].end(),overlaps) ||
        std::any_of(additions[sec].begin(),additions[sec].end(),overlaps))continue;
    unsigned id=total+cells.size();
    cells.push_back({a.name,scalar.type,unsigned(a.bytes),unsigned(a.offset),id,scalar.linkage,scalar.encoded,scalar.shape,scalar.encodedSource});
    additions[sec].push_back({id,unsigned(a.offset),unsigned(a.bytes)});selected.insert(a.name);
    printf("%s\t%u\t%s\t%llu\t%llu\t%u\n",a.name.c_str(),id,a.section.c_str(),
        (unsigned long long)a.offset,(unsigned long long)a.bytes,scalar.type);
  }
  // New array bounds describe the original ELF allocation. Keep all existing
  // type and VAR IDs stable; BTF permits these VARs to refer forward to arrays.
  struct AddedType {native_set::SourceStorageType layer;unsigned child,id;};
  std::vector<AddedType> shapes;unsigned indexType=0;
  for(unsigned id=1;id<total;++id) {
    auto *type=old.type(id);
    if(btf_is_int(type) && type->size==4 && btf_int_bits(type)==32 && !btf_int_offset(type)) {indexType=id;break;}
  }
  for(auto &cell:cells)for(auto layer:cell.shape) {
    unsigned match=0;
    for(auto &added:shapes)if(added.child==cell.value && added.layer==layer) {match=added.id;break;}
    if(!match) {
      match=total+cells.size()+shapes.size();shapes.push_back({layer,cell.value,match});
    }
    cell.value=match;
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
      // Pahole's global-var encoding emits one VAR per DWARF DIE, and the
      // kernel's __weak-then-strong definitions (init/version.c) leave two
      // DIEs for one address. Both copies describe the same variable, and the
      // kernel's datasec check requires strictly advancing offsets, so keep
      // the first and drop a later copy that has the same name and offset.
      // The names are compared through this tool's own view; a different
      // variable at a shared offset (a union alternative) keeps its own name
      // and therefore both entries.
      std::set<std::pair<std::string,unsigned>> placed;
      for(auto c:all) {
        auto *variable=both.type(c.type);
        if(variable && btf_is_var(variable) &&
            !placed.insert({both.name(c.type),c.offset}).second)continue;
        if(btf__add_datasec_var_info(out,c.type,c.offset,c.size)<0)return 5;
      }
    } else added=btf__add_type(out,old.data,type);
    if(added<0 || unsigned(added)!=id)return 5;
  }
  for(auto c:cells)
    if(btf__add_var(out,c.name.c_str(),c.linkage,c.value)!=int(c.id))return 5;
  for(auto added:shapes) {
    auto &layer=added.layer;int id=-1;
    switch(layer.kind) {
    case BTF_KIND_ARRAY: if(indexType)id=btf__add_array(out,indexType,added.child,layer.count);break;
    case BTF_KIND_TYPEDEF: id=btf__add_typedef(out,layer.name.c_str(),added.child);break;
    case BTF_KIND_CONST: id=btf__add_const(out,added.child);break;
    case BTF_KIND_VOLATILE: id=btf__add_volatile(out,added.child);break;
    case BTF_KIND_RESTRICT: id=btf__add_restrict(out,added.child);break;
    }
    if(id<0 || unsigned(id)!=added.id)return 5;
  }
  for(auto &[name,section]:newSections)if(!additions[section].empty()) {
    if(btf__add_datasec(out,name.c_str(),extents[section])<0)return 5;
    auto cells=additions[section];
    std::sort(cells.begin(),cells.end(),[](auto a,auto b){return a.offset<b.offset;});
    for(auto cell:cells)
      if(btf__add_datasec_var_info(out,cell.type,cell.offset,cell.size)<0)return 5;
  }
  // A native value expression is not proof of the source compiler's value
  // representation. The typed importer withholds that view; ordinary symbol
  // binding still runs.
  for(auto c:cells)if(c.encoded)
    if(btf__add_decl_tag(out,native_set::encodedStorageContract,c.id,-1)<0)return 5;
  for(auto &cell:cells)if(!cell.encodedSource.empty())
    if(btf__add_decl_tag(out,cell.encodedSource.c_str(),cell.id,-1)<0)return 5;
  // Retained VAR schemas already describe compiled users; wrap only new VARs.
  if(native_set::describeGlobalStorageViews(out,retainedStorage?total:1)<0)return 6;
  if(freshStorage && native_set::finalizeBtf(out))return 6;
  raw=btf__raw_data(out,&size);FILE *file=fopen(argv[3],"wb");
  if(!file || fwrite(raw,1,size,file)!=size || fclose(file))return 6;
  btf__free(out);btf__free(combined);fclose(temp);return 0;
}

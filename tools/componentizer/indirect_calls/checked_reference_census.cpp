// SPDX-License-Identifier: GPL-2.0-only
// Read-only metadata census of the complete requested reference group.
// This invokes the real L1 comparator after importing exact source BTF graphs;
// it neither grants a binding nor measures verifier admission or execution.
#include "source_prototype_graph.h"
#include "../native_set/finalize_btf.h"
#include "../btf_image.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <cstring>
#include "../../../kernel/kernel/ebpfos/checked_dispatch_types.h"
using namespace llvm;
static const btf_type *type(const void *b,unsigned id){return btf__type_by_id(static_cast<const btf *>(b),id);}
static const char *name(const void *b,unsigned id){return btf__name_by_offset(static_cast<const btf *>(b),id);}
static void csv(StringRef s){outs()<<'"';for(char c:s){if(c=='"')outs()<<'"';outs()<<c;}outs()<<'"';}
int main(int argc,char **argv) {
  if(argc!=4){errs()<<"usage: checked-reference-census SOURCE_BTF IMAGE_BTF REQUESTS_JSON\n";return 2;}
  ebpfos::BTF source(argv[1]),image(argv[2]);if(!source.data || !image.data)return 3;
  auto buffer=MemoryBuffer::getFile(argv[3]);if(!buffer)return 3;
  auto parsed=json::parse((*buffer)->getBuffer());if(!parsed || !parsed->getAsObject())return 3;
  auto *references=parsed->getAsObject()->getArray("references");if(!references)return 3;
  std::map<std::string,unsigned> roots;
  for(auto &v:*references) {
    auto *r=v.getAsObject();if(!r)return 3;
    auto symbol=r->getString("symbol");auto id=r->getInteger("prototype");
    if(!symbol || !id || *id<=0 || uint64_t(*id)>UINT32_MAX ||
       !roots.emplace(symbol->str(),unsigned(*id)).second)return 3;
    auto ids=source.find(BTF_KIND_FUNC,*symbol);
    if(ids.size()!=1 || source.type(ids[0])->type!=*id)return 3;
  }
  if(ebpfos::importSourcePrototypes(image.data,source.data,roots)<0 ||
     ebpfos::native_set::finalizeBtf(image.data))return 4;
  // Rebuild the lookup index: normalization renumbers the imported/native IDs.
  std::map<std::string,std::vector<unsigned>> functions,witnesses;
  for(unsigned i=1;i<btf__type_cnt(image.data);++i) {
    auto *t=type(image.data,i);
    if(btf_is_func(t))functions[name(image.data,t->name_off)].push_back(i);
    if(btf_is_typedef(t))witnesses[name(image.data,t->name_off)].push_back(i);
  }
  auto unique=[](auto &index,const std::string &symbol) {
    auto i=index.find(symbol);return i!=index.end() && i->second.size()==1 ? i->second[0] : 0U;
  };
  ebpfos_checked_types view{image.data,type,name};
  outs()<<"symbol,source_prototype,native_prototype,source_witness_prototype,getter_present,status\n";
  for(auto &[symbol,id]:roots) {
    unsigned target=unique(functions,symbol),witness=unique(witnesses,"__ebpfos_source_reference_type_"+symbol);
    auto a=target ? type(image.data,target)->type : 0,b=witness ? type(image.data,witness)->type : 0;
    const char *status=!target ? "missing_or_ambiguous_original" : !witness ? "missing_or_ambiguous_witness" :
      ebpfos_checked_type_equal(&view,a,b,0) ? "types_match" : "types_refuse";
    csv(symbol);outs()<<','<<id<<','<<a<<','<<b<<','
      <<bool(unique(functions,"__ebpfos_function_ref_"+symbol))<<','<<status<<'\n';
  }
}

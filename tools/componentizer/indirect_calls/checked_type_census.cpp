// SPDX-License-Identifier: GPL-2.0-only
// Read-only compatibility census for one class request. This is neither a
// target-set inference nor admission: invoke the actual L1 type comparator
// on source-compatible reference/call pairs in the supplied image's BTF.
#include "../btf_image.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <cstring>
#include "../../../kernel/kernel/ebpfos/checked_dispatch_types.h"
using namespace llvm;
static const btf_type *getType(const void *b,unsigned id) {
  return btf__type_by_id(static_cast<const btf *>(b),id);
}
static const char *getName(const void *b,unsigned offset) {
  return btf__name_by_offset(static_cast<const btf *>(b),offset);
}
static unsigned functionPrototype(ebpfos::BTF &types,StringRef name) {
  auto ids=types.find(BTF_KIND_FUNC,name);
  return ids.size()==1 ? types.type(ids[0])->type : 0;
}
static void csv(StringRef value) {
  outs()<<'"';for(char c:value) {if(c=='"')outs()<<'"';outs()<<c;}outs()<<'"';
}
int main(int argc,char **argv) {
  bool allPairs=argc==5 && StringRef(argv[4])=="--all-pairs";
  if(argc!=4 && !allPairs) {
    errs()<<"usage: checked-type-census SOURCE_BTF IMAGE_BTF REQUESTS_JSON [--all-pairs]\n";return 2;
  }
  ebpfos::BTF source(argv[1]),image(argv[2]);
  if(!source.data || !image.data) {errs()<<source.error<<image.error<<'\n';return 1;}
  auto buffer=MemoryBuffer::getFile(argv[3]);if(!buffer)return 1;
  auto parsed=json::parse((*buffer)->getBuffer());if(!parsed)return 1;
  auto *request=parsed->getAsObject();if(!request)return 1;
  auto *calls=request->getArray("dispatch"),*references=request->getArray("references");
  if(!calls || !references)return 1;
  StringRef prefix=request->getBoolean("destructive_dispatch").value_or(false) ?
    "__ebpfos_checked_destructive_status_p" : request->getBoolean("checked_status").value_or(false) ?
    "__ebpfos_checked_status_p" : "__ebpfos_checked_p";
  ebpfos_checked_types original{source.data,getType,getName},actual{image.data,getType,getName};
  outs()<<"call_prototype,symbol,reference_prototype,image_target_prototype,image_witness_prototype,getter_present,status";
  if(allPairs)outs()<<",source_compatible";outs()<<'\n';
  for(auto &value:*references) {
    auto *reference=value.getAsObject();if(!reference)return 1;
    auto symbol=reference->getString("symbol");auto prototype=reference->getInteger("prototype");
    if(!symbol || !prototype || *prototype<=0 || uint64_t(*prototype)>UINT32_MAX)return 1;
    for(auto &value:*calls) {
      auto *call=value.getAsObject();auto id=call ? call->getInteger("prototype") : std::nullopt;
      if(!id || *id<=0 || uint64_t(*id)>UINT32_MAX)return 1;
      bool compatible=ebpfos_checked_type_equal(&original,unsigned(*id),unsigned(*prototype),0);
      if(!compatible && !allPairs)continue;
      auto target=functionPrototype(image,*symbol);
      auto mask=call->getInteger("null_mask").value_or(0);
      if(mask<0 || uint64_t(mask)>65535 || (call->get("null_mask") && !call->getInteger("null_mask")))return 1;
      auto stem=(prefix+Twine(*id)).str();if(mask)stem+="_null"+std::to_string(mask);
      auto witness=functionPrototype(image,stem+"_type");
      auto getter=functionPrototype(image,"__ebpfos_function_ref_"+symbol->str());
      const char *status=!target ? "target_missing_or_ambiguous" : !witness ? "witness_missing_or_ambiguous" :
        ebpfos_checked_type_equal(&actual,target,witness,0) ? "types_match" : "types_refuse";
      outs()<<*id<<',';csv(*symbol);outs()<<','<<*prototype<<','<<target<<','<<witness<<','<<bool(getter)<<','<<status;
      if(allPairs)outs()<<','<<compatible;outs()<<'\n';
    }
  }
}

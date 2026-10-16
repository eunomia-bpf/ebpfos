// SPDX-License-Identifier: GPL-2.0-only
// Read-only provider availability. Presence is not ABI compatibility or admission.
#include "../btf_image.h"
#include "checked_null_formals.h"
#include "../native_set/declarations.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5) {
    errs()<<"usage: checked-provider-inventory REQUESTS_JSON SOURCE_BTF NATIVE_DEF IMAGE_ELF\n";
    return 2;
  }
  auto input=MemoryBuffer::getFile(argv[1]);
  if(!input){errs()<<"cannot read requests\n";return 1;}
  auto parsed=json::parse((*input)->getBuffer());
  if(!parsed){errs()<<toString(parsed.takeError())<<'\n';return 1;}
  auto *requests=parsed->getAsObject();
  if(!requests || requests->getBoolean("checked_status")!=true ||
     !requests->getArray("dispatch") || !requests->getArray("references")) {
    errs()<<"expected checked-status dispatch/reference requests\n";return 1;
  }
  StringRef prefix=requests->getBoolean("destructive_dispatch").value_or(false) ?
    "__ebpfos_checked_destructive_status_p" : "__ebpfos_checked_status_p";
  ebpfos::BTF source(argv[2]);
  if(!source.data){errs()<<source.error<<'\n';return 1;}
  auto list=ebpfos::native_set::read(argv[3],false);
  ebpfos::BTF image(argv[4]);
  if(!image.data){errs()<<image.error<<'\n';return 1;}
  auto object=object::ObjectFile::createObjectFile(argv[4]);
  if(!object){errs()<<toString(object.takeError())<<'\n';return 1;}
  if(!isa<object::ELFObjectFileBase>(object->getBinary()))return 1;
  std::map<std::string,unsigned> executable;
  for(auto symbol:object->getBinary()->symbols()) {
    auto name=symbol.getName();auto section=symbol.getSection();
    if(!name || !section) {
      if(!name)consumeError(name.takeError());
      if(!section)consumeError(section.takeError());
      continue;
    }
    if(*section!=object->getBinary()->section_end() && (*section)->isText() &&
       object::ELFSymbolRef(symbol).getSize())++executable[name->str()];
  }
  auto bound=[&](StringRef entry) {
    for(auto &row:list.directives)
      if((row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" ||
          row.macro=="NATIVE_STATIC_CALL" || row.macro=="NATIVE_ALIAS") &&
         row.arguments.size()>=2 && row.arguments[0]==entry && row.arguments[1]==entry &&
         list.entries.count(entry.str()))return true;
    return false;
  };
  auto samePrototype=[&](unsigned left,unsigned right) {
    auto *a=source.type(left),*b=source.type(right);
    if(!a || !b || !btf_is_func_proto(a) || !btf_is_func_proto(b) || btf_vlen(a)!=btf_vlen(b))return false;
    std::set<std::pair<unsigned,unsigned>> seen;
    if(!source.sameGraph(left,right,seen))return false;
    for(unsigned i=0;i<btf_vlen(a);++i) {
      StringRef x=btf__name_by_offset(source.data,btf_params(a)[i].name_off),
        y=btf__name_by_offset(source.data,btf_params(b)[i].name_off);
      if((x.contains("__") || y.contains("__")) && x!=y)return false;
    }
    return true;
  };
  std::map<std::pair<unsigned,unsigned>,std::string> providers;
  for(auto &[name,row]:list.entries) {
    StringRef suffix=name;unsigned prototype=0;
    unsigned mask=ebpfos::checkedEntryNullMask(name);
    if(mask && mask!=~0U)suffix=suffix.take_front(suffix.find("_null"));
    if(mask!=~0U && suffix.consume_front(prefix) && !suffix.getAsInteger(10,prototype) &&
       bound(name) && image.find(BTF_KIND_FUNC,name).size()==1 && executable[name]==1)
      providers[{prototype,mask}]=name;
  }
  json::Array rows;std::map<std::string,unsigned> counts;
  std::set<std::string> seen;
  for(StringRef kind:{"dispatch","references"})for(auto &value:*requests->getArray(kind)) {
    auto *request=value.getAsObject();
    auto id=request ? request->getInteger("prototype") : std::nullopt;
    auto symbol=request ? request->getString("symbol") : std::nullopt;
    if(!id || *id<=0 || uint64_t(*id)>UINT32_MAX ||
       (kind=="references" && (!symbol || symbol->empty()))) {
      errs()<<"malformed provider request\n";return 1;
    }
    auto nullMask=request->getInteger("null_mask").value_or(0);
    if(nullMask<0 || uint64_t(nullMask)>65535 || (request->get("null_mask") && !request->getInteger("null_mask")))return 1;
    std::string entry=kind=="dispatch" ? (prefix+Twine(*id)).str() :
      "__ebpfos_function_ref_"+symbol->str();
    if(kind=="dispatch" && nullMask)entry+="_null"+std::to_string(nullMask);
    if(!seen.insert(entry).second){errs()<<"duplicate provider request: "<<entry<<'\n';return 1;}
    bool registered=bound(entry);
    unsigned functions=image.find(BTF_KIND_FUNC,entry).size(),code=executable[entry];
    json::Array equivalent;
    if(kind=="dispatch")for(auto &[key,name]:providers)
      if(key.second==unsigned(nullMask) && key.first!=unsigned(*id) && samePrototype(unsigned(*id),key.first))equivalent.push_back(name);
    // These are independent facts: a declaration in a later .def must never
    // make a missing symbol in the measured image look like an available call.
    std::string status=!registered ? "unregistered" : functions!=1 ? "missing_or_ambiguous_image_func" :
      code!=1 ? "missing_or_ambiguous_image_code" : "present_abi_unchecked";
    if(status!="present_abi_unchecked" && !equivalent.empty())status="equivalent_present_abi_unchecked";
    ++counts[status];
    rows.push_back(json::Object{{"entry",entry},{"kind",kind},{"prototype",*id},
      {"symbol",symbol ? symbol->str():""},{"registered",registered},
      {"equivalent_present_entries",std::move(equivalent)},
      {"image_functions",functions},{"executable_symbols",code},{"status",status}});
  }
  json::Object totals;for(auto &[name,count]:counts)totals[name]=count;
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"counts",std::move(totals)},
    {"entries",std::move(rows)},{"abi_checked",false},{"admission_measured",false}}));
}

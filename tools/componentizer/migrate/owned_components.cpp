// SPDX-License-Identifier: GPL-2.0-only
// Attach original-source allocation/writer ownership to final components.
#include "../whole_kernel/owned_types.h"
#include "../btf/btf_model.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5){errs()<<"owned-components ORIGINAL_SOURCE.bc NATIVE.btf COMPONENTS.json OUTPUT.json\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto source=parseIRFile(argv[1],diagnostic,context);
  if(!source){diagnostic.print(argv[0],errs());return 2;}
  auto value=e2::readJson(argv[3]);auto *catalog=value.getAsObject();
  auto *components=catalog?catalog->getArray("components"):nullptr;
  if(!components)throw std::runtime_error("component catalog required");
  std::map<std::string,std::vector<json::Object *>> owners;
  std::map<std::string,std::string> groups;
  std::map<std::string,std::set<std::string>> holders;
  for(auto &item:*components){auto *component=item.getAsObject();
   auto *members=component?component->getArray("members"):nullptr;
   auto id=component?component->getString("id"):std::nullopt;
   if(!members||!id||id->empty())throw std::runtime_error("component identity and members required");
   std::string componentId=id->str();
   (*component)["owned_types"]=json::Array{};
   // Positive source facts do not establish a complete inventory of unknown
   // allocators, opaque writers or source types lost before this input.
   (*component)["owned_types_complete"]=false;
   members=component->getArray("members");
   for(auto &member:*members){auto name=member.getAsString();
    if(!name||!holders[name->str()].insert(componentId).second)
     throw std::runtime_error("duplicate component member");
    owners[name->str()].push_back(component);
   }
  }
  // The original-source rule still requires all observed allocators/writers
  // to have the same owners. Shared private copies have a set of holders,
  // rather than a single partition label. Equal sets preserve that rule;
  // partially overlapping or missing owners remain unproved.
  for(auto &[name,components]:holders) {
   std::string group;
   for(auto &id:components)group+=std::to_string(id.size())+":"+id;
   groups[name]=std::move(group);
  }
  // Recompute from the complete original bodies so a previous per-function
  // analysis cannot suppress ownership jointly held by component members.
  if(auto *facts=source->getNamedMetadata("ebpfos.owned.types"))source->eraseNamedMetadata(facts);
  ebpfos::owned_types::analyze(*source,argv[2],&groups);
  std::map<std::pair<json::Object *,unsigned>,json::Object> records;
  e2::BtfModel native(argv[2],source->getDataLayout().getPointerSize());
  ebpfos::ImageTypes types(argv[2],source->getDataLayout());
  if(auto *facts=source->getNamedMetadata("ebpfos.owned.types"))for(auto *fact:facts->operands()){
   if(fact->getNumOperands()!=3)throw std::runtime_error("invalid source ownership fact");
   auto *name=dyn_cast<MDString>(fact->getOperand(0));
   auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(1));
   auto *record=dyn_cast<DICompositeType>(fact->getOperand(2));
   if(!name||!id||!record)throw std::runtime_error("invalid source ownership operands");
   auto *function=source->getFunction(name->getString());auto owner=owners.find(name->getString().str());
   if(!function||function->isDeclaration()||owner==owners.end())continue;
   unsigned number=id->getZExtValue();
   if(!number||number>=native.typeCount()||!btf_is_struct(native.type(number))||
      native.name(number)!=record->getName()||!ebpfos::objectParameterLayout(types,number,record))
    throw std::runtime_error("source ownership differs from native type");
   const auto &layout=native.oneLayout(record->getName().str());
   auto *file=record->getFile();
   for(auto *component:owner->second) {
    auto key=std::make_pair(component,number);
    if(!records.count(key))records.emplace(key,json::Object{
     {"name",record->getName()},{"version",layout.version},{"bytes",layout.size},
     {"source_btf_id",number},{"owner",name->getString()},
     {"file",file?file->getFilename():StringRef()},{"line",record->getLine()},{"owners",json::Array{}}});
    records.at(key).getArray("owners")->push_back(name->getString());
   }
  }
  for(auto &[key,record]:records)key.first->getArray("owned_types")->push_back(std::move(record));
  (*catalog)["ownership_scope"]="positive original-source allocation or closed-writer facts from the production ownership analysis; complete original image input required; populations, pointer trust, lifetime and compatibility remain separate";
  e2::writeJson(argv[4],value);
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
 return 0;
}

// SPDX-License-Identifier: GPL-2.0-only
// Classify requested source layouts before choosing a physical layout change.
#include "../component_link/unit_types.h"
#include "../btf_image_types.h"
#include "../btf/btf_model.h"
#include "layout_metadata.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <map>
#include <stdexcept>
using namespace llvm;
namespace {
bool sameContract(DICompositeType *a,DICompositeType *b) {
 if(a->getAlignInBits()!=b->getAlignInBits()||a->getFlags()!=b->getFlags()||
    !component_link::sameSourceAnnotations(a->getAnnotations(),b->getAnnotations()))return false;
 SmallVector<DIDerivedType *> left,right;
 auto members=[](DICompositeType *record,auto &out){
  for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
   if(member->getTag()==dwarf::DW_TAG_member)out.push_back(member);
 };
 members(a,left);members(b,right);if(left.size()!=right.size())return false;
 for(unsigned i=0;i<left.size();++i)if(left[i]->getName()!=right[i]->getName()||
    left[i]->getAlignInBits()!=right[i]->getAlignInBits()||left[i]->getFlags()!=right[i]->getFlags()||
    !component_link::sameSourceAnnotations(left[i]->getAnnotations(),right[i]->getAnnotations()))return false;
 return true;
}
bool same(DIType *a,DIType *b) {
 if(auto *left=dyn_cast_or_null<DICompositeType>(a))if(auto *right=dyn_cast_or_null<DICompositeType>(b))
  if(!sameContract(left,right))return false;
 std::set<std::pair<DIType *,DIType *>> seen;
 return component_link::sameSourceType(a,b,seen);
}
using Records=std::map<std::string,std::vector<DICompositeType *>>;
Records sourceRecords(Module &module) {
 Records result;
 for(auto *record:component_link::sourceRecords(module)) {
  if(record->getName().empty()||record->getTag()!=dwarf::DW_TAG_structure_type)continue;
  result[record->getName().str()].push_back(record);
 }
 return result;
}
DICompositeType *sourceRecord(const Records &records,StringRef name) {
 auto found=records.find(name.str());
 if(found==records.end())throw std::runtime_error("missing complete source layout: "+name.str());
 auto *result=found->second.front();
 return result;
}
bool sameRecords(const std::vector<DICompositeType *> &left,const std::vector<DICompositeType *> &right) {
 auto covered=[](const auto &a,const auto &b) {
  return llvm::all_of(a,[&](auto *record){return llvm::any_of(b,[&](auto *other){return same(record,other);});});
 };
 return covered(left,right)&&covered(right,left);
}
std::map<std::string,DIDerivedType *> fields(DICompositeType *record) {
 std::map<std::string,DIDerivedType *> result;
 for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  result[layout_metadata::memberName(member)]=member;
 }
 return result;
}
bool integer(DIDerivedType *field) {
 // Added side fields must be full-width scalar integers. Volatile changes
 // accesses, not representation; both side-field lowerings retain that order.
 // Other qualifiers, enums, bitfields, pointers and aggregates need a policy.
 DIType *type=field->getBaseType();
 while(auto *alias=dyn_cast<DIDerivedType>(type)) {
  if((alias->getTag()!=dwarf::DW_TAG_typedef&&alias->getTag()!=dwarf::DW_TAG_volatile_type)||
     !alias->getAnnotations().empty())return false;
  type=alias->getBaseType();
 }
 auto *basic=dyn_cast_or_null<DIBasicType>(type);auto bits=field->getSizeInBits();
 return basic&&basic->getSizeInBits()==bits&&(bits==8||bits==16||bits==32||bits==64)&&
  (basic->getEncoding()==dwarf::DW_ATE_unsigned||basic->getEncoding()==dwarf::DW_ATE_signed);
}
json::Object classify(StringRef name,DICompositeType *old,DICompositeType *next) {
 std::string strategy="epoch",reason="changed representation or removed field";
 json::Array changes;
 if(same(old,next)) {strategy="unchanged";reason="same complete source layout";}
 else try {
  auto before=fields(old),after=fields(next);bool retained=true,added=false,plain=true,moved=false;
  for(auto &[name,field]:before) {
   auto found=after.find(name);
   if(found==after.end()){
    retained=false;
    changes.push_back(json::Object{{"field",name},{"kind","removed"},
     {"old_bits",int64_t(field->getOffsetInBits())},{"old_size_bits",int64_t(field->getSizeInBits())}});
    continue;
   }
   auto *other=found->second;
   bool compatible=field->getSizeInBits()==other->getSizeInBits()&&
    field->getAlignInBits()==other->getAlignInBits()&&field->getFlags()==other->getFlags()&&
    component_link::sameSourceAnnotations(field->getAnnotations(),other->getAnnotations())&&
    same(field->getBaseType(),other->getBaseType());
   retained&=compatible;
   moved|=field->getOffsetInBits()!=other->getOffsetInBits();
   if(!compatible||field->getOffsetInBits()!=other->getOffsetInBits())
    changes.push_back(json::Object{{"field",name},{"kind","retained"},
     {"old_bits",int64_t(field->getOffsetInBits())},{"new_bits",int64_t(other->getOffsetInBits())},
     {"old_size_bits",int64_t(field->getSizeInBits())},{"new_size_bits",int64_t(other->getSizeInBits())},
     {"same_source_representation",compatible}});
  }
  for(auto &[name,field]:after)if(!before.count(name)){
   added=true;plain&=integer(field);
   changes.push_back(json::Object{{"field",name},{"kind","added"},
    {"new_bits",int64_t(field->getOffsetInBits())},{"new_size_bits",int64_t(field->getSizeInBits())}});
  }
  bool recordContract=old->getTag()==next->getTag()&&old->getFlags()==next->getFlags()&&
   old->getAlignInBits()==next->getAlignInBits()&&
   component_link::sameSourceAnnotations(old->getAnnotations(),next->getAnnotations());
  if(retained&&recordContract&&old->getName()==next->getName()) {
   if(added&&plain){strategy="side";reason="retained representations with added integer fields";}
   else if(!added&&moved){strategy="core";reason="same field representations at different offsets";}
  }
 }catch(const std::exception &error){reason=error.what();}
 return json::Object{{"type",name},{"target_type",next->getName()},
  {"strategy",strategy},{"reason",reason},{"old_bytes",int64_t(old->getSizeInBits()/8)},
  {"new_bytes",int64_t(next->getSizeInBits()/8)},{"field_changes",std::move(changes)}};
}
}
int main(int argc,char **argv) {
 if(argc<4){errs()<<"layout-types ORIGINAL.bc NEW.bc REPORT.json [OLD=NEW ...] [--discover] [--btf OLD.btf NEW.btf]\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto before=parseIRFile(argv[1],diagnostic,context),after=parseIRFile(argv[2],diagnostic,context);
  if(!before||!after){diagnostic.print(argv[0],errs());return 2;}
  
  int end=argc;std::unique_ptr<ebpfos::ImageTypes> nativeOld,nativeNew;
  std::unique_ptr<e2::BtfModel> modelOld,modelNew;
  if(argc>=7&&StringRef(argv[argc-3])=="--btf") {
   end-=3;
   nativeOld=std::make_unique<ebpfos::ImageTypes>(argv[argc-2],before->getDataLayout());
   nativeNew=std::make_unique<ebpfos::ImageTypes>(argv[argc-1],after->getDataLayout());
   modelOld=std::make_unique<e2::BtfModel>(argv[argc-2],before->getDataLayout().getPointerSize());
   modelNew=std::make_unique<e2::BtfModel>(argv[argc-1],after->getDataLayout().getPointerSize());
  }
  bool discover=false;std::map<std::string,std::string> requested;
  for(int i=4;i<end;++i) {
   if(StringRef(argv[i])=="--discover"){discover=true;continue;}
   auto [name,target]=StringRef(argv[i]).split('=');if(target.empty())target=name;
   requested[name.str()]=target.str();
  }
  auto original=sourceRecords(*before),updated=sourceRecords(*after);
  if(discover)for(auto &[name,records]:original) {
   if(!updated.count(name)||requested.count(name))continue;
   // Named pointers use nominal pointees in the existing BTF layout record.
   // A changed pointee is discovered separately, not a moved pointer cell.
   if(sameRecords(records,updated.at(name)))continue;
   auto *record=sourceRecord(original,name),*next=sourceRecord(updated,name);
   
   if(!nativeOld || modelOld->oneLayout(name).version!=modelNew->oneLayout(name).version)requested.emplace(name,name);
   
  }
  json::Array types;
  if(discover) {
   std::set<std::string> pairedTargets;
   for(auto &[name,target]:requested)if(original.count(name)&&updated.count(target))pairedTargets.insert(target);
   for(auto &[name,records]:original)if(!updated.count(name)&&!requested.count(name))
    types.push_back(json::Object{{"type",name},{"target_type",""},{"strategy","unpaired"},
      {"reason","new source counterpart unavailable"},{"old_bytes",int64_t(records.front()->getSizeInBits()/8)},{"new_bytes",nullptr}});
   for(auto &[name,records]:updated)if(!original.count(name)&&!pairedTargets.count(name))
    types.push_back(json::Object{{"type",""},{"target_type",name},{"strategy","unpaired"},
      {"reason","original source counterpart unavailable"},{"old_bytes",nullptr},{"new_bytes",int64_t(records.front()->getSizeInBits()/8)}});
  }
  for(auto &[name,target]:requested) {
   if(discover&&!original.count(name)&&!updated.count(target))continue;
   auto *old=sourceRecord(original,name),*next=sourceRecord(updated,target);
   auto record=classify(name,old,next);
   if(nativeOld) {
    
    record["old_version"]=modelOld->oneLayout(name).version;
    record["new_version"]=modelNew->oneLayout(target).version;
    
   }
   types.push_back(std::move(record));
  }
  std::error_code error;raw_fd_ostream report(argv[3],error);if(error)return 2;
  report<<json::Value(json::Object{{"types",std::move(types)},
   {"discovered",discover},
   {"scope",discover?"supplied source layouts and explicit correspondences; unavailable counterparts recorded; no ownership, complete-image input or population proof":
                      "requested complete source layouts; transformations must still handle their actual uses; no ownership or population proof"}})<<'\n';
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
 return 0;
}

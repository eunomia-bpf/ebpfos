// SPDX-License-Identifier: GPL-2.0-only
// Classify requested source layouts before choosing a physical layout change.
#include "../component_link/unit_types.h"
#include "../btf_image_types.h"
#include "../btf/btf_model.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <map>
#include <stdexcept>
using namespace llvm;
namespace {
bool same(DIType *a,DIType *b) {
 std::set<std::pair<DIType *,DIType *>> seen;
 return component_link::sameSourceType(a,b,seen);
}
DICompositeType *find(Module &module,StringRef name) {
 DebugInfoFinder finder;finder.processModule(module);DICompositeType *result=nullptr;
 for(auto *type:finder.types())if(auto *record=dyn_cast<DICompositeType>(type)) {
  if(record->getName()!=name||record->isForwardDecl()||record->getTag()!=dwarf::DW_TAG_structure_type)continue;
  if(result&&!same(result,record))throw std::runtime_error("ambiguous source layout: "+name.str());
  result=record;
 }
 if(!result)throw std::runtime_error("missing complete source layout: "+name.str());
 return result;
}
std::map<std::string,DIDerivedType *> fields(DICompositeType *record) {
 std::map<std::string,DIDerivedType *> result;
 for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  if(member->getName().empty()||member->isBitField()||!member->getSizeInBits()||
     member->getSizeInBits()%8||member->getOffsetInBits()%8||!member->getBaseType()||
     !result.emplace(member->getName().str(),member).second)
   throw std::runtime_error("layout alternatives need named complete byte-aligned fields");
 }
 if(result.empty())throw std::runtime_error("layout alternatives need a nonempty record");
 return result;
}
bool integer(DIDerivedType *field) {
 // Added side fields must be plain, full-width scalar integers. Qualifiers,
 // enums, bitfields, pointers and aggregate state need another policy.
 DIType *type=field->getBaseType();
 while(auto *alias=dyn_cast<DIDerivedType>(type)) {
  if(alias->getTag()!=dwarf::DW_TAG_typedef||!alias->getAnnotations().empty())return false;
  type=alias->getBaseType();
 }
 auto *basic=dyn_cast_or_null<DIBasicType>(type);auto bits=field->getSizeInBits();
 return basic&&basic->getSizeInBits()==bits&&(bits==8||bits==16||bits==32||bits==64)&&
  (basic->getEncoding()==dwarf::DW_ATE_unsigned||basic->getEncoding()==dwarf::DW_ATE_signed);
}
json::Object classify(StringRef name,DICompositeType *old,DICompositeType *next) {
 std::string strategy="epoch",reason="changed representation or removed field";
 if(same(old,next)) {strategy="unchanged";reason="same complete source layout";}
 else try {
  auto before=fields(old),after=fields(next);bool retained=true,added=false,plain=true,moved=false;
  for(auto &[name,field]:before) {
   auto found=after.find(name);
   if(found==after.end()){retained=false;continue;}
   auto *other=found->second;
   retained&=field->getSizeInBits()==other->getSizeInBits()&&
    field->getAlignInBits()==other->getAlignInBits()&&field->getFlags()==other->getFlags()&&
    component_link::sameSourceAnnotations(field->getAnnotations(),other->getAnnotations())&&
    same(field->getBaseType(),other->getBaseType());
   moved|=field->getOffsetInBits()!=other->getOffsetInBits();
  }
  for(auto &[name,field]:after)if(!before.count(name)){added=true;plain&=integer(field);}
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
  {"new_bytes",int64_t(next->getSizeInBits()/8)}};
}
}
int main(int argc,char **argv) {
 if(argc<4){errs()<<"layout-types ORIGINAL.bc NEW.bc REPORT.json [OLD=NEW ...] [--btf OLD.btf NEW.btf]\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto before=parseIRFile(argv[1],diagnostic,context),after=parseIRFile(argv[2],diagnostic,context);
  if(!before||!after){diagnostic.print(argv[0],errs());return 2;}
  if(before->getDataLayoutStr()!=after->getDataLayoutStr())throw std::runtime_error("source data layouts differ");
  int end=argc;std::unique_ptr<ebpfos::ImageTypes> nativeOld,nativeNew;
  std::unique_ptr<e2::BtfModel> modelOld,modelNew;
  if(argc>=7&&StringRef(argv[argc-3])=="--btf") {
   end-=3;
   nativeOld=std::make_unique<ebpfos::ImageTypes>(argv[argc-2],before->getDataLayout());
   nativeNew=std::make_unique<ebpfos::ImageTypes>(argv[argc-1],after->getDataLayout());
   modelOld=std::make_unique<e2::BtfModel>(argv[argc-2],before->getDataLayout().getPointerSize());
   modelNew=std::make_unique<e2::BtfModel>(argv[argc-1],after->getDataLayout().getPointerSize());
  }
  json::Array types;std::set<std::string> seen;
  for(int i=4;i<end;++i) {
   auto [name,target]=StringRef(argv[i]).split('=');if(target.empty())target=name;
   if(name.empty()||!seen.insert(name.str()).second)throw std::runtime_error("one requested layout per source type required");
   auto *old=find(*before,name),*next=find(*after,target);
   auto record=classify(name,old,next);
   if(nativeOld) {
    unsigned a=nativeOld->one(BTF_KIND_STRUCT,name),b=nativeNew->one(BTF_KIND_STRUCT,target);
    if(!a||!b||!nativeOld->describes(a,old)||!nativeNew->describes(b,next))
     throw std::runtime_error("BTF differs from requested source layout: "+name.str());
    record["old_version"]=modelOld->oneLayout(name.str()).version;
    record["new_version"]=modelNew->oneLayout(target.str()).version;
   }
   types.push_back(std::move(record));
  }
  std::error_code error;raw_fd_ostream report(argv[3],error);if(error)return 2;
  report<<json::Value(json::Object{{"types",std::move(types)},
   {"scope","requested complete source layouts; transformations must still handle their actual uses; no ownership or population proof"}})<<'\n';
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
 return 0;
}

// SPDX-License-Identifier: GPL-2.0-only
// BTF schema migration emitted as LLVM IR; the native backend owns codegen.
#include "../btf/btf_model.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/TargetParser/Host.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <fstream>
#include <set>
using namespace llvm;
static cl::opt<std::string> oldPath("old-btf",cl::Required),newPath("new-btf",cl::Required);
static cl::opt<std::string> oldName("old-type",cl::Required),newName("new-type",cl::Required);
static cl::opt<std::string> elfPath("elf",cl::Required),headerPath("out",cl::Required);
static cl::opt<std::string> irPath("llvm-out",cl::Required),bpfHeader("bpf-out");
static cl::opt<std::string> reverseIrPath("reverse-llvm-out",
  cl::desc("Emit retained-field reverse projection; caller proves omitted fields unobservable"));
static cl::opt<std::string> observedName("observe-field"),ownerName("owner-type"),manifestPath("component-manifest");
static cl::list<std::string> fieldDefaults("field-default",
  cl::desc("Declared added integer field default: NAME=DECIMAL (repeatable)"));
static cl::list<std::string> fieldRenames("field-rename",
  cl::desc("Declared retained field identity: OLD=NEW (repeatable, fresh destination spelling)"));
static cl::list<std::string> fieldWidens("field-widen",
  cl::desc("Declared full-width integer widening: old field name (same signedness)"));
static cl::list<std::string> fieldRemoves("field-remove",
  cl::desc("Declared removal of a plain integer old field; contract proves it discardable"));
static cl::list<std::string> reverseFieldDefaults("reverse-field-default",
  cl::desc("Declared recreated removed integer default: NAME=DECIMAL (required for reverse)"));
static cl::list<std::string> fieldPreserves("field-preserve",
  cl::desc("Leave this unchanged field in place; snapshot and commit must exclude its bytes"));
static cl::opt<bool> useFieldPaths("field-paths",
  cl::desc("Migrate nested record and fixed-array leaves; policies accept paths and [*] subscripts"));
#include "enum_migration.h"
struct Copy {
 e2::Field from,to; bool widen=false,signedValue=false;
 std::vector<enum_migration::Value> enumeration;
};
struct Default { e2::Field field; APInt bits; std::string value; };
struct Plan {
  e2::Layout from,to;
  std::vector<Copy> copies;
  std::vector<e2::Field> added;
  std::vector<Default> defaults;
  std::vector<e2::Field> removed;
  std::vector<Default> reverseDefaults;
  std::vector<e2::Field> preserved;
};
static void fail(const std::string &message) { report_fatal_error(StringRef(message)); }
#include "field_paths.h"
static void ranges(const std::vector<e2::Field> &fields,unsigned bytes) {
  std::vector<e2::Field> sorted=fields;
  std::sort(sorted.begin(),sorted.end(),[](auto &a,auto &b){return a.bits<b.bits;});
  int64_t end=0;
  for(auto &f:sorted) {
    if(f.width || f.bits%8 || f.size<=0 || f.size%8 || f.bits+f.size>bytes*8 || f.bits<end)
      fail("invalid, overlapping or bitfield migration member: "+f.name);
    end=f.bits+f.size;
  }
}
static const btf_type *plainInteger(e2::BtfModel &model,const e2::Field &field) {
  unsigned id=field.id;std::set<unsigned> seen;
  while(id && seen.insert(id).second) {
    auto *t=model.type(id);
    if(btf_is_typedef(t)) {id=t->type;continue;}
    if(!btf_is_int(t) || (field.size!=8 && field.size!=16 && field.size!=32 && field.size!=64) ||
       t->size*8!=field.size || btf_int_offset(t) || btf_int_bits(t)!=field.size ||
       (btf_int_encoding(t)&~BTF_INT_SIGNED))return nullptr;
    return t;
  }
  return nullptr;
}
static std::vector<Default> declaredDefaults(e2::BtfModel &model,
    const std::vector<e2::Field> &fields,const std::vector<std::string> &declarations) {
  std::vector<Default> result;std::set<std::string> seen;
  for(const auto &declaration:declarations) {
    auto pair=StringRef(declaration).split('=');auto name=pair.first.str();
    auto found=std::find_if(fields.begin(),fields.end(),
      [&](const e2::Field &field){return field.name==name;});
    if(found==fields.end()) fail("default requires a field introduced in this direction: "+name);
    if(!seen.insert(name).second) fail("duplicate field default: "+name);
    auto *type=model.type(model.resolve(found->id));unsigned width=found->size;
    if(!btf_is_int(type) || (width!=8 && width!=16 && width!=32 && width!=64) ||
        btf_int_offset(type) || btf_int_bits(type)!=width)
      fail("default requires a full-width 1/2/4/8-byte integer: "+name);
    bool negative=pair.second.consume_front("-");
    if(pair.second.empty() || !std::all_of(pair.second.begin(),pair.second.end(),
          [](char c){return c>='0' && c<='9';}))
      fail("default requires a decimal integer: "+name);
    APInt magnitude;
    if(pair.second.getAsInteger(10,magnitude)) fail("invalid default: "+name);
    auto encoding=btf_int_encoding(type);bool signedType=encoding & BTF_INT_SIGNED;
    unsigned limit=signedType?width-1:width;
    bool minimum=signedType && negative && magnitude.isPowerOf2() &&
                 magnitude.getActiveBits()==width;
    if((negative && !signedType) || (magnitude.getActiveBits()>limit && !minimum) ||
        ((encoding & BTF_INT_BOOL) && magnitude.ugt(1)))
      fail("default outside BTF integer range: "+name);
    auto bits=magnitude.zextOrTrunc(width);if(negative) bits=-bits;
    result.push_back({*found,bits,declaration.substr(declaration.find('=')+1)});
  }
  return result;
}
static Plan plan(e2::BtfModel &old,e2::BtfModel &next) {
  Plan p{old.oneLayout(oldName),next.oneLayout(newName),{}, {}, {}, {}, {}, {}};
  if(useFieldPaths) {
    p.from=fieldPaths(old,p.from,fieldPreserves);p.to=fieldPaths(next,p.to,fieldPreserves);
  }
  ranges(p.from.fields,p.from.size); ranges(p.to.fields,p.to.size);
  std::map<std::string,e2::Field> before,after;
  for(auto &f:p.from.fields) if(!before.emplace(f.name,f).second) fail("duplicate old field: "+f.name);
  for(auto &f:p.to.fields) if(!after.emplace(f.name,f).second) fail("duplicate new field: "+f.name);
  std::map<std::string,std::string> renames;
  std::set<std::string> renameTargets;
  for(const auto &declaration:fieldRenames) {
    auto pair=StringRef(declaration).split('=');
    auto from=pair.first.str(),to=pair.second.str();
    if(from.empty() || to.empty() || pair.second.contains('=') || from==to)
      fail("rename requires OLD=NEW with distinct field names: "+declaration);
    if(!before.count(from)) fail("rename requires an old field: "+from);
    if(!after.count(to)) fail("rename requires a new field: "+to);
    if(after.count(from) || before.count(to))
      fail("rename requires an absent old spelling and a fresh new spelling: "+declaration);
    if(!renames.emplace(from,to).second) fail("duplicate rename source: "+from);
    if(!renameTargets.insert(to).second) fail("duplicate rename destination: "+to);
  }
  std::map<std::string,std::string> enumDeclarations;
  for(const auto &declaration:expandFieldPaths(p.from.fields,fieldEnums,true)) {
    auto split=StringRef(declaration).split('=');auto name=split.first.str();
    if(!before.count(name)||split.second.empty()||!enumDeclarations.emplace(name,split.second.str()).second)
      fail("enum requires a unique old field and explicit enumerator pairs: "+declaration);
  }
  std::set<std::string> retainedTargets;
  std::set<std::string> widened;
  for(const auto &name:expandFieldPaths(p.from.fields,fieldWidens))
    if(!before.count(name) || !widened.insert(name).second)
      fail("widen requires a unique old field: "+name);
  std::set<std::string> removed;
  for(const auto &name:expandFieldPaths(p.from.fields,fieldRemoves)) {
    auto found=before.find(name);
    if(found==before.end() || !removed.insert(name).second || after.count(name) ||
       renames.count(name) || widened.count(name) || enumDeclarations.count(name))
      fail("remove requires a unique absent old field, without rename or widen: "+name);
    if(!plainInteger(old,found->second)) fail("remove requires a plain full-width integer: "+name);
  }
  std::set<std::string> preserved;
  for(const auto &name:expandFieldPaths(p.from.fields,fieldPreserves)) {
    auto a=before.find(name),b=after.find(name);
    if(!preserved.insert(name).second || a==before.end() || b==after.end() ||
       renames.count(name) || widened.count(name) || removed.count(name) || enumDeclarations.count(name))
      fail("preserve requires a unique unchanged field, without rename, widen or remove: "+name);
    if(a->second.bits!=b->second.bits || a->second.size!=b->second.size || a->second.type!=b->second.type)
      fail("preserved field must keep its offset, extent and BTF type: "+name);
    p.preserved.push_back(a->second);
  }
  for(auto &entry:before) {
    if(preserved.count(entry.first)){retainedTargets.insert(entry.first);continue;}
    if(removed.count(entry.first)) {p.removed.push_back(entry.second);continue;}
    auto renamed=renames.find(entry.first);
    auto it=after.find(renamed==renames.end()?entry.first:renamed->second);
    if(it==after.end()) fail("removed field needs migration policy: "+entry.first);
    if(auto enumeration=enumDeclarations.find(entry.first);enumeration!=enumDeclarations.end()) {
      if(widened.count(entry.first))fail("enum and widen policies overlap: "+entry.first);
      p.copies.push_back({entry.second,it->second,false,false,
        enum_migration::mapping(old,entry.second,next,it->second,enumeration->second)});
    } else if(widened.count(entry.first)) {
      auto *a=plainInteger(old,entry.second),*b=plainInteger(next,it->second);
      if(!a || !b || entry.second.size>=it->second.size ||
         btf_int_encoding(a)!=btf_int_encoding(b))
        fail("widen requires full-width integers with increasing width and unchanged signedness: "+entry.first);
      p.copies.push_back({entry.second,it->second,true,bool(btf_int_encoding(a)&BTF_INT_SIGNED)});
    } else if(entry.second.type!=it->second.type || entry.second.size!=it->second.size)
      fail("changed field needs migration policy: "+entry.first);
    else p.copies.push_back({entry.second,it->second});
    retainedTargets.insert(it->first);
  }
  for(auto &entry:after) if(!retainedTargets.count(entry.first)) p.added.push_back(entry.second);
  if(!p.preserved.empty()||useFieldPaths) {
    for(auto &copy:p.copies)
      if(copy.enumeration.empty()&&(!plainInteger(old,copy.from)||!plainInteger(next,copy.to)))
        fail("managed fields beside preserved state must be plain full-width integers: "+copy.from.name);
    for(auto &field:p.added)if(!plainInteger(next,field))
      fail("added fields beside preserved state must be plain full-width integers: "+field.name);
  }
  bool moved=std::any_of(p.copies.begin(),p.copies.end(),
      [](const Copy &copy){return !copy.enumeration.empty() || copy.widen || copy.from.bits!=copy.to.bits || copy.from.name!=copy.to.name;});
  if(p.added.empty() && p.removed.empty() && !moved)
    fail("migration requires a changed layout");
  p.defaults=declaredDefaults(next,p.added,expandFieldPaths(p.to.fields,fieldDefaults,true));
  if(!reverseFieldDefaults.empty() && reverseIrPath.empty())
    fail("reverse defaults require reverse output");
  p.reverseDefaults=declaredDefaults(old,p.removed,expandFieldPaths(p.from.fields,reverseFieldDefaults,true));
  if(!reverseIrPath.empty() && p.reverseDefaults.size()!=p.removed.size())
    fail("reverse requires a declared default for every removed field");
  return p;
}
class VersionMigration : public PassInfoMixin<VersionMigration> {
  const Plan &p;
  bool reverse;
public:
  explicit VersionMigration(const Plan &p,bool reverse=false):p(p),reverse(reverse) {}
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const auto &from=reverse?p.to:p.from, &to=reverse?p.from:p.to;
    auto &ctx=module.getContext(); IRBuilder<> b(ctx);
    unsigned bits=module.getDataLayout().getPointerSizeInBits();
    auto *word=IntegerType::get(ctx,bits);
    auto *ptr=PointerType::getUnqual(ctx);
    auto *f=Function::Create(FunctionType::get(b.getInt32Ty(),{ptr,word,ptr,word},false),
                             GlobalValue::ExternalLinkage,
                             reverse?"gm_migrate_reverse_generated":"gm_migrate_generated",module);
    auto *source=f->getArg(0),*sourceSize=f->getArg(1),*target=f->getArg(2),*targetSize=f->getArg(3);
    source->setName("source");target->setName("target");
    bool needsRange=std::any_of(p.copies.begin(),p.copies.end(),
        [&](const Copy &field){return !field.enumeration.empty() || (reverse && field.widen);});
    auto *entry=BasicBlock::Create(ctx,"entry",f);
    auto *check=needsRange?BasicBlock::Create(ctx,"values",f):nullptr;
    auto *copy=BasicBlock::Create(ctx,"copy",f),
         *invalid=BasicBlock::Create(ctx,"invalid",f);
    b.SetInsertPoint(entry);
    auto *a=b.CreatePtrToInt(source,word),*z=b.CreatePtrToInt(target,word);
    auto *bad=b.CreateOr(b.CreateICmpEQ(source,ConstantPointerNull::get(ptr)),
                         b.CreateICmpEQ(target,ConstantPointerNull::get(ptr)));
    bad=b.CreateOr(bad,b.CreateICmpULT(sourceSize,ConstantInt::get(word,from.size)));
    bad=b.CreateOr(bad,b.CreateICmpULT(targetSize,ConstantInt::get(word,to.size)));
    // Subtractions on the ordered endpoints avoid address-addition overflow.
    auto *overlap=b.CreateSelect(b.CreateICmpULE(a,z),
      b.CreateICmpULT(b.CreateSub(z,a),ConstantInt::get(word,from.size)),
      b.CreateICmpULT(b.CreateSub(a,z),ConstantInt::get(word,to.size)));
    b.CreateCondBr(b.CreateOr(bad,overlap),invalid,needsRange?check:copy);
    if(needsRange) {
    b.SetInsertPoint(check);
    Value *outOfRange=b.getFalse();
    // Validate every current widened value before memset or any target store.
    // Reverse succeeds only where extension(trunc(value)) == value.
    if(reverse) for(auto &field:p.copies) if(field.widen) {
      auto *wide=IntegerType::get(ctx,field.to.size),*narrow=IntegerType::get(ctx,field.from.size);
      auto *src=b.CreateConstGEP1_64(b.getInt8Ty(),source,field.to.bits/8);
      auto *value=b.CreateAlignedLoad(wide,src,Align(1));
      auto *small=b.CreateTrunc(value,narrow);
      auto *restored=field.signedValue?b.CreateSExt(small,wide):b.CreateZExt(small,wide);
      outOfRange=b.CreateOr(outOfRange,b.CreateICmpNE(value,restored));
    }
    for(auto &field:p.copies)if(!field.enumeration.empty()) {
      const auto &sourceField=reverse?field.to:field.from;
      auto *type=IntegerType::get(ctx,sourceField.size);
      auto *src=b.CreateConstGEP1_64(b.getInt8Ty(),source,sourceField.bits/8);
      auto *value=b.CreateAlignedLoad(type,src,Align(1));
      Value *known=b.getFalse();
      for(auto &pair:field.enumeration)
        known=b.CreateOr(known,b.CreateICmpEQ(value,ConstantInt::get(ctx,reverse?pair.after:pair.before)));
      outOfRange=b.CreateOr(outOfRange,b.CreateNot(known));
    }
    b.CreateCondBr(outOfRange,invalid,copy);
    }
    b.SetInsertPoint(copy);
    b.CreateMemSet(target,b.getInt8(0),to.size,MaybeAlign(1));
    for(auto &field:p.copies) {
      const auto &sourceField=reverse?field.to:field.from;
      const auto &targetField=reverse?field.from:field.to;
      auto *src=b.CreateConstGEP1_64(b.getInt8Ty(),source,sourceField.bits/8);
      auto *dst=b.CreateConstGEP1_64(b.getInt8Ty(),target,targetField.bits/8);
      if(!field.enumeration.empty()) {
        auto *value=b.CreateAlignedLoad(IntegerType::get(ctx,sourceField.size),src,Align(1));
        Value *converted=ConstantInt::get(IntegerType::get(ctx,targetField.size),0);
        for(auto &pair:field.enumeration) {
          auto *matches=b.CreateICmpEQ(value,ConstantInt::get(ctx,reverse?pair.after:pair.before));
          converted=b.CreateSelect(matches,ConstantInt::get(ctx,reverse?pair.before:pair.after),converted);
        }
        b.CreateAlignedStore(converted,dst,Align(1));
      } else if(field.widen) {
        auto *value=b.CreateAlignedLoad(IntegerType::get(ctx,sourceField.size),src,Align(1));
        auto *targetType=IntegerType::get(ctx,targetField.size);
        Value *converted=reverse?b.CreateTrunc(value,targetType):
          field.signedValue?b.CreateSExt(value,targetType):b.CreateZExt(value,targetType);
        b.CreateAlignedStore(converted,dst,Align(1));
      } else b.CreateMemCpy(dst,MaybeAlign(1),src,MaybeAlign(1),field.from.size/8);
    }
    for(const auto &value:reverse?p.reverseDefaults:p.defaults) {
      auto *dst=b.CreateConstGEP1_64(b.getInt8Ty(),target,value.field.bits/8);
      b.CreateAlignedStore(ConstantInt::get(ctx,value.bits),dst,Align(1));
    }
    b.CreateRet(b.getInt32(0));
    b.SetInsertPoint(invalid);b.CreateRet(b.getInt32(-22));
    return PreservedAnalyses::none();
  }
};
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  auto pointerBytes=e2::elfPointerSize(elfPath);
  if(pointerBytes!=sizeof(void *)) fail("migration CLI requires this host's native pointer ABI");
  e2::BtfModel old(oldPath,pointerBytes),next(newPath,pointerBytes);auto p=plan(old,next);
  json::Array added;
  for(auto &f:p.added) added.push_back(json::Array{f.name,f.bits/8,f.size/8});
  json::Object report{{"old_type",oldName.getValue()},{"new_type",newName.getValue()},
    {"from",p.from.version},{"to",p.to.version},{"old_size",p.from.size},{"new_size",p.to.size},
    {"copied",int64_t(p.copies.size())},{"added",std::move(added)},{"observed",nullptr},{"owner",nullptr},
    {"field_paths",useFieldPaths.getValue()}};
  json::Array defaults;
  for(const auto &value:p.defaults)
    defaults.push_back(json::Object{{"field",value.field.name},{"value",value.value},
      {"offset",value.field.bits/8},{"bytes",value.field.size/8}});
  report["declared_defaults"]=std::move(defaults);
  json::Array preserved;
  for(const auto &field:p.preserved)
    preserved.push_back(json::Object{{"field",field.name},{"offset",field.bits/8},{"bytes",field.size/8},{"type",field.type}});
  report["preserved_in_place"]=std::move(preserved);
  json::Array removed,reverseDefaults;
  for(const auto &field:p.removed)
    removed.push_back(json::Array{field.name,field.bits/8,field.size/8});
  for(const auto &value:p.reverseDefaults)
    reverseDefaults.push_back(json::Object{{"field",value.field.name},{"value",value.value},
      {"offset",value.field.bits/8},{"bytes",value.field.size/8}});
  report["declared_removals"]=std::move(removed);
  report["declared_reverse_defaults"]=std::move(reverseDefaults);
  json::Array renamed;
  for(const auto &copy:p.copies) if(copy.from.name!=copy.to.name)
    renamed.push_back(json::Object{{"old_field",copy.from.name},{"new_field",copy.to.name},
      {"old_offset",copy.from.bits/8},{"new_offset",copy.to.bits/8},{"bytes",copy.from.size/8}});
  report["declared_renames"]=std::move(renamed);
  json::Array widened;
  for(const auto &copy:p.copies) if(copy.widen)
    widened.push_back(json::Object{{"old_field",copy.from.name},{"new_field",copy.to.name},
      {"old_bits",copy.from.size},{"new_bits",copy.to.size},{"signed",copy.signedValue},
      {"reverse_requires_representable_current_value",true}});
  report["declared_widens"]=std::move(widened);
  json::Array enumerations;
  for(const auto &field:p.copies)if(!field.enumeration.empty()) {
    json::Array values;
    for(const auto &pair:field.enumeration)values.push_back(json::Object{
      {"old_name",pair.beforeName},{"new_name",pair.afterName},
      {"old_bits",enum_migration::bits(pair.before)},{"new_bits",enum_migration::bits(pair.after)}});
    enumerations.push_back(json::Object{{"old_field",field.from.name},{"new_field",field.to.name},
      {"old_width",field.from.size},{"new_width",field.to.size},{"values",std::move(values)},
      {"unknown_values_refuse_before_stores",true},{"inverse_uses_current_value",true}});
  }
  report["declared_enums"]=std::move(enumerations);
  if(!reverseIrPath.empty()) {
    json::Array omitted;
    for(auto &f:p.added) omitted.push_back(json::Array{f.name,f.bits/8,f.size/8});
    report["reverse_projection"]=json::Object{{"from",p.to.version},{"to",p.from.version},
      {"source_size",p.to.size},{"target_size",p.from.size},
      {"copied",int64_t(p.copies.size())},{"omitted_fields",std::move(omitted)}};
  }
  if(!manifestPath.empty()) {
    auto manifest=e2::readJson(manifestPath);auto *root=manifest.getAsObject();
    auto *components=root?root->getArray("components"):nullptr;unsigned matches=0;
    if(!components) fail("component manifest missing components");
    for(auto &item:*components) if(auto *c=item.getAsObject()) {
      if(c->getString("object_type")!=oldName.getValue()) continue;
      matches++;
      if(c->getString("owned_type_version")!=p.from.version) fail("live BTF differs from component version");
      report["component"]=c->getString("id")->str();
    }
    if(matches!=1) fail("migration requires one discovered component");
  }
  json::Object constants{{"GM_FROM_VERSION",p.from.version},{"GM_TO_VERSION",p.to.version},
    {"GM_OLD_TYPE",oldName.getValue()},{"GM_NEW_TYPE",newName.getValue()},
    {"GM_OLD_SIZE",p.from.size},{"GM_NEW_SIZE",p.to.size}};
  if(p.added.size()==1) {
    constants["GM_ADDED_OFFSET"]=p.added[0].bits/8;constants["GM_ADDED_SIZE"]=p.added[0].size/8;
  }
  if(p.removed.size()==1) {
    constants["GM_REMOVED_OFFSET"]=p.removed[0].bits/8;
    constants["GM_REMOVED_SIZE"]=p.removed[0].size/8;
  }
  if(!observedName.empty()) {
    auto it=std::find_if(p.copies.begin(),p.copies.end(),[](auto &c){return c.from.name==observedName;});
    if(it==p.copies.end() || (it->from.size!=32 && it->from.size!=64) ||
        !btf_is_int(old.type(old.resolve(it->from.id)))) fail("observation needs copied 4/8-byte integer");
    report["observed"]=json::Object{{"name",observedName.getValue()},
      {"old_offset",it->from.bits/8},{"new_offset",it->to.bits/8},{"size",it->from.size/8}};
    constants["GM_OBSERVED_NAME"]=observedName.getValue();constants["GM_OBSERVED_SIZE"]=it->from.size/8;
    constants["GM_OBSERVED_OLD_OFFSET"]=it->from.bits/8;constants["GM_OBSERVED_OFFSET"]=it->to.bits/8;
    constants["GM_OBSERVED_NEW_SIZE"]=it->to.size/8;
  }
  if(!ownerName.empty()) {
    auto &owner=old.oneLayout(ownerName);std::vector<e2::Field> matches;
    for(auto &f:owner.fields) {
      auto *t=old.type(old.resolve(f.id));
      if(btf_is_ptr(t) && old.resolve(t->type)==p.from.root) matches.push_back(f);
    }
    if(matches.size()!=1 || matches[0].bits%8 || matches[0].width) fail("owner needs one aligned pointer to child");
    constants["GM_OWNER_TYPE"]=ownerName.getValue();constants["GM_OWNER_POINTER_OFFSET"]=matches[0].bits/8;
    report["owner"]=json::Object{{"type",ownerName.getValue()},{"field",matches[0].name},{"offset",matches[0].bits/8}};
  }
  // Headers contain layout data and a declaration only; migration code is IR.
  for(auto &path:{headerPath.getValue(),bpfHeader.getValue()}) if(!path.empty()) {
    std::ofstream header(path);if(!header) fail("cannot write layout header");
    header<<"/* BTF-generated layout data; migration body is LLVM IR. */\n#pragma once\n";
    std::map<std::string,std::string> sorted;
    for(auto &constant:constants) sorted[constant.first.str()]=e2::canonical(constant.second);
    for(auto &constant:sorted) header<<"#define "<<constant.first<<' '<<constant.second<<'\n';
    // Generation storage is data for the existing Native population owner.
    // Its fields use the same declared-default order as the conversion plan.
    unsigned generationBytes=0;
    for(const auto &value:p.defaults)generationBytes+=value.field.size/8;
    header<<"#define GM_GENERATION_COUNT "<<p.defaults.size()<<"\n#define GM_GENERATION_BYTES "<<generationBytes<<"\n#define GM_GENERATION_RANGES {";
    for(unsigned i=0;i<p.defaults.size();++i){
      if(i)header<<',';
      header<<'{'<<p.defaults[i].field.bits/8<<','<<p.defaults[i].field.size/8<<'}';
    }
    header<<"}\n#define GM_GENERATION_DEFAULTS {";
    bool separator=false;
    for(const auto &value:p.defaults)for(unsigned byte=0;byte<value.field.size/8;++byte){
      if(separator)header<<',';separator=true;
      header<<value.bits.extractBitsAsZExtValue(8,byte*8);
    }
    header<<"}\n";
    if(!p.preserved.empty()) {
      auto ordered=p.preserved;
      std::sort(ordered.begin(),ordered.end(),[](auto &a,auto &b){return a.bits<b.bits;});
      header<<"#define GM_PRESERVED_COUNT "<<ordered.size()<<"\n#define GM_PRESERVED_RANGES {";
      for(unsigned i=0;i<ordered.size();++i){if(i)header<<',';header<<'{'<<ordered[i].bits/8<<','<<ordered[i].size/8<<'}';}
      header<<"}\n";
    }
    if(path==headerPath) {
      header<<"#include <stddef.h>\nint gm_migrate_generated(const void *,size_t,void *,size_t);\n";
      if(!reverseIrPath.empty())
        header<<"int gm_migrate_reverse_generated(const void *,size_t,void *,size_t);\n";
    }
  }
  auto emit=[&](const std::string &path,bool reverse) {
    LLVMContext ctx;Module module(reverse?"btf-reverse-projection":"btf-migration",ctx);
    module.setTargetTriple(sys::getDefaultTargetTriple());
    module.setDataLayout(pointerBytes==8?"e-p:64:64":"e-p:32:32");
    ModuleAnalysisManager analyses;PassBuilder pb;pb.registerModuleAnalyses(analyses);
    ModulePassManager passes;passes.addPass(VersionMigration(p,reverse));passes.run(module,analyses);
    if(verifyModule(module,&errs())) fail("invalid generated migration IR");
    std::error_code error;raw_fd_ostream output(path,error,sys::fs::OF_None);
    if(error) fail(error.message());WriteBitcodeToFile(module,output);
  };
  // Every field change is planned explicitly. Reverse output alone never
  // authorizes dropping semantic state or bypassing type/bitfield restrictions.
  if(!reverseIrPath.empty() && reverseIrPath.getValue()==irPath.getValue())
    fail("forward and reverse output paths coincide");
  emit(irPath,false);
  if(!reverseIrPath.empty()) emit(reverseIrPath,true);
  outs()<<e2::canonical(e2::Json(std::move(report)))<<'\n';
}

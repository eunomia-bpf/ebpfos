// SPDX-License-Identifier: GPL-2.0-only
// BTF schema migration emitted as LLVM IR; the native backend owns codegen.
#include "../../ownership/btf_model.h"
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
using namespace llvm;
static cl::opt<std::string> oldPath("old-btf",cl::Required),newPath("new-btf",cl::Required);
static cl::opt<std::string> oldName("old-type",cl::Required),newName("new-type",cl::Required);
static cl::opt<std::string> elfPath("elf",cl::Required),headerPath("out",cl::Required);
static cl::opt<std::string> irPath("llvm-out",cl::Required),bpfHeader("bpf-out");
static cl::opt<std::string> reverseIrPath("reverse-llvm-out",
  cl::desc("Emit retained-field reverse projection; caller proves omitted fields unobservable"));
static cl::opt<std::string> observedName("observe-field"),ownerName("owner-type"),manifestPath("component-manifest");
struct Copy { e2::Field from,to; };
struct Plan {
  const e2::Layout &from,&to;
  std::vector<Copy> copies;
  std::vector<e2::Field> added;
};
static void fail(const std::string &message) { report_fatal_error(StringRef(message)); }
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
static Plan plan(e2::BtfModel &old,e2::BtfModel &next) {
  Plan p{old.oneLayout(oldName),next.oneLayout(newName),{}, {}};
  ranges(p.from.fields,p.from.size); ranges(p.to.fields,p.to.size);
  std::map<std::string,e2::Field> before,after;
  for(auto &f:p.from.fields) if(!before.emplace(f.name,f).second) fail("duplicate old field: "+f.name);
  for(auto &f:p.to.fields) if(!after.emplace(f.name,f).second) fail("duplicate new field: "+f.name);
  for(auto &entry:before) {
    auto it=after.find(entry.first);
    if(it==after.end()) fail("removed field needs migration policy: "+entry.first);
    if(entry.second.type!=it->second.type || entry.second.size!=it->second.size)
      fail("changed field needs migration policy: "+entry.first);
    p.copies.push_back({entry.second,it->second});
  }
  for(auto &entry:after) if(!before.count(entry.first)) p.added.push_back(entry.second);
  bool moved=std::any_of(p.copies.begin(),p.copies.end(),
      [](const Copy &copy){return copy.from.bits!=copy.to.bits;});
  if(p.added.empty() && !moved)
    fail("migration requires a changed layout");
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
    auto *entry=BasicBlock::Create(ctx,"entry",f), *copy=BasicBlock::Create(ctx,"copy",f),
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
    b.CreateCondBr(b.CreateOr(bad,overlap),invalid,copy);
    b.SetInsertPoint(copy);
    b.CreateMemSet(target,b.getInt8(0),to.size,MaybeAlign(1));
    for(auto &field:p.copies) {
      const auto &sourceField=reverse?field.to:field.from;
      const auto &targetField=reverse?field.from:field.to;
      auto *src=b.CreateConstGEP1_64(b.getInt8Ty(),source,sourceField.bits/8);
      auto *dst=b.CreateConstGEP1_64(b.getInt8Ty(),target,targetField.bits/8);
      b.CreateMemCpy(dst,MaybeAlign(1),src,MaybeAlign(1),field.from.size/8);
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
    {"copied",int64_t(p.copies.size())},{"added",std::move(added)},{"observed",nullptr},{"owner",nullptr}};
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
  if(!observedName.empty()) {
    auto it=std::find_if(p.copies.begin(),p.copies.end(),[](auto &c){return c.from.name==observedName;});
    if(it==p.copies.end() || (it->from.size!=32 && it->from.size!=64) ||
        !btf_is_int(old.type(old.resolve(it->from.id)))) fail("observation needs copied 4/8-byte integer");
    report["observed"]=json::Object{{"name",observedName.getValue()},
      {"old_offset",it->from.bits/8},{"new_offset",it->to.bits/8},{"size",it->from.size/8}};
    constants["GM_OBSERVED_NAME"]=observedName.getValue();constants["GM_OBSERVED_SIZE"]=it->from.size/8;
    constants["GM_OBSERVED_OLD_OFFSET"]=it->from.bits/8;constants["GM_OBSERVED_OFFSET"]=it->to.bits/8;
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
  // Plan the original additive change first. Reverse output does not relax
  // forward deletion/type/bitfield checks or authorize dropping semantic state.
  if(!reverseIrPath.empty() && reverseIrPath.getValue()==irPath.getValue())
    fail("forward and reverse output paths coincide");
  emit(irPath,false);
  if(!reverseIrPath.empty()) emit(reverseIrPath,true);
  outs()<<e2::canonical(e2::Json(std::move(report)))<<'\n';
}

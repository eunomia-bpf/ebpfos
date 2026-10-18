// SPDX-License-Identifier: GPL-2.0-only
// Resolve retained typed IR against an execution image before ELF emission.
// Only image-local instruction bindings and named per-CPU coordinates change.
#include "cpu_relocations.h"
#include "cpu_descriptor_storage.h"
#include "../native_set/call_witness.h"
#include <llvm/IR/DIBuilder.h>
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/InlineAsm.h>
#include <llvm/IR/ReplaceConstant.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <stdexcept>

using namespace llvm;
using namespace ebpfos::component_link;
namespace {
uint64_t number(Metadata *value) {
 auto *integer = mdconst::dyn_extract_or_null<ConstantInt>(value);
 if (!integer || integer->getValue().getActiveBits() > 64)
  throw std::runtime_error("invalid image coordinate metadata");
 return integer->getZExtValue();
}
Metadata *constant(LLVMContext &context, unsigned bits, uint64_t value) {
 return ConstantAsMetadata::get(ConstantInt::get(IntegerType::get(context, bits), value));
}
std::string prefix(unsigned id, uint64_t payload) {
 unsigned char bytes[] = {0xb7, (unsigned char)(0x30 | (payload & 15)),
  (unsigned char)(payload >> 4), (unsigned char)(payload >> 12),
  (unsigned char)(payload >> 20), (unsigned char)(payload >> 28),
  (unsigned char)(payload >> 36), (unsigned char)(payload >> 44),
  0x85, 0x40, 0, 0, (unsigned char)id, (unsigned char)(id >> 8),
  (unsigned char)(id >> 16), (unsigned char)(id >> 24)};
 std::string result; char part[16];
 for (unsigned i = 0; i < sizeof(bytes); ++i) {
  snprintf(part, sizeof(part), "%s0x%02x", i % 8 ? "," : ".byte ", bytes[i]);
  result += part; if (i == 7) result += '\n';
 }
 return result;
}
struct Link {
 Module &module; ebpfos::BTF &old, &next; Relocations &types;
 ebpfos::CpuAreaView before{}, after{};
 bool cpu = false, identicalCpuLayout = false;
 json::Array coordinates;
 unsigned instructions = 0, gepChanges = 0, descriptorChanges = 0, materializedInstructions = 0, mergedRoots = 0;
 std::map<Instruction *, std::pair<unsigned,int64_t>> origins;
 SmallPtrSet<Value *,32> cpuRoots;

 Link(Module &m, ebpfos::BTF &a, ebpfos::BTF &b, Relocations &r)
     : module(m), old(a), next(b), types(r) {
  auto x = ebpfos::cpuAreaView(old), y = ebpfos::cpuAreaView(next);
  if (x && y) {
   before = *x; after = *y; cpu = true;
   std::set<std::pair<unsigned,unsigned>> compared;
   identicalCpuLayout=types.sameTags(before.variable,after.variable) &&
       old.sameGraph(before.type,types.delta+after.type,compared);
   // Function-pointer members can carry verifier contracts in parameter
   // names. Ordinary C argument spellings do not affect storage identity.
   for(auto [a,b]:compared) {
    const auto *left=old.type(a), *right=old.type(b);
    if(!identicalCpuLayout || !btf_is_func_proto(left))continue;
    for(unsigned i=0;i<btf_vlen(left);++i) {
     StringRef first=btf__name_by_offset(old.data,btf_params(left)[i].name_off);
     StringRef second=btf__name_by_offset(old.data,btf_params(right)[i].name_off);
     if((first.contains("__") || second.contains("__")) && first!=second)
      identicalCpuLayout=false;
    }
   }
  }
  for (Function &f : module) for (Instruction &i : llvm::instructions(f)) {
   ++instructions;
   if (auto *node = i.getMetadata("ebpfos.btf.pointee")) {
    if (node->getNumOperands() != 2) throw std::runtime_error("invalid source pointee");
    origins[&i] = {unsigned(number(node->getOperand(0))), int64_t(number(node->getOperand(1)))};
   }
  }
  // PHIs and selects retain the selected CPU address, even when different
  // source paths obtained it with different helper calls. Track the common
  // allocation through those merges without changing the selected value.
  // Start at real roots, then remove merges with any unrelated input. This
  // handles grounded loop PHIs while excluding ungrounded cycles and NULL.
  SmallVector<Value *,32> pending;
  for (GlobalVariable &global : module.globals())
   if (directRoot(&global)) {cpuRoots.insert(&global);pending.push_back(&global);}
  for (Function &f : module) for (Instruction &i : llvm::instructions(f))
   if (directRoot(&i)) {cpuRoots.insert(&i);pending.push_back(&i);}
  for (unsigned i=0;i<pending.size();++i) for (User *user:pending[i]->users())
   if ((isa<PHINode>(user) || isa<SelectInst>(user)) && cpuRoots.insert(user).second)
    pending.push_back(user);
  SmallVector<Value *,16> invalid;
  for (Value *value:pending) {
   if (directRoot(value)) continue;
   auto accepts=[&](Value *input){return cpuRoots.contains(input);};
   bool valid=false;
   if (auto *phi=dyn_cast<PHINode>(value)) valid=llvm::all_of(phi->incoming_values(),accepts);
   if (auto *select=dyn_cast<SelectInst>(value))
    valid=accepts(select->getTrueValue()) && accepts(select->getFalseValue());
   if (!valid && cpuRoots.erase(value)) invalid.push_back(value);
  }
  for (unsigned i=0;i<invalid.size();++i) for (User *user:invalid[i]->users())
   if ((isa<PHINode>(user) || isa<SelectInst>(user)) && cpuRoots.erase(user))
    invalid.push_back(user);
  for (Value *value:cpuRoots) if (auto *operation=dyn_cast<Instruction>(value)) {
   mergedRoots+=!directRoot(value);
   auto origin=origins.find(operation);
   if (origin!=origins.end() && (!cpu || origin->second!=std::pair<unsigned,int64_t>{before.type,0}))
    throw std::runtime_error("CPU root disagrees with source coordinate");
  }
 }
 unsigned targetType(unsigned id) {
  // Zero is the existing unknown/void pointee marker, not an allocated
  // storage type. Preserve that absence of provenance across image changes.
  if (!id) return 0;
  if (cpu && id == before.type) return after.type;
  unsigned target = types.type(id);
  if (!target) throw std::runtime_error("unmatched source storage type " + std::to_string(id) + " " + old.name(id));
  return target;
 }
 unsigned coordinate(uint64_t offset, unsigned width, StringRef function) {
  if (!cpu) throw std::runtime_error("missing native CPU area");
  auto mapped = cpuCoordinate(types, before, after, offset, width);
  if (!mapped) throw std::runtime_error("unbound CPU allocation at " + std::to_string(offset));
  coordinates.push_back(json::Object{{"function",function.str()}, {"symbol",mapped->symbol},
      {"old_offset",int64_t(offset)}, {"new_offset",int64_t(mapped->offset)}, {"width",int(width)}});
  return mapped->offset;
 }
 bool directRoot(Value *value) {
  if (auto *global = dyn_cast<GlobalVariable>(value)) return global->getMetadata("ebpfos.percpu.area.root");
  auto *call = dyn_cast<CallBase>(value);
  if (!call || !call->arg_size()) return false;
  auto *cast = dyn_cast<ConstantExpr>(call->getCalledOperand());
  if (!cast || cast->getOpcode() != Instruction::IntToPtr) return false;
  auto *id = dyn_cast<ConstantInt>(cast->getOperand(0));
  auto *root = dyn_cast<GlobalVariable>(call->getArgOperand(0));
  return id && (id->equalsInt(153) || id->equalsInt(154)) && root && root->getMetadata("ebpfos.percpu.area.root");
 }
 bool wholeRoot(Value *value) {return cpuRoots.contains(value);}
 void addresses() {
  // A constant-expression GEP names the same allocation as an instruction
  // GEP. Expose its instruction uses to the ordinary coordinate checks,
  // including nested ptrtoint/arithmetic and PHI predecessor placement.
  // Initializers and escaping whole roots still face the checks below.
  SmallVector<Constant *,4> roots;
  for(GlobalVariable &global:module.globals())if(wholeRoot(&global))roots.push_back(&global);
  if(convertUsersOfConstantsToInstructions(roots)) {
   unsigned after=0;
   for(Function &function:module)after+=std::distance(inst_begin(function),inst_end(function));
   materializedInstructions=after-instructions;
  }
  for(Constant *root:roots)root->removeDeadConstantUsers();
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function)) {
   auto *gep = dyn_cast<GetElementPtrInst>(&instruction); if (!gep) continue;
   auto origin = origins.find(gep);
   bool directRoot = wholeRoot(gep->getPointerOperand());
   if (!directRoot && (origin == origins.end() || !cpu || origin->second.first != before.type)) continue;
   Value *base = gep->getPointerOperand(); int64_t oldBase = 0;
   if (!wholeRoot(base)) {
    auto known = origins.find(dyn_cast<Instruction>(base));
    if (known == origins.end() || known->second.first != before.type)
     throw std::runtime_error("CPU GEP has no original coordinate");
    oldBase = known->second.second;
   }
   APInt displacement(64,0);
   if (!gep->accumulateConstantOffset(module.getDataLayout(), displacement)) {
    // Numeric BTF IDs can change while every allocation and field stays at
    // the same byte coordinate. Preserve an unclassified dynamic address in
    // that case; this proves no index bound or pointer fact. A source marker
    // claiming a constant coordinate must still agree with the actual GEP.
    if (identicalCpuLayout && origin==origins.end()) continue;
    throw std::runtime_error("dynamic CPU root address needs symbolic source emission");
   }
   int64_t oldOffset = origin == origins.end() ? displacement.getSExtValue() : origin->second.second;
   if (origin != origins.end() && origin->second.first != before.type)
    throw std::runtime_error("CPU GEP has a different source allocation");
   if (origin == origins.end()) origins[gep] = {before.type,oldOffset};
   if (oldOffset < 0 || oldBase < 0) throw std::runtime_error("negative CPU address");
   int64_t target = coordinate(oldOffset, 1, function.getName());
   int64_t parent = wholeRoot(base) ? 0 : coordinate(oldBase, 1, function.getName());
   if (displacement.getSExtValue() != oldOffset - oldBase)
    throw std::runtime_error("CPU GEP source displacement is not exact");
   if (target - parent == displacement.getSExtValue()) continue;
   if (!gep->getSourceElementType()->isIntegerTy(8) || gep->getNumIndices() != 1 ||
       !isa<ConstantInt>(gep->getOperand(1)))
    throw std::runtime_error("changed CPU address needs symbolic source emission");
   auto *index = cast<ConstantInt>(gep->getOperand(1));
   gep->setOperand(1, ConstantInt::get(index->getType(), target - parent, true)); ++gepChanges;
  }
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function)) {
   Value *pointer=nullptr; Type *value=nullptr;
   if (auto *load=dyn_cast<LoadInst>(&instruction)) {pointer=load->getPointerOperand();value=load->getType();}
   if (auto *store=dyn_cast<StoreInst>(&instruction)) {pointer=store->getPointerOperand();value=store->getValueOperand()->getType();}
   auto origin=origins.find(dyn_cast_or_null<Instruction>(pointer));
   if (origin!=origins.end() && cpu && origin->second.first==before.type)
    coordinate(origin->second.second,module.getDataLayout().getTypeStoreSize(value),function.getName());
  }
  // A root is an allocation template, not an arbitrary integer base. Unknown
  // arithmetic or escaping whole-root addresses need source-level emission.
  auto check = [&](Value &root) {
   for (User *user : root.users()) {
    if (isa<GetElementPtrInst>(user) || isa<DbgInfoIntrinsic>(user)) continue;
    if ((isa<PHINode>(user) || isa<SelectInst>(user)) && wholeRoot(user)) continue;
    if (auto *compare=dyn_cast<ICmpInst>(user)) {
     if ((compare->getOperand(0)==&root && isa<ConstantPointerNull>(compare->getOperand(1))) ||
         (compare->getOperand(1)==&root && isa<ConstantPointerNull>(compare->getOperand(0)))) continue;
    }
    if (auto *call=dyn_cast<CallBase>(user)) {
     if (wholeRoot(call) || call->getMetadata("ebpfos.koperation.func")) continue;
    }
    throw std::runtime_error("CPU root use needs symbolic source emission");
   }
  };
  for (GlobalVariable &global : module.globals()) if (wholeRoot(&global)) check(global);
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function))
   if (wholeRoot(&instruction)) check(instruction);
 }
 void root() {
  for (GlobalVariable &global : module.globals()) {
   if (!global.getMetadata("ebpfos.percpu.area.root")) continue;
   if (!cpu || global.hasInitializer() || global.getSection() != ".ksyms" || global.getName() != "__percpu_area")
    throw std::runtime_error("invalid native CPU template");
   auto *description = global.getMetadata("ebpfos.percpu.area.root");
   auto *symbol = global.getMetadata("ebpfos.percpu.symbol");
   if (!symbol || description->getNumOperands() != 1 || symbol->getNumOperands() != 2 ||
       number(description->getOperand(0)) != before.size ||
       number(symbol->getOperand(0)) != before.variable || number(symbol->getOperand(1)) != before.type)
    throw std::runtime_error("CPU template disagrees with source image");
   auto &context = module.getContext();
   global.setMetadata("ebpfos.percpu.area.root", MDNode::get(context,constant(context,32,after.size)));
   global.setMetadata("ebpfos.percpu.symbol", MDNode::get(context,
       {constant(context,32,after.variable),constant(context,32,after.type)}));
   SmallVector<DIGlobalVariableExpression *,2> debug; global.getDebugInfo(debug);
   DIBuilder builder(module,true);
   for (auto *expression : debug) {
    auto *variable = expression->getVariable(); auto *type = dyn_cast<DICompositeType>(variable->getType());
    if (!type || !variable->isDistinct() || type->getName() != "__percpu_layout" ||
        type->getSizeInBits() != uint64_t(before.size)*8 || !type->getElements().empty() ||
        !type->getAnnotations().empty() || expression->getExpression()->getNumElements())
     throw std::runtime_error("CPU template has an incompatible declaration");
    auto *updated = builder.createStructType(type->getScope(),type->getName(),type->getFile(),type->getLine(),
        uint64_t(after.size)*8,type->getAlignInBits(),type->getFlags(),nullptr,builder.getOrCreateArray({}));
    variable->replaceOperandWith(3,updated);
   }
   builder.finalize();
  }
 }
 void symbols() {
  for (GlobalVariable &global : module.globals()) {
   auto *node=global.getMetadata("ebpfos.percpu.symbol");
   if (!node || global.getMetadata("ebpfos.percpu.area.root")) continue;
   if (!cpu || node->getNumOperands()!=2) throw std::runtime_error("invalid CPU symbol binding");
   unsigned variable=number(node->getOperand(0)), type=number(node->getOperand(1));
   auto *record=old.type(variable);
   auto candidates=next.find(BTF_KIND_VAR,global.getName());
   if (!record || !btf_is_var(record) || old.name(variable)!=global.getName() || record->type!=type ||
       candidates.size()!=1 || !types.equal(type,next.type(candidates[0])->type))
    throw std::runtime_error("CPU source symbol no longer has its original C layout");
   auto &context=module.getContext(); unsigned targetType=next.type(candidates[0])->type;
   global.setMetadata("ebpfos.percpu.symbol",MDNode::get(context,
       {constant(context,32,candidates[0]),constant(context,32,targetType)}));
   if (auto *area=global.getMetadata("ebpfos.percpu.area")) {
    auto offset=ebpfos::cpuAreaOffset(next,after,global.getName(),targetType);
    auto previous=ebpfos::cpuAreaOffset(old,before,global.getName(),type);
    if (area->getNumOperands()!=4 || !offset || !previous || number(area->getOperand(0))!=before.variable ||
        number(area->getOperand(1))!=before.type || number(area->getOperand(2))!=*previous ||
        number(area->getOperand(3))!=before.size)
     throw std::runtime_error("CPU source symbol disagrees with original coordinates");
    global.setMetadata("ebpfos.percpu.area",MDNode::get(context,{constant(context,32,after.variable),
        constant(context,32,after.type),constant(context,32,*offset),constant(context,32,after.size)}));
   }
   if (auto *producer=global.getMetadata("ebpfos.percpu.pointer-producer")) {
    if (producer->getNumOperands()!=1) throw std::runtime_error("invalid CPU pointer producer");
    unsigned function=number(producer->getOperand(0));
    auto targets=next.find(BTF_KIND_FUNC,old.name(function));
    if (targets.size()!=1 || !types.equal(old.type(function)->type,next.type(targets[0])->type))
     throw std::runtime_error("CPU pointer producer contract changed");
    global.setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(context,constant(context,32,targets[0])));
   }
  }
 }
 MDNode *nativeRecord(MDNode *record) {
  if (record->getNumOperands()!=4) throw std::runtime_error("invalid native entry binding");
  auto *source=dyn_cast<MDString>(record->getOperand(0));
  auto *name=dyn_cast<MDString>(record->getOperand(1));
  unsigned id=number(record->getOperand(2)), prototype=number(record->getOperand(3));
  auto *function=old.type(id);
  if (!source || !name || !function || !btf_is_func(function) ||
      old.name(id)!=name->getString() || function->type!=prototype)
   throw std::runtime_error("native entry disagrees with original image");
  auto targets=next.find(BTF_KIND_FUNC,name->getString());
  if (targets.empty())
   throw std::runtime_error("missing native entry: " + name->getString().str());
  if (targets.size()!=1)
   throw std::runtime_error("ambiguous native entry: " + name->getString().str());
  if (!types.equal(prototype,next.type(targets[0])->type))
   throw std::runtime_error("native entry prototype changed: " + name->getString().str());
  auto &context=module.getContext();
  return MDNode::get(context,{source,name,constant(context,32,targets[0]),
      constant(context,32,next.type(targets[0])->type)});
 }
 void nativeEntries() {
  // Recover a valid optimizer witness against the old image before IDs move.
  // An invalid old witness must not accidentally match IDs in the new image.
  ebpfos::native_set::restoreNativeCallWitnesses(module);
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function))
   if (auto *call=dyn_cast<CallBase>(&instruction))call->removeFnAttr("ebpfos.native.call");
  for (Function &function : module) {
   if (auto *record=function.getMetadata("ebpfos.native.entry"))
    function.setMetadata("ebpfos.native.entry",nativeRecord(record));
   for (Instruction &instruction : llvm::instructions(function))
    if (auto *record=instruction.getMetadata("ebpfos.native.entry"))
     instruction.setMetadata("ebpfos.native.entry",nativeRecord(record));
  }
  if (auto *table=module.getNamedMetadata("ebpfos.native.entries"))
   for (unsigned i=0;i<table->getNumOperands();++i) table->setOperand(i,nativeRecord(table->getOperand(i)));
  // Stamp only the actual checked call after both call and declaration move.
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function))
   if (auto *call=dyn_cast<CallBase>(&instruction))
    if (auto *record=ebpfos::native_set::checkedNativeCall(*call))
     ebpfos::native_set::markNativeCall(*call,const_cast<MDNode *>(record));
 }
 void descriptors() {
  std::map<unsigned,std::string> names;
  auto *table = module.getNamedMetadata("ebpfos.koperation.bindings");
  if (table) for (auto *row : table->operands()) {
   auto *name = row->getNumOperands()==2 ? dyn_cast<MDString>(row->getOperand(0)) : nullptr;
   if (!name) throw std::runtime_error("invalid source instruction binding");
   unsigned id = number(row->getOperand(1));
   if (names.count(id) && names[id] != name->getString()) throw std::runtime_error("ambiguous instruction binding");
   names[id] = name->getString().str();
  }
  for (Function &function : module) for (Instruction &instruction : llvm::instructions(function)) {
   auto *call = dyn_cast<CallInst>(&instruction); if (!call) continue;
   auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand()); if (!assembly) continue;
   auto attribute = call->getFnAttr("ebpfos.koperation.func"), payload = call->getFnAttr("ebpfos.koperation.payload");
   if (!attribute.isStringAttribute() && !payload.isStringAttribute()) continue;
   unsigned id; uint64_t data;
   if (!attribute.isStringAttribute() || !payload.isStringAttribute() ||
       attribute.getValueAsString().getAsInteger(10,id) || payload.getValueAsString().getAsInteger(10,data))
    throw std::runtime_error("invalid source instruction attributes");
   // Some retained typed-pointer producers emitted a descriptor without
   // adding its row to the module table. Resolve that already emitted use
   // from the supplied source image, never from the target ID or environment.
   // This records identity only: target prototype, payload, instruction bytes
   // and the ordinary verifier still check the complete operation below.
   if (!names.count(id)) {
    const auto *record=old.type(id);
    std::string spelling=old.name(id); StringRef name=spelling;
    if (!record || !btf_is_func(record) || !name.consume_front("bpf_ebpfos_kop_") || name.empty())
     throw std::runtime_error("missing source instruction descriptor");
    names[id]=name.str();
   }
   if (!names.count(id) || old.name(id) != "bpf_ebpfos_kop_"+names[id])
    throw std::runtime_error("instruction disagrees with source binding");
   auto candidates = next.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_"+names[id]);
   if (candidates.size()!=1 || !types.equal(old.type(id)->type,next.type(candidates[0])->type))
    throw std::runtime_error("incompatible target instruction prototype");
   unsigned target = candidates[0]; uint64_t updated = data;
   bool area = StringRef(names[id]).starts_with("percpu_area_");
   if (area) {
    // The defined descriptor formats carry either an ID, an immediate word,
    // flags, or just a displacement above the existing offset field.
    unsigned offsetBits = 24, width = 0;
    bool identity = StringRef(names[id]).starts_with("percpu_area_read");
    MDNode *effect = nullptr; StringRef effectName;
    for (StringRef key : {"ebpfos.koperation.percpu-store","ebpfos.koperation.percpu-regstore",
                         "ebpfos.koperation.percpu-rmw","ebpfos.koperation.percpu-cmpxchg"})
     if (auto *node = call->getMetadata(key)) {
      if (effect) throw std::runtime_error("ambiguous CPU instruction effect");
      effect=node; effectName=key;
     }
    if (effect) {
     if (effect->getNumOperands()<2) throw std::runtime_error("incomplete CPU effect");
     width=number(effect->getOperand(0))/8;
     if (effectName=="ebpfos.koperation.percpu-store") offsetBits=20;
    } else if (identity) {
     unsigned bits;
     if (StringRef(names[id]).drop_front(StringRef("percpu_area_read").size()).getAsInteger(10,bits))
      throw std::runtime_error("unknown CPU read width");
     width=bits/8;
    } else throw std::runtime_error("CPU descriptor lacks source footprint");
    uint64_t mask=(uint64_t(1)<<offsetBits)-1, offset=data&mask;
    if (!width || (width!=1 && width!=2 && width!=4 && width!=8) ||
        (effect && number(effect->getOperand(1))!=offset) || (identity && (data>>24)!=id))
     throw std::runtime_error("CPU payload disagrees with its footprint");
    auto *operand = call->arg_size() ? call->getArgOperand(0)->stripPointerCasts() : nullptr;
    auto *global = dyn_cast_or_null<GlobalVariable>(operand);
    // With an exactly unchanged CPU storage graph, retain the original
    // derived operand and let normal verification check its arithmetic.
    // Changed layouts still require the existing direct symbolic template.
    if (!global && identicalCpuLayout && operand)
     global=dyn_cast<GlobalVariable>(getUnderlyingObject(operand));
    bool relative=(!global || !global->getMetadata("ebpfos.percpu.area.root")) &&
        relativeCpuDescriptor(types,operand,offset,width,module.getDataLayout());
    if ((!global || !global->getMetadata("ebpfos.percpu.area.root")) && !relative)
     throw std::runtime_error("CPU descriptor operand needs symbolic source emission");
    unsigned shifted=relative ? offset:coordinate(offset,width,function.getName());
    if (shifted>mask) throw std::runtime_error("target CPU displacement exceeds descriptor format");
    updated=(data&~mask)|shifted;
    if (identity) updated=(uint64_t(target)<<24)|shifted;
    if (effect) {
     SmallVector<Metadata *,3> operands(effect->op_begin(),effect->op_end());
     operands[1]=constant(module.getContext(),32,shifted);
     call->setMetadata(effectName,MDNode::get(module.getContext(),operands));
    }
   } else if (data==id) updated=target;
   else if ((data>>8)==id) updated=(uint64_t(target)<<8)|(data&255);
   else if ((data>>24)==id) updated=(uint64_t(target)<<24)|(data&0xffffff);
   else if (!(call->getMetadata("ebpfos.koperation.percpu-rmw") || call->getMetadata("ebpfos.koperation.percpu-cmpxchg")))
    throw std::runtime_error("unsupported instruction payload format");
   auto oldPrefix=prefix(id,data); StringRef text=assembly->getAsmString();
   if (!text.starts_with(oldPrefix)) throw std::runtime_error("instruction bytes disagree with their descriptor");
   if (id!=target || data!=updated) {
    auto afterText=prefix(target,updated)+text.drop_front(oldPrefix.size()).str();
    call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),afterText,assembly->getConstraintString(),
        assembly->hasSideEffects(),assembly->isAlignStack(),assembly->getDialect(),assembly->canThrow()));
    ++descriptorChanges;
   }
   auto &context=module.getContext();
   call->addFnAttr(Attribute::get(context,"ebpfos.koperation.func",std::to_string(target)));
   call->addFnAttr(Attribute::get(context,"ebpfos.koperation.payload",std::to_string(updated)));
   call->setMetadata("ebpfos.koperation.func",MDNode::get(context,constant(context,32,target)));
   call->setMetadata("ebpfos.koperation.payload",MDNode::get(context,constant(context,64,updated)));
  }
  if (!table && !names.empty()) table=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  if (table) {
   table->clearOperands();
   for (auto &[id,name] : names) {
    auto target=next.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_"+name);
    if (target.size()==1) table->addOperand(MDNode::get(module.getContext(),
        {MDString::get(module.getContext(),name),constant(module.getContext(),32,target[0])}));
   }
  }
 }
 void annotations() {
  auto &context=module.getContext();
  for (Function &function : module) {
   for (Argument &argument : function.args()) {
    auto attribute=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.btf.pointee");
    if (!attribute.isStringAttribute()) continue;
    unsigned id;
    if (attribute.getValueAsString().getAsInteger(10,id)) throw std::runtime_error("invalid source argument type");
    argument.addAttr(Attribute::get(context,"ebpfos.btf.pointee",std::to_string(targetType(id))));
   }
   for (Instruction &instruction : llvm::instructions(function))
    for (StringRef key : {"ebpfos.btf.pointee","ebpfos.btf.access"}) if (auto *node=instruction.getMetadata(key)) {
     if (node->getNumOperands()!=(key=="ebpfos.btf.access"?3u:2u)) throw std::runtime_error("invalid BTF access metadata");
     unsigned id=number(node->getOperand(0)); uint64_t offset=number(node->getOperand(1));
     if (cpu && id==before.type && !(key=="ebpfos.btf.pointee" && wholeRoot(&instruction))) {
      unsigned width=1;
      if (auto *load=dyn_cast<LoadInst>(&instruction)) width=module.getDataLayout().getTypeStoreSize(load->getType());
      if (auto *store=dyn_cast<StoreInst>(&instruction)) width=module.getDataLayout().getTypeStoreSize(store->getValueOperand()->getType());
      offset=coordinate(offset,width,function.getName());
     }
     SmallVector<Metadata *,3> operands{constant(context,64,targetType(id)),constant(context,64,offset)};
     if (node->getNumOperands()==3) operands.push_back(constant(context,64,targetType(number(node->getOperand(2)))));
     instruction.setMetadata(key,MDNode::get(context,operands));
    }
  }
 }
};
}
int main(int argc,char **argv) {
 if (argc!=5) { errs()<<"usage: image-link INPUT.bc SOURCE_BTF TARGET_BTF OUTPUT.bc\n"; return 2; }
 try {
  LLVMContext context; SMDiagnostic error; auto module=parseIRFile(argv[1],error,context);
  if (!module) { error.print(argv[0],errs()); return 3; }
  ebpfos::BTF old(argv[2]),next(argv[3]); if (!old.data || !next.data) return 4;
  int first=btf__add_btf(old.data,next.data); if (first<1) return 4;
  unsigned delta=first-1;
  for (auto &[id,tags]:next.storageDeclTags) old.storageDeclTags[id+delta]=tags;
  Relocations types(old,next,delta); Link link(*module,old,next,types);
  link.addresses(); link.descriptors(); link.annotations(); link.symbols(); link.nativeEntries(); link.root();
  if (verifyModule(*module,&errs())) return 5;
  std::error_code ec; raw_fd_ostream output(argv[4],ec); if (ec) return 6;
  WriteBitcodeToFile(*module,output);
  outs()<<json::Value(json::Object{{"instructions",int(link.instructions)},
      {"materialized_instructions",int(link.materializedInstructions)},
      {"merged_cpu_roots",int(link.mergedRoots)},
      {"changed_geps",int(link.gepChanges)},{"changed_descriptors",int(link.descriptorChanges)},
      {"coordinates",std::move(link.coordinates)}})<<'\n';
  return 0;
 } catch (const std::exception &error) { errs()<<"image-link: "<<error.what()<<'\n'; return 7; }
}

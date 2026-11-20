// SPDX-License-Identifier: GPL-2.0-only
// Recompile pointer-owned integer records and statically allocated local samples.
// Packed loads/stores keep their widths; only their register representation
// changes when retained fields move inside a machine word.
#include "value_layout.h"
#include "../btf/btf_debug_types.h"
#include "layout_metadata.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "../component_link/unit_types.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <functional>
using namespace llvm;
static DIType *strip(DIType *type) {
 while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
  if(d->getTag()!=dwarf::DW_TAG_typedef && d->getTag()!=dwarf::DW_TAG_const_type && d->getTag()!=dwarf::DW_TAG_volatile_type)break;
  type=d->getBaseType();
 }
 return type;
}
struct Root {Function *function;Value *value;unsigned oldId,newId;std::string kind;};
struct Piece {uint64_t before,after,bytes;std::string path;};
static Value *permute(IRBuilder<> &builder,Value *value,const std::vector<Piece> &pieces,uint64_t oldBase,uint64_t newBase,bool store,bool littleEndian) {
 Type *original=value->getType();
 auto *type=IntegerType::get(builder.getContext(),builder.GetInsertBlock()->getModule()->getDataLayout().getTypeSizeInBits(original).getFixedValue());
 if(original->isPointerTy())value=builder.CreatePtrToInt(value,type);
 else if(original!=type)value=builder.CreateBitCast(value,type);
 Value *result=ConstantInt::get(type,0);
 for(auto &piece:pieces) {
  uint64_t from=(store?piece.before-oldBase:piece.after-newBase)*8;
  uint64_t to=(store?piece.after-newBase:piece.before-oldBase)*8;
  if(!littleEndian){from=type->getBitWidth()-from-piece.bytes*8;to=type->getBitWidth()-to-piece.bytes*8;}
  Value *part=from?builder.CreateLShr(value,from):value;
  if(piece.bytes*8<type->getBitWidth())part=builder.CreateAnd(part,ConstantInt::get(type,APInt::getLowBitsSet(type->getBitWidth(),piece.bytes*8)));
  if(to)part=builder.CreateShl(part,to);
  result=builder.CreateOr(result,part);
 }
 if(original->isPointerTy())return builder.CreateIntToPtr(result,original);
 return original==type?result:builder.CreateBitCast(result,original);
}
int main(int argc,char **argv) {
 if(argc!=9){errs()<<"usage: value-relayout INPUT.bc OLD.btf OLD_TYPE NEW.btf NEW_TYPE OUTPUT.bc REPORT.json ADDED_FIELD\n";return 2;}
 try {
  e2::BtfModel old(argv[2],e2::elfPointerSize(argv[2])),next(argv[4],e2::elfPointerSize(argv[4]));auto &a=old.oneLayout(argv[3]);auto &z=next.oneLayout(argv[5]);
  std::string addition=argv[8];auto plan=value_layout::make(old,a.id,next,z.id,addition);
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  const auto &dl=module->getDataLayout();
  auto records=component_link::sourceRecords(*module);
  std::map<unsigned,DICompositeType *> source;std::map<DIType *,unsigned> ids;
  for(auto &[id,to]:plan.records) {
   for(auto *record:records)
    if(record->getTag()==dwarf::DW_TAG_structure_type && record->getName()==old.name(id) && record->getSizeInBits()) {
     source[id]=record;
    }
   
   ids[source[id]]=id;

  }
  std::vector<Root> roots;std::map<Function *,std::map<unsigned,unsigned>> formals;
  for(auto &function:*module)if(!function.isDeclaration() && function.getSubprogram()) {
   auto signature=function.getSubprogram()->getType()->getTypeArray();
   for(unsigned i=0;i<signature.size();++i) {
    auto *type=strip(dyn_cast_or_null<DIType>(signature[i]));
    if(ids.count(type))throw std::runtime_error("by-value signature requires allocation relayout");
    if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))if(pointer->getTag()==dwarf::DW_TAG_pointer_type) {
     auto found=ids.find(strip(pointer->getBaseType()));if(found==ids.end())continue;
     if(!i || i>function.arg_size())throw std::runtime_error("owned return is unsupported");
     formals[&function][i-1]=found->second;roots.push_back({&function,function.getArg(i-1),found->second,plan.records.at(found->second),"argument"});
    }
   }
   for(auto &instruction:instructions(function))if(auto *debug=dyn_cast<DbgDeclareInst>(&instruction)) {
    auto found=ids.find(strip(debug->getVariable()->getType()));if(found==ids.end())continue;
    auto *allocation=dyn_cast<AllocaInst>(debug->getAddress());
    if(!allocation || !allocation->isStaticAlloca() || !isa<ConstantInt>(allocation->getArraySize()) ||
       cast<ConstantInt>(allocation->getArraySize())->getZExtValue()!=1 ||
       dl.getTypeAllocSize(allocation->getAllocatedType()).getFixedValue()*8!=uint64_t(old.size(found->second)*8))
     throw std::runtime_error("local requires allocation relayout");
    roots.push_back({&function,allocation,found->second,plan.records.at(found->second),"local"});
   }
  }
  // This tool's domain contains argument objects and the enumerated locals.
  // Globals require another allocation/reference census rather than guessing.
  for(auto &global:module->globals()) {
   SmallVector<DIGlobalVariableExpression *,2> variables;global.getDebugInfo(variables);
   if(!variables.empty())throw std::runtime_error("global producer requires another relayout policy");
  }
  json::Array allocations;
  for(auto &root:roots)if(root.kind=="local") {
   auto *before=cast<AllocaInst>(root.value);unsigned lifetimes=0;
   // This local now has the target allocation capacity, including when the
   // original lifetime marker used an unknown extent.
   for(auto *user:before->users())if(auto *intrinsic=dyn_cast<IntrinsicInst>(user))
    if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) {
     intrinsic->setArgOperand(0,ConstantInt::get(intrinsic->getArgOperand(0)->getType(),next.size(root.newId)));++lifetimes;
    }
   auto alignment=before->getAlign();
   if(old.size(root.oldId)!=next.size(root.newId)) {
    IRBuilder<> builder(before);
    auto *after=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),next.size(root.newId)),nullptr,before->getName()+".layout");
    after->setAlignment(alignment);after->setDebugLoc(before->getDebugLoc());
    before->replaceAllUsesWith(after);root.value=after;before->eraseFromParent();
   }
   allocations.push_back(json::Object{{"function",root.function->getName()},{"old_size",old.size(root.oldId)},
    {"new_size",next.size(root.newId)},{"alignment",alignment.value()},{"lifetimes",lifetimes}});
  }
  json::Array accesses;unsigned packed=0;
  for(auto &root:roots) {
   auto values=value_layout::make(old,root.oldId,next,root.newId,root.oldId==a.id?addition:"");
   std::set<Value *> seen;SmallVector<Value *,16> pending{root.value};SmallVector<Instruction *,32> memory;
   while(!pending.empty()) {
    auto *pointer=pending.pop_back_val();if(!seen.insert(pointer).second)continue;
    for(auto *user:pointer->users()) {
     if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
      pending.push_back(gep);continue;
     }
     if(auto *load=dyn_cast<LoadInst>(user)) {
      memory.push_back(load);continue;
     }
     if(auto *store=dyn_cast<StoreInst>(user)) {
      if(store->getPointerOperand()==pointer)memory.push_back(store);continue;
     }
     if(isa<DbgInfoIntrinsic>(user))continue;
     if(pointer==root.value&&isa<ICmpInst>(user))continue;
     if(auto *intrinsic=dyn_cast<IntrinsicInst>(user))if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) {
      continue;
     }
     if(auto *call=dyn_cast<CallBase>(user)) {
      auto *callee=call->getCalledFunction();auto found=formals.find(callee);
      
      
      continue;
     }
     throw std::runtime_error("escaping or interpreted pointer requires another relayout policy");
    }
   }
   for(auto *instruction:memory) {
    auto *load=dyn_cast<LoadInst>(instruction);auto *store=dyn_cast<StoreInst>(instruction);
    Value *pointer=load?load->getPointerOperand():store->getPointerOperand();Type *type=load?load->getType():store->getValueOperand()->getType();
    layout_metadata::RecordAddress sourceAddress(pointer,dl);int64_t offset=sourceAddress.within(old.size(root.oldId));auto *base=sourceAddress.base;auto bytes=dl.getTypeStoreSize(type).getFixedValue();
    if(base!=root.value || offset<0 || !bytes)throw std::runtime_error("unrepresentable source memory access");
    std::vector<Piece> pieces;uint64_t covered=0,newBase=~0ULL,newEnd=0;
    for(auto &leaf:values.leaves)if(leaf.before>=uint64_t(offset) && leaf.before+leaf.bytes<=uint64_t(offset)+bytes) {
     pieces.push_back({leaf.before,leaf.after,leaf.bytes,leaf.path});covered+=leaf.bytes;newBase=std::min(newBase,leaf.after);newEnd=std::max(newEnd,leaf.after+leaf.bytes);
    }
    if(covered!=bytes || newEnd-newBase!=bytes || newEnd>uint64_t(next.size(root.newId)))throw std::runtime_error("access is not a contiguous retained value group");
    bool representation=false;for(auto &piece:pieces)representation|=piece.before-uint64_t(offset)!=piece.after-newBase;
    auto oldAlign=load?load->getAlign():store->getAlign();int64_t displacement=int64_t(newBase)-offset;
    auto alignment=commonAlignment(oldAlign,displacement<0?-displacement:displacement);
    IRBuilder<> builder(instruction);auto *address=sourceAddress.lower(builder,newBase,old.size(root.oldId),next.size(root.newId));
    if(!sourceAddress.variables.empty())alignment=commonAlignment(alignment,uint64_t(next.size(root.newId)));
    if(load) {
     SmallVector<Use *,8> uses;for(auto &use:load->uses())uses.push_back(&use);
     load->setOperand(0,address);load->setAlignment(alignment);
     if(representation){builder.SetInsertPoint(load->getNextNode());auto *logical=permute(builder,load,pieces,offset,newBase,false,dl.isLittleEndian());for(auto *use:uses)use->set(logical);}
    } else {
     if(representation)store->setOperand(0,permute(builder,store->getValueOperand(),pieces,offset,newBase,true,dl.isLittleEndian()));
     store->setOperand(1,address);store->setAlignment(alignment);
    }
    packed+=representation;
    json::Array fields;for(auto &piece:pieces)fields.push_back(json::Object{{"path",piece.path},{"old_offset",piece.before},{"new_offset",piece.after},{"bytes",piece.bytes}});
    accesses.push_back(json::Object{{"function",root.function->getName()},{"root",root.kind},{"type",old.name(root.oldId)},
     {"operation",load?"load":"store"},{"bytes",bytes},{"old_offset",offset},{"new_offset",newBase},
     {"old_alignment",oldAlign.value()},{"new_alignment",alignment.value()},{"packed_permutation",representation},{"fields",std::move(fields)}});
   }
  }
  unsigned fragments=0,unavailableFragments=0;
  for(auto &function:*module)for(auto &instruction:instructions(function))if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
   auto found=ids.find(strip(debug->getVariable()->getType()));auto fragment=debug->getExpression()->getFragmentInfo();
   if(found==ids.end() || !fragment)continue;
   auto values=value_layout::make(old,found->second,next,plan.records.at(found->second),found->second==a.id?addition:"");
   auto leaf=std::find_if(values.leaves.begin(),values.leaves.end(),[&](auto &item){return item.before*8==fragment->OffsetInBits && item.bytes*8==fragment->SizeInBits;});
   if(leaf==values.leaves.end()){debug->setKillLocation();++unavailableFragments;continue;}
   auto original=debug->getExpression()->getElements();SmallVector<uint64_t,8> elements(original.begin(),original.end());
   elements[elements.size()-2]=leaf->after*8;debug->setExpression(DIExpression::get(context,elements));++fragments;
  }
  DIBuilder builder(*module,true);std::map<DIType *,DIType *> mappedTypes;
  ebpfos::ImageTypes image(argv[4],module->getDataLayout());
  ebpfos::DebugTypes debugTypes(image,builder,source.at(a.id)->getFile());
  for(auto &[beforeId,afterId]:plan.records)
   mappedTypes[source.at(beforeId)]=debugTypes.get(afterId);
  builder.finalize();ValueToValueMapTy mapped;
  for(auto &[before,after]:mappedTypes)mapped.MD()[before].reset(after);
  layout_metadata::sourceCopies(*module,mapped,mappedTypes);
  for(auto &function:*module){mapped[&function]=&function;for(auto &argument:function.args())mapped[&argument]=&argument;
   for(auto &block:function){mapped[&block]=&block;for(auto &instruction:block)mapped[&instruction]=&instruction;}}
  for(auto &global:module->globals())mapped[&global]=&global;
  auto flags=RF_IgnoreMissingLocals|RF_ReuseAndMutateDistinctMDs;
  for(auto &metadata:module->named_metadata())for(unsigned i=0;i<metadata.getNumOperands();++i)metadata.setOperand(i,MapMetadata(metadata.getOperand(i),mapped,flags));
  for(auto &function:*module){layout_metadata::function(function,mapped,flags);for(auto &instruction:instructions(function))RemapInstruction(&instruction,mapped,flags);}
  
  std::error_code error;raw_fd_ostream output(argv[6],error,sys::fs::OF_None);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
  e2::writeJson(argv[7],json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},
   {"from",a.version},{"to",z.version},{"roots",roots.size()},{"memory_accesses",accesses.size()},{"packed_permutations",packed},{"debug_fragments",fragments},{"unavailable_debug_fragments",unavailableFragments},{"accesses",std::move(accesses)},{"allocations",std::move(allocations)}});
  return 0;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
}

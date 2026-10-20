// SPDX-License-Identifier: GPL-2.0-only
// Recompile pointer-owned integer records and statically allocated local samples.
// Packed loads/stores keep their widths; only their register representation
// changes when retained fields move inside a machine word.
#include "value_layout.h"
#include "layout_metadata.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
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
static Value *permute(IRBuilder<> &builder,Value *value,const std::vector<Piece> &pieces,uint64_t oldBase,uint64_t newBase,bool store) {
 auto *type=cast<IntegerType>(value->getType());Value *result=ConstantInt::get(type,0);
 for(auto &piece:pieces) {
  uint64_t from=(store?piece.before-oldBase:piece.after-newBase)*8;
  uint64_t to=(store?piece.after-newBase:piece.before-oldBase)*8;
  Value *part=from?builder.CreateLShr(value,from):value;
  if(piece.bytes*8<type->getBitWidth())part=builder.CreateAnd(part,ConstantInt::get(type,APInt::getLowBitsSet(type->getBitWidth(),piece.bytes*8)));
  if(to)part=builder.CreateShl(part,to);
  result=builder.CreateOr(result,part);
 }
 return result;
}
int main(int argc,char **argv) {
 if(argc!=9){errs()<<"usage: value-relayout INPUT.bc OLD.btf OLD_TYPE NEW.btf NEW_TYPE OUTPUT.bc REPORT.json ADDED_FIELD\n";return 2;}
 try {
  e2::BtfModel old(argv[2]),next(argv[4]);auto &a=old.oneLayout(argv[3]);auto &z=next.oneLayout(argv[5]);
  std::string addition=argv[8];auto plan=value_layout::make(old,a.id,next,z.id,addition);
  const e2::Field *added=nullptr;for(auto &field:z.fields)if(field.name==addition)added=&field;
  if(!added || std::any_of(a.fields.begin(),a.fields.end(),[&](auto &field){return field.name==addition;}))throw std::runtime_error("missing new addition");
  auto *integer=next.type(next.resolve(added->id));
  if(!btf_is_int(integer) || btf_int_encoding(integer) || btf_int_offset(integer) || btf_int_bits(integer)!=unsigned(added->size))throw std::runtime_error("addition requires a plain unsigned integer");
  if(z.fields.size()!=a.fields.size()+1)throw std::runtime_error("requires one declared addition");
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  const auto &dl=module->getDataLayout();if(!dl.isLittleEndian())throw std::runtime_error("packed source relayout requires little endian");
  DebugInfoFinder finder;finder.processModule(*module);
  std::map<unsigned,DICompositeType *> source;std::map<DIType *,unsigned> ids;
  for(auto &[id,to]:plan.records) {
   for(auto *type:finder.types())if(auto *record=dyn_cast<DICompositeType>(type))
    if(record->getTag()==dwarf::DW_TAG_structure_type && record->getName()==old.name(id) && record->getSizeInBits()) {
     if(source.count(id) && source[id]!=record)throw std::runtime_error("ambiguous source record");source[id]=record;
    }
   if(!source.count(id) || source[id]->getSizeInBits()!=old.size(id)*8)throw std::runtime_error("source record extent differs from BTF");
   ids[source[id]]=id;
   auto &layout=old.oneLayout(old.name(id));
   if(source[id]->getElements().size()!=layout.fields.size())throw std::runtime_error("incomplete source record fields");
   for(auto *node:source[id]->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);if(!member)throw std::runtime_error("unsupported debug member");
    auto found=std::find_if(layout.fields.begin(),layout.fields.end(),[&](auto &f){return f.name==member->getName();});
    if(found==layout.fields.end() || found->bits!=member->getOffsetInBits() || found->size!=int64_t(member->getSizeInBits()))throw std::runtime_error("source member differs from BTF");
   }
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
  if(roots.empty())throw std::runtime_error("no owned roots");
  // This tool's domain contains argument objects and the enumerated locals.
  // Globals require another allocation/reference census rather than guessing.
  for(auto &global:module->globals()) {
   SmallVector<DIGlobalVariableExpression *,2> variables;global.getDebugInfo(variables);
   if(!variables.empty())throw std::runtime_error("global producer requires another relayout policy");
  }
  json::Array allocations;
  for(auto &root:roots)if(root.kind=="local") {
   auto *before=cast<AllocaInst>(root.value);unsigned lifetimes=0;
   // Lifetime sizes are capacities of this complete local object, not field
   // accesses. Unknown sizes cannot establish the allocation being changed.
   for(auto *user:before->users())if(auto *intrinsic=dyn_cast<IntrinsicInst>(user))
    if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) {
     auto *extent=dyn_cast<ConstantInt>(intrinsic->getArgOperand(0));
     if(!extent || extent->getZExtValue()!=uint64_t(old.size(root.oldId)))throw std::runtime_error("unknown local lifetime extent");
     intrinsic->setArgOperand(0,ConstantInt::get(extent->getType(),next.size(root.newId)));++lifetimes;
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
      if(gep->getPointerOperand()!=pointer || !gep->hasAllConstantIndices())throw std::runtime_error("dynamic or mixed pointer requires another relayout policy");
      pending.push_back(gep);continue;
     }
     if(auto *load=dyn_cast<LoadInst>(user)) {
      if(load->getPointerOperand()!=pointer || !load->getType()->isIntegerTy())throw std::runtime_error("pointer-valued field requires reference migration");
      memory.push_back(load);continue;
     }
     if(auto *store=dyn_cast<StoreInst>(user)) {
      if(store->getPointerOperand()!=pointer || !store->getValueOperand()->getType()->isIntegerTy())throw std::runtime_error("pointer escape requires reference migration");
      memory.push_back(store);continue;
     }
     if(isa<DbgInfoIntrinsic>(user))continue;
     if(auto *intrinsic=dyn_cast<IntrinsicInst>(user))if(intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) {
      if(root.kind!="local" || pointer!=root.value)throw std::runtime_error("unknown lifetime root");continue;
     }
     if(auto *call=dyn_cast<CallBase>(user)) {
      auto *callee=call->getCalledFunction();auto found=formals.find(callee);
      if(pointer!=root.value || !callee || found==formals.end())throw std::runtime_error("unclosed object call requires another relayout policy");
      for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==pointer &&
        (!found->second.count(i) || found->second.at(i)!=root.oldId))throw std::runtime_error("object passed to unchanged formal");
      continue;
     }
     throw std::runtime_error("escaping or interpreted pointer requires another relayout policy");
    }
   }
   for(auto *instruction:memory) {
    auto *load=dyn_cast<LoadInst>(instruction);auto *store=dyn_cast<StoreInst>(instruction);
    Value *pointer=load?load->getPointerOperand():store->getPointerOperand();Type *type=load?load->getType():store->getValueOperand()->getType();
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(pointer,offset,dl);auto bytes=dl.getTypeStoreSize(type).getFixedValue();
    if(base!=root.value || offset<0 || !bytes || bytes>8 || cast<IntegerType>(type)->getBitWidth()!=bytes*8)throw std::runtime_error("unrepresentable source memory access");
    std::vector<Piece> pieces;uint64_t covered=0,newBase=~0ULL,newEnd=0;
    for(auto &leaf:values.leaves)if(leaf.before>=uint64_t(offset) && leaf.before+leaf.bytes<=uint64_t(offset)+bytes) {
     pieces.push_back({leaf.before,leaf.after,leaf.bytes,leaf.path});covered+=leaf.bytes;newBase=std::min(newBase,leaf.after);newEnd=std::max(newEnd,leaf.after+leaf.bytes);
    }
    if(covered!=bytes || newEnd-newBase!=bytes || newEnd>uint64_t(next.size(root.newId)))throw std::runtime_error("access is not a contiguous retained value group");
    bool representation=false;for(auto &piece:pieces)representation|=piece.before-uint64_t(offset)!=piece.after-newBase;
    auto oldAlign=load?load->getAlign():store->getAlign();int64_t displacement=int64_t(newBase)-offset;
    auto alignment=commonAlignment(oldAlign,displacement<0?-displacement:displacement);
    IRBuilder<> builder(instruction);auto *address=builder.CreateGEP(builder.getInt8Ty(),root.value,builder.getInt64(newBase),"layout.field");
    if(load) {
     SmallVector<Use *,8> uses;for(auto &use:load->uses())uses.push_back(&use);
     load->setOperand(0,address);load->setAlignment(alignment);
     if(representation){builder.SetInsertPoint(load->getNextNode());auto *logical=permute(builder,load,pieces,offset,newBase,false);for(auto *use:uses)use->set(logical);}
    } else {
     if(representation)store->setOperand(0,permute(builder,store->getValueOperand(),pieces,offset,newBase,true));
     store->setOperand(1,address);store->setAlignment(alignment);
    }
    packed+=representation;
    json::Array fields;for(auto &piece:pieces)fields.push_back(json::Object{{"path",piece.path},{"old_offset",piece.before},{"new_offset",piece.after},{"bytes",piece.bytes}});
    accesses.push_back(json::Object{{"function",root.function->getName()},{"root",root.kind},{"type",old.name(root.oldId)},
     {"operation",load?"load":"store"},{"bytes",bytes},{"old_offset",offset},{"new_offset",newBase},
     {"old_alignment",oldAlign.value()},{"new_alignment",alignment.value()},{"packed_permutation",representation},{"fields",std::move(fields)}});
   }
  }
  unsigned fragments=0;
  for(auto &function:*module)for(auto &instruction:instructions(function))if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
   auto found=ids.find(strip(debug->getVariable()->getType()));auto fragment=debug->getExpression()->getFragmentInfo();
   if(found==ids.end() || !fragment)continue;
   auto values=value_layout::make(old,found->second,next,plan.records.at(found->second),found->second==a.id?addition:"");
   auto leaf=std::find_if(values.leaves.begin(),values.leaves.end(),[&](auto &item){return item.before*8==fragment->OffsetInBits && item.bytes*8==fragment->SizeInBits;});
   if(leaf==values.leaves.end())throw std::runtime_error("unrepresentable source debug fragment");
   auto original=debug->getExpression()->getElements();SmallVector<uint64_t,8> elements(original.begin(),original.end());
   if(elements.size()<3 || elements[elements.size()-3]!=dwarf::DW_OP_LLVM_fragment)throw std::runtime_error("unknown source fragment expression");
   elements[elements.size()-2]=leaf->after*8;debug->setExpression(DIExpression::get(context,elements));++fragments;
  }
  DIBuilder builder(*module,true);std::map<DIType *,DIType *> mappedTypes;
  std::function<DIType *(DIType *,unsigned,unsigned)> build=[&](DIType *type,unsigned beforeId,unsigned afterId)->DIType * {
   type=strip(type);beforeId=old.resolve(beforeId);afterId=next.resolve(afterId);
   if(mappedTypes.count(type))return mappedTypes.at(type);
   auto *at=old.type(beforeId),*zt=next.type(afterId);
   if(btf_is_int(at) && btf_is_int(zt))return type;
   auto *record=cast<DICompositeType>(type);
   if(btf_is_array(at)) {
    auto *element=build(record->getBaseType(),btf_array(at)->type,btf_array(zt)->type);
    auto *after=builder.createArrayType(next.size(afterId)*8,record->getAlignInBits(),element,record->getElements());mappedTypes[type]=after;return after;
   }
   auto &al=old.oneLayout(old.name(beforeId));auto &zl=next.oneLayout(next.name(afterId));
   auto *after=builder.createStructType(record->getScope(),zl.name,record->getFile(),record->getLine(),zl.size*8,record->getAlignInBits(),record->getFlags(),nullptr,builder.getOrCreateArray({}));
   mappedTypes[type]=after;SmallVector<Metadata *,8> members;
   for(auto &field:zl.fields) {
    DIDerivedType *before=nullptr;const e2::Field *af=nullptr;
    for(auto *node:record->getElements())if(auto *candidate=dyn_cast<DIDerivedType>(node))if(candidate->getName()==field.name)before=candidate;
    for(auto &candidate:al.fields)if(candidate.name==field.name)af=&candidate;
    DIType *memberType=before?build(before->getBaseType(),af->id,field.id):builder.createBasicType(next.name(next.resolve(field.id)),field.size,dwarf::DW_ATE_unsigned);
    members.push_back(builder.createMemberType(after,field.name,record->getFile(),before?before->getLine():0,field.size,before?before->getAlignInBits():field.size,field.bits,DINode::FlagZero,memberType));
   }
   builder.replaceArrays(after,builder.getOrCreateArray(members));return after;
  };
  build(source.at(a.id),a.id,z.id);builder.finalize();ValueToValueMapTy mapped;
  for(auto &[before,after]:mappedTypes)mapped.MD()[before].reset(after);
  layout_metadata::sourceCopies(*module,mapped,mappedTypes);
  for(auto &function:*module){mapped[&function]=&function;for(auto &argument:function.args())mapped[&argument]=&argument;
   for(auto &block:function){mapped[&block]=&block;for(auto &instruction:block)mapped[&instruction]=&instruction;}}
  for(auto &global:module->globals())mapped[&global]=&global;
  auto flags=RF_IgnoreMissingLocals|RF_ReuseAndMutateDistinctMDs;
  for(auto &metadata:module->named_metadata())for(unsigned i=0;i<metadata.getNumOperands();++i)metadata.setOperand(i,MapMetadata(metadata.getOperand(i),mapped,flags));
  for(auto &function:*module){layout_metadata::function(function,mapped,flags);for(auto &instruction:instructions(function))RemapInstruction(&instruction,mapped,flags);}
  if(verifyModule(*module,&errs()))throw std::runtime_error("invalid value-relayout IR");
  std::error_code error;raw_fd_ostream output(argv[6],error,sys::fs::OF_None);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*module,output);
  e2::writeJson(argv[7],json::Object{{"old_type",a.name},{"new_type",z.name},{"old_size",a.size},{"new_size",z.size},
   {"from",a.version},{"to",z.version},{"roots",roots.size()},{"memory_accesses",accesses.size()},{"packed_permutations",packed},{"debug_fragments",fragments},{"accesses",std::move(accesses)},{"allocations",std::move(allocations)}});
  return 0;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
}

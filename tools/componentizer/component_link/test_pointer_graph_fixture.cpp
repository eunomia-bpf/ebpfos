// SPDX-License-Identifier: GPL-2.0-only
// Call original IR on declaratively initialized private objects; observe pointers
// as object/offset pairs. This test supplies no native lifetime or context.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DebugInfo.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
#include <sstream>
#include <set>
using namespace llvm;
static DIType *strip(DIType *type) {
  while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
    auto tag=d->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    type=d->getBaseType();
  }
  return type;
}
struct Object {DIType *type;uint64_t bytes,offset;unsigned fill;};
static std::pair<uint64_t,DIType *> field(const Object &object,StringRef path) {
  DIType *type=object.type;uint64_t offset=0;SmallVector<StringRef,8> parts;
  if(!path.empty())path.split(parts,'.');
  for(StringRef part:parts) {
    auto *record=dyn_cast_or_null<DICompositeType>(strip(type));
    if(!record)report_fatal_error("field path has no complete source record");
    if(record->getTag()==dwarf::DW_TAG_array_type) {
      unsigned index=0;type=record->getBaseType();uint64_t bits=type->getSizeInBits();
      if(part.getAsInteger(10,index) || !bits || bits%8 ||
          uint64_t(index)>=record->getSizeInBits()/bits)report_fatal_error("array field outside source layout");
      offset+=uint64_t(index)*bits/8;continue;
    }
    DIDerivedType *found=nullptr;
    for(DINode *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && member->getName()==part)found=member;
    if(!found || found->isBitField() || found->getOffsetInBits()%8)
      report_fatal_error(Twine("missing byte-addressed field ")+part);
    offset+=found->getOffsetInBits()/8;type=found->getBaseType();
  }
  return {offset,strip(type)};
}
// Observe declared pointer representations, without following their targets.
// Only private object/offset values are normalized by the separate runners.
static void pointerSlots(DIType *type,uint64_t offset,uint64_t extent,
                         std::set<uint64_t> &slots,unsigned depth=0) {
  type=strip(type);if(!type || depth>32 || offset>=extent)return;
  if(auto *pointer=dyn_cast<DIDerivedType>(type)) {
    if(pointer->getTag()==dwarf::DW_TAG_pointer_type && pointer->getSizeInBits()==64 && extent-offset>=8)slots.insert(offset);
    return;
  }
  auto *record=dyn_cast<DICompositeType>(type);if(!record || record->isForwardDecl())return;
  if(record->getTag()==dwarf::DW_TAG_array_type) {
    auto *element=record->getBaseType();uint64_t bits=element ? element->getSizeInBits():0;
    if(bits && !(bits%8))for(uint64_t i=0;i<record->getSizeInBits()/bits;++i) {
      if(i>(extent-offset)/(bits/8))break;
      pointerSlots(element,offset+i*(bits/8),extent,slots,depth+1);
    }
  } else if(record->getTag()==dwarf::DW_TAG_structure_type || record->getTag()==dwarf::DW_TAG_union_type)
    for(DINode *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
      if(member->getTag()==dwarf::DW_TAG_member && !member->isStaticMember() &&
          !member->isBitField() && !(member->getOffsetInBits()%8) &&
          member->getOffsetInBits()/8<extent-offset)
        pointerSlots(member->getBaseType(),offset+member->getOffsetInBits()/8,extent,slots,depth+1);
}
int main(int argc,char **argv) {
  if(argc!=7)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 3;}
  auto *function=module->getFunction(argv[2]);
  if(!function || function->isDeclaration() || !function->getSubprogram())return 4;
  auto input=MemoryBuffer::getFile(argv[3]);if(!input)return 5;
  auto parsed=json::parse((*input)->getBuffer());if(!parsed){errs()<<toString(parsed.takeError());return 6;}
  auto *schema=parsed->getAsObject();auto *descriptions=schema ? schema->getArray("objects") : nullptr;
  auto *arguments=schema ? schema->getArray("args") : nullptr;
  if(!descriptions || !arguments || arguments->size()!=function->arg_size())return 7;
  DebugInfoFinder finder;finder.processModule(*module);std::vector<Object> objects;uint64_t storage=0;
  uint64_t prefix=48+descriptions->size()*8,maximumAlignment=8;std::vector<uint64_t> alignments;
  for(auto &entry:*descriptions) {
    auto *o=entry.getAsObject();if(!o)return 8;DIType *type=nullptr;
    StringRef name=o->getString("type").value_or("");
    if(name.consume_front("arg:")) {
      unsigned index=0;auto signature=function->getSubprogram()->getType()->getTypeArray();
      if(name.getAsInteger(10,index) || index>=function->arg_size() || signature.size()!=function->arg_size()+1)return 8;
      auto *pointer=dyn_cast_or_null<DIDerivedType>(strip(dyn_cast_or_null<DIType>(signature[index+1])));
      if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type)return 8;
      type=strip(pointer->getBaseType());
    } else if(!name.empty()) {
      for(DIType *candidate:finder.types())if(auto *record=dyn_cast<DICompositeType>(candidate))
        if(record->getName()==name && !record->isForwardDecl() && record->getSizeInBits()) {type=record;break;}
      if(!type)return 8;
    }
    uint64_t alignment=std::max<uint64_t>(8,type?type->getAlignInBits()/8:0);
    alignment=std::max<uint64_t>(alignment,o->getInteger("align").value_or(8));
    if(!isPowerOf2_64(alignment)||alignment>1024*1024)return 8;
    storage=alignTo(prefix+storage,alignment)-prefix;
    maximumAlignment=std::max(maximumAlignment,alignment);alignments.push_back(alignment);
    uint64_t bytes=o->getInteger("bytes").value_or(type ? type->getSizeInBits()/8 : 0);
    if(!bytes || bytes>1024*1024 || storage>1024*1024-((bytes+7)&~uint64_t(7)))return 8;
    objects.push_back({type,bytes,storage,unsigned(o->getInteger("fill").value_or(0))});storage+=(bytes+7)&~uint64_t(7);
  }
  auto *word=Type::getInt64Ty(context);auto *pointer=PointerType::get(context,0);
  auto *state=StructType::get(context,{ArrayType::get(word,5),word,
      ArrayType::get(word,objects.size()),ArrayType::get(Type::getInt8Ty(context),storage)});
  auto *io=new GlobalVariable(*module,state,false,GlobalValue::ExternalLinkage,
      Constant::getNullValue(state),"io");io->setSection(".bss.wkio");io->setAlignment(Align(maximumAlignment));
  auto *packet=Function::Create(FunctionType::get(Type::getInt32Ty(context),{pointer},false),
      GlobalValue::ExternalLinkage,"packet",*module);packet->setSection("socket");
  DIBuilder debug(*module,true);auto *file=debug.createFile("private-pointer-graph-fixture",".");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"original IR graph fixture",false,"",0);
  auto *scope=debug.createFunction(file,"packet","packet",file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({debug.createBasicType("int",32,dwarf::DW_ATE_signed),debug.createPointerType(nullptr,64)})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit);packet->setSubprogram(scope);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",packet));builder.SetCurrentDebugLocation(DILocation::get(context,1,0,scope));
  auto address=[&](unsigned object,uint64_t offset=0)->Value * {
    if(object>=objects.size() || offset>=objects[object].bytes)report_fatal_error("graph address outside object");
    return builder.CreateInBoundsGEP(builder.getInt8Ty(),builder.CreateStructGEP(state,io,3),builder.getInt64(objects[object].offset+offset));
  };
  std::function<Value *(const json::Value &)> value=[&](const json::Value &v)->Value * {
    if(auto integer=v.getAsInteger())return builder.getInt64(uint64_t(*integer));
    auto *o=v.getAsObject();if(!o)report_fatal_error("invalid graph value");
    if(auto object=o->getInteger("object")) {
      auto [offset,type]=field(objects.at(*object),o->getString("field").value_or(""));
      offset+=o->getInteger("offset").value_or(0);return address(*object,offset);
    }
    auto index=o->getInteger("word");if(!index || *index<0 || *index>=5)report_fatal_error("invalid input word");
    Value *bits=builder.CreateLoad(word,builder.CreateInBoundsGEP(state,io,{builder.getInt32(0),builder.getInt32(0),builder.getInt32(*index)}));
    if(auto mask=o->getInteger("and"))bits=builder.CreateAnd(bits,builder.getInt64(*mask));
    if(auto mask=o->getInteger("xor"))bits=builder.CreateXor(bits,builder.getInt64(*mask));
    if(auto add=o->getInteger("add"))bits=builder.CreateAdd(bits,builder.getInt64(*add));
    return bits;
  };
  uint64_t header=48+objects.size()*8;
  std::ofstream layout(argv[6]);layout<<"state "<<header+storage<<' '<<header<<' '<<objects.size()<<'\n';
  for(unsigned i=0;i<objects.size();++i) {
    const auto &o=objects[i];layout<<"object "<<o.offset<<' '<<o.bytes<<' '<<o.fill<<'\n';
    layout<<"alignment "<<i<<' '<<alignments[i]<<'\n';
    if(auto input=(*descriptions)[i].getAsObject()->getInteger("fill_word")) {
      if(*input<0 || *input>=5)return 8;
      layout<<"fill_word "<<i<<' '<<*input<<'\n';
    }
    builder.CreateStore(builder.CreatePtrToInt(address(i),word),builder.CreateInBoundsGEP(state,io,{builder.getInt32(0),builder.getInt32(2),builder.getInt32(i)}));
  }
  auto locate=[&](const json::Object &o)->std::tuple<unsigned,uint64_t,unsigned> {
    unsigned object=o.getInteger("object").value();auto [offset,type]=field(objects.at(object),o.getString("field").value_or(""));
    offset+=o.getInteger("offset").value_or(0);unsigned bytes=o.getInteger("width").value_or(type ? type->getSizeInBits()/8 : 0);
    if(!bytes || bytes>8 || object>=objects.size() || offset>=objects[object].bytes || bytes>objects[object].bytes-offset)report_fatal_error("graph field outside allocation");
    return {object,offset,bytes};
  };
  std::set<uint64_t> observed;
  for(unsigned i=0;i<objects.size();++i)
    if((*descriptions)[i].getAsObject()->getBoolean("observe_pointers").value_or(false)) {
      std::set<uint64_t> slots;pointerSlots(objects[i].type,0,objects[i].bytes,slots);
      for(uint64_t offset:slots)observed.insert(objects[i].offset+offset);
    }
  if(auto *set=schema->getArray("set"))for(auto &entry:*set) {
    auto *o=entry.getAsObject();auto [object,offset,bytes]=locate(*o);Value *bits=value(*o->get("value"));
    if(bits->getType()->isPointerTy())bits=builder.CreatePtrToInt(bits,word);
    builder.CreateAlignedStore(builder.CreateTruncOrBitCast(bits,IntegerType::get(context,bytes*8)),address(object,offset),Align(1));
  }
  if(auto *links=schema->getArray("links"))for(auto &entry:*links) {
    auto *o=entry.getAsObject();auto [object,offset,bytes]=locate(*o);if(bytes!=8)return 9;
    Value *target=value(*o->get("value"));if(!target->getType()->isPointerTy())return 9;
    builder.CreateAlignedStore(target,address(object,offset),Align(1));observed.insert(objects[object].offset+offset);
  }
  for(unsigned i=0;i<objects.size();++i)
    if(auto *words=(*descriptions)[i].getAsObject()->getArray("observe_words"))
      for(const auto &entry:*words) {
        auto name=entry.getAsString();if(!name)return 9;
        auto [offset,type]=field(objects[i],*name);
        auto *number=dyn_cast_or_null<DIBasicType>(type);
        if(!number || number->getSizeInBits()!=64 || offset>=objects[i].bytes ||
            objects[i].bytes-offset<8)return 9;
        observed.insert(objects[i].offset+offset);
      }
  for(uint64_t offset:observed)layout<<"pointer "<<offset<<'\n';
  if(auto *payloads=schema->getArray("payload"))for(auto &entry:*payloads) {
    auto *o=entry.getAsObject();unsigned object=o->getInteger("object").value();Value *offset=value(*o->get("offset"));
    Value *target=builder.CreateInBoundsGEP(builder.getInt8Ty(),address(object),offset);
    auto *variants=o->getArray("variants");if(!variants || variants->empty())return 10;
    auto *merge=BasicBlock::Create(context,"payload.done",packet);
    auto *choice=builder.CreateSwitch(builder.CreateTrunc(value(*o->get("selector")),builder.getInt32Ty()),merge,variants->size());
    for(unsigned i=0;i<variants->size();++i) {
      auto text=(*variants)[i].getAsString();if(!text)return 10;
      auto *block=BasicBlock::Create(context,"payload",packet);choice->addCase(builder.getInt32(i),block);builder.SetInsertPoint(block);
      for(unsigned j=0;j<=text->size();++j)builder.CreateStore(builder.getInt8(j==text->size()?0:uint8_t((*text)[j])),builder.CreateInBoundsGEP(builder.getInt8Ty(),target,builder.getInt64(j)));
      builder.CreateBr(merge);
    }
    builder.SetInsertPoint(merge);
  }
  SmallVector<Value *,5> inputs;
  for(unsigned i=0;i<arguments->size();++i) {
    Value *v=value((*arguments)[i]);Type *type=function->getArg(i)->getType();
    if(type->isPointerTy() && v->getType()->isIntegerTy())v=builder.CreateIntToPtr(v,type);
    else if(type->isIntegerTy() && v->getType()->isIntegerTy())v=builder.CreateTruncOrBitCast(v,type);
    if(v->getType()!=type)return 11;inputs.push_back(v);
  }
  // Reset and observe original fixed-size state through private object bytes.
  // The target remains unchanged; each selected global has its ordinary
  // source definition and the same input bits in the separate native run.
  SmallVector<std::pair<GlobalVariable *,Value *>,4> globals;
  if(auto *states=schema->getArray("globals"))for(auto &entry:*states) {
    auto *description=entry.getAsObject();
    auto name=description ? description->getString("name") : std::nullopt;
    auto object=description ? description->getInteger("object") : std::nullopt;
    auto offset=description ? description->getInteger("offset") : std::nullopt;
    auto *global=name ? module->getNamedGlobal(*name) : nullptr;
    if(!global || !object || !offset || *object<0 || *offset<0 ||
        uint64_t(*object)>=objects.size() || global->isConstant() || global->isThreadLocal() ||
        global->getAddressSpace() || !global->getValueType()->isSized())return 14;
    auto size=module->getDataLayout().getTypeStoreSize(global->getValueType());
    if(size.isScalable() || !size.getFixedValue())return 14;
    uint64_t width=size.getFixedValue();
    if(uint64_t(*offset)>=objects[*object].bytes || width>objects[*object].bytes-uint64_t(*offset))return 14;
    Value *slot=address(*object,*offset);
    builder.CreateMemCpy(global,Align(1),slot,Align(1),width);
    globals.push_back({global,slot});
  }
  auto *call=builder.CreateCall(function,inputs);call->setCallingConv(function->getCallingConv());Value *result=builder.getInt64(0);
  for(auto [global,slot]:globals)
    builder.CreateMemCpy(slot,Align(1),global,Align(1),
        module->getDataLayout().getTypeStoreSize(global->getValueType()).getFixedValue());
  if(function->getReturnType()->isAggregateType()) {
    auto object=schema->getInteger("result_object");
    auto bytes=module->getDataLayout().getTypeStoreSize(function->getReturnType());
    if(!object || *object<0 || uint64_t(*object)>=objects.size() || bytes.isScalable() ||
        bytes.getFixedValue()>objects[*object].bytes)return 15;
    builder.CreateStore(call,address(*object,0))->setAlignment(Align(1));
  } else if(function->getReturnType()->isPointerTy()) {
    result=builder.CreatePtrToInt(call,word);layout<<"result_pointer 1\n";
  } else if(!function->getReturnType()->isVoidTy())result=builder.CreateZExtOrBitCast(call,word);
  builder.CreateStore(result,builder.CreateStructGEP(state,io,1));builder.CreateRet(builder.getInt32(0));debug.finalize();
  auto write=[&](const char *path) {
    std::error_code error;raw_fd_ostream out(path,error);if(error || verifyModule(*module,&errs()))return false;
    WriteBitcodeToFile(*module,out);return true;
  };
  if(!write(argv[4]))return 12;
  module->setTargetTriple("bpf");module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  if(!write(argv[5]))return 13;
  outs()<<"objects="<<objects.size()<<" bytes="<<storage<<'\n';
}

// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "scalar_certificate.h"
#include <llvm/ADT/SmallPtrSet.h>
#include <llvm/IR/GetElementPtrTypeIterator.h>

namespace ebpfos::effects {
// Recognize one entire ordinary i32 field read/return or argument store/void
// return. Proof data uses the original LLVM layout and full ELF function.
// This exports a semantic certificate; it is not another runtime verifier.
inline int fieldCertificate(llvm::StringRef ir, llvm::StringRef object,
                            llvm::StringRef name, llvm::StringRef label, bool writing=false) {
 using namespace llvm;
 auto refuse=[](StringRef message){errs()<<"field certificate: "<<message<<'\n';return 1;};
 if(label.empty() || !std::all_of(label.begin(),label.end(),[](char c){
   return (c>='a'&&c<='z') || (c>='A'&&c<='Z') || c=='_' || (c>='0'&&c<='9');
 }) || (label.front()>='0'&&label.front()<='9'))return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(ir,diagnostic,context);
 if(!module){diagnostic.print("field-certificate",errs());return 2;}
 auto *function=module->getFunction(name);
 if(!function || function->isDeclaration() || function->size()!=1 || function->arg_size()!=(writing?2U:1U) ||
    function->isVarArg() || function->getCallingConv()!=CallingConv::C ||
    !function->getArg(0)->getType()->isPointerTy() || function->getArg(0)->hasByValAttr() ||
    function->getArg(0)->hasStructRetAttr() || function->getArg(0)->hasInAllocaAttr() ||
    function->getArg(0)->hasPreallocatedAttr())return refuse("requires the original pointer argument and one whole C definition");
 const auto &layout=module->getDataLayout();
 if(!layout.isLittleEndian() || layout.getPointerSizeInBits(0)!=64 ||
    cast<PointerType>(function->getArg(0)->getType())->getAddressSpace()!=0)
  return refuse("requires a 64-bit little-endian RAM layout");
 auto &block=function->getEntryBlock();
 auto *returned=dyn_cast<ReturnInst>(block.getTerminator());
 if(!returned)return refuse("missing return");
 SmallPtrSet<const Instruction *,16> allowed;allowed.insert(returned);
 Value *pointer=nullptr;uint64_t offset=0;
 if(writing) {
  if(!function->getReturnType()->isVoidTy() || !function->getArg(1)->getType()->isIntegerTy(32))
   return refuse("requires a void store of the original i32 second argument");
  StoreInst *stored=nullptr;
  for(auto &instruction:block)if(auto *candidate=dyn_cast<StoreInst>(&instruction)) {
   if(stored)return refuse("more than one source store");stored=candidate;
  }
  if(!stored || stored->getValueOperand()!=function->getArg(1) || stored->isVolatile() || stored->isAtomic() ||
     stored->getAlign().value()<4)return refuse("requires one aligned ordinary store of the original argument");
  allowed.insert(stored);pointer=stored->getPointerOperand();
 } else {
 Value *value=returned->getReturnValue();
 if(function->getReturnType()->isIntegerTy(64)) {
  auto *extended=dyn_cast_or_null<ZExtInst>(value);
  if(!extended || !extended->getSrcTy()->isIntegerTy(32))return refuse("i64 return must zero-extend the i32 load");
  allowed.insert(extended);value=extended->getOperand(0);
 } else if(!function->getReturnType()->isIntegerTy(32))return refuse("requires an i32 or zero-extended i64 return");
 auto *loaded=dyn_cast_or_null<LoadInst>(value);
 if(!loaded || !loaded->getType()->isIntegerTy(32) || loaded->isVolatile() || loaded->isAtomic() ||
    loaded->getAlign().value()<4)return refuse("requires one aligned ordinary i32 load");
 allowed.insert(loaded);
  pointer=loaded->getPointerOperand();
 }
 // Compute nonnegative constant offsets with checked integer arithmetic.
 // Do not let modular APInt accumulation hide an overflowing source GEP.
 while(pointer!=function->getArg(0)) {
  if(auto *gep=dyn_cast<GetElementPtrInst>(pointer)) {
   if(gep->getPointerAddressSpace()!=0)return refuse("address space conversion");
   for(auto index=gep_type_begin(gep),end=gep_type_end(gep);index!=end;++index) {
    auto *constant=dyn_cast<ConstantInt>(index.getOperand());
    if(!constant || constant->isNegative())return refuse("dynamic or negative field index");
    uint64_t n=constant->getValue().getLimitedValue(32768),part=0;
    if(n>32767)return refuse("field index outside the supported range");
    if(auto *record=index.getStructTypeOrNull()) {
     if(n>=record->getNumElements())return refuse("invalid structure index");
     part=layout.getStructLayout(record)->getElementOffset(n);
    } else {
     if(index.isVector() || !index.getIndexedType()->isSized())return refuse("unsupported indexed type");
     auto stride=index.getSequentialElementStride(layout);
     if(stride.isScalable())return refuse("scalable field layout");
     uint64_t width=stride.getFixedValue();
     if(n && width>32767/n)return refuse("field index multiplication exceeds the supported range");
     part=n*width;
    }
    if(part>32767-offset)return refuse("field offset exceeds the signed 16-bit range");
    offset+=part;
   }
   allowed.insert(gep);pointer=gep->getPointerOperand();
  } else if(auto *cast=dyn_cast<BitCastInst>(pointer)) {
   allowed.insert(cast);pointer=cast->getOperand(0);
  } else return refuse("load does not derive from the original argument");
 }
 for(auto &instruction:block)
  if(!isa<DbgInfoIntrinsic>(instruction) && !allowed.contains(&instruction))return refuse("unmodeled whole-function instruction");
 auto binary=object::ObjectFile::createObjectFile(object);
 if(!binary){errs()<<toString(binary.takeError())<<'\n';return 2;}
 if(binary->getBinary()->getArch()!=Triple::bpfel)return refuse("requires little-endian eBPF ELF");
 StringRef bytes;
 for(auto symbol:binary->getBinary()->symbols()) {
  auto symbolName=symbol.getName();if(!symbolName){consumeError(symbolName.takeError());continue;}
  if(*symbolName!=name)continue;
  auto kind=symbol.getType();if(!kind){consumeError(kind.takeError());return 2;}
  if(*kind!=object::SymbolRef::ST_Function)return refuse("symbol is not a function");
  auto section=symbol.getSection();auto address=symbol.getAddress();
  if(!section || !address){if(!section)consumeError(section.takeError());if(!address)consumeError(address.takeError());return 2;}
  if(*section==binary->getBinary()->section_end() || !(*section)->isText())return refuse("missing executable section");
  auto contents=(*section)->getContents();if(!contents){consumeError(contents.takeError());return 2;}
  uint64_t start=*address-(*section)->getAddress(),size=object::ELFSymbolRef(symbol).getSize();
  if(!size || start>contents->size() || size>contents->size()-start || !(*section)->relocations().empty())
   return refuse("invalid function extent or unresolved relocation");
  bytes=contents->substr(start,size);break;
 }
 if(bytes.empty() || bytes.size()%8)return refuse("missing aligned whole function");
 const char *model=writing?"FieldWriter":"FieldReader";
 outs()<<"import Instances.EBPFOS."<<model<<"\n\nnamespace Replacement.EBPFOS.Generated."<<label<<"\n\n";
 outs()<<"def code : Scalar.Program := [\n";
 for(size_t i=0;i<bytes.size();i+=8) {
  const auto *p=reinterpret_cast<const unsigned char *>(bytes.data()+i);
  outs()<<"  ⟨"<<unsigned(p[0])<<", "<<unsigned(p[1]&15)<<", "<<unsigned(p[1]>>4)<<", "
        <<int(int16_t(support::endian::read16le(p+2)))<<", "<<support::endian::read32le(p+4)<<"⟩"
        <<(i+8<bytes.size() ? ",\n" : "\n");
 }
 outs()<<"]\n\ndef sourceOffset : Nat := "<<offset<<"\n\n"
         "theorem certificate : "<<model<<".Certificate code sourceOffset := by decide\n\n"
         ;
 if(writing) {
  outs()<<"theorem source_refinement {s u trace} (initial : FieldWriter.Invariant s) (size : Nat)\n"
          "    (extent : s.argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size)\n"
          "    (run : Replacement.Execution (FieldWriter.Step code) s trace u) :\n"
          "    FieldWriter.Invariant u ∧ u.argument = s.argument ∧ u.value = s.value ∧\n"
          "    Replacement.Execution (FieldWriter.SourceStep sourceOffset) (FieldWriter.decode s) trace (FieldWriter.decode u) :=\n"
          "  FieldWriter.source_refinement certificate initial size extent inside run\n\n"
          "theorem execution (bytes : Replacement.Bytes.Memory) (argument value : FieldWriter.Word) (size : Nat)\n"
          "    (extent : argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size) :\n"
          "    Replacement.Execution (FieldWriter.Step code) ⟨0, argument, value, bytes, false⟩\n"
          "      [(argument.toNat + sourceOffset, FieldWriter.data value)]\n"
          "      ⟨2, argument, value, Replacement.Bytes.write bytes (argument.toNat + sourceOffset) (FieldWriter.data value), true⟩ :=\n"
          "  FieldWriter.field_execution certificate bytes argument value size extent inside\n\n";
 } else {
  outs()<<"theorem source_refinement {s u trace} (initial : FieldReader.Invariant s) (size : Nat)\n"
          "    (extent : s.argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size)\n"
          "    (run : Replacement.Execution (FieldReader.Step code) s trace u) :\n"
          "    FieldReader.Invariant u ∧ u.argument = s.argument ∧\n"
          "    Replacement.Execution (FieldReader.SourceStep sourceOffset) (FieldReader.decode s) trace (FieldReader.decode u) :=\n"
          "  FieldReader.source_refinement certificate initial size extent inside run\n\n"
          "theorem execution (bytes : Replacement.Bytes.Memory) (argument result : FieldReader.Word) (size : Nat)\n"
          "    (extent : argument.toNat + size ≤ 2^64) (inside : sourceOffset + 4 ≤ size) :\n"
          "    Replacement.Execution (FieldReader.Step code) ⟨0, result, argument, bytes, false⟩\n"
          "      [Replacement.Bytes.readNat bytes (argument.toNat + sourceOffset)]\n"
          "      ⟨2, BitVec.ofNat 64 (Replacement.Bytes.readNat bytes (argument.toNat + sourceOffset)), argument, bytes, true⟩ :=\n"
          "  FieldReader.field_execution certificate bytes argument result size extent inside\n\n";
 }
 outs()<<"end Replacement.EBPFOS.Generated."<<label<<"\n";
 return 0;
}
}

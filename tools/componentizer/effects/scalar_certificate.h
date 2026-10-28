// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/Constants.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/TargetParser/Triple.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Object/ELFObjectFile.h>
#include <llvm/Support/Endian.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>

namespace ebpfos::effects {
// Emit proof data, not executable code or another safety verifier. The normal
// kernel verifier still admits the object. Lean proves functional refinement
// for this whole-function class from the exact ELF instruction fields.
inline int scalarCertificate(llvm::StringRef ir, llvm::StringRef object,
                             llvm::StringRef name, llvm::StringRef label) {
 using namespace llvm;
 if(label.empty() || !std::all_of(label.begin(),label.end(),[](char c){
   return (c>='a'&&c<='z') || (c>='A'&&c<='Z') || c=='_' || (c>='0'&&c<='9');
 }) || (label.front()>='0'&&label.front()<='9'))return 2;
 LLVMContext context; SMDiagnostic diagnostic;
 auto module=parseIRFile(ir,diagnostic,context);
 if(!module){diagnostic.print("scalar-certificate",errs());return 2;}
 auto *function=module->getFunction(name);
 if(!function || function->isDeclaration() || function->size()!=1 ||
    !function->getReturnType()->isIntegerTy(64)) {
  errs()<<"scalar certificate requires one whole i64-returning definition\n";return 1;
 }
 auto &block=function->getEntryBlock();
 // Debug records have no executable meaning; no actual source instruction,
 // call, branch or effect can be silently dropped from the proof input.
 const ReturnInst *returned=nullptr;
 for(auto &instruction:block) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(returned || !(returned=dyn_cast<ReturnInst>(&instruction))) {
   errs()<<"not a constant-return scalar leaf\n";return 1;
  }
 }
 auto *value=returned ? dyn_cast_or_null<ConstantInt>(returned->getReturnValue()) : nullptr;
 if(!value || value->getValue().getActiveBits()>32) {
  errs()<<"scalar constant outside the supported unsigned 32-bit range\n";return 1;
 }
 auto binary=object::ObjectFile::createObjectFile(object);
 if(!binary){errs()<<toString(binary.takeError())<<'\n';return 2;}
 if(binary->getBinary()->getArch()!=Triple::bpfel) {
  errs()<<"scalar certificate requires little-endian eBPF ELF\n";return 1;
 }
 StringRef bytes;
 for(auto symbol:binary->getBinary()->symbols()) {
  auto symbolName=symbol.getName();if(!symbolName){consumeError(symbolName.takeError());continue;}
  if(*symbolName!=name)continue;
  auto kind=symbol.getType();
  if(!kind){consumeError(kind.takeError());return 2;}
  if(*kind!=object::SymbolRef::ST_Function)return 1;
  auto section=symbol.getSection();auto address=symbol.getAddress();
  if(!section || !address){if(!section)consumeError(section.takeError());if(!address)consumeError(address.takeError());return 2;}
  if(*section==binary->getBinary()->section_end())return 1;
  auto contents=(*section)->getContents();if(!contents){consumeError(contents.takeError());return 2;}
  // The ELF symbol's complete extent is the native-callable subprogram.
  // The load anchor is a separate program and is never patched into Linux.
  uint64_t start=*address-(*section)->getAddress();
  uint64_t size=object::ELFSymbolRef(symbol).getSize();
  if(!size || start>contents->size() || size>contents->size()-start ||
     !(*section)->relocations().empty())return 1;
  bytes=contents->substr(start,size);break;
 }
 if(bytes.empty() || bytes.size()%8) {errs()<<"missing aligned scalar section\n";return 1;}
 outs()<<"import Instances.EBPFOS.Scalar\n\nnamespace Replacement.EBPFOS.Generated."<<label<<"\n\n";
 outs()<<"def code : Scalar.Program := [\n";
 for(size_t i=0;i<bytes.size();i+=8) {
  const auto *p=reinterpret_cast<const unsigned char *>(bytes.data()+i);
  outs()<<"  ⟨"<<unsigned(p[0])<<", "<<unsigned(p[1]&15)<<", "<<unsigned(p[1]>>4)
        <<", "<<support::endian::read16le(p+2)<<", "<<support::endian::read32le(p+4)<<"⟩"
        <<(i+8<bytes.size() ? ",\n" : "\n");
 }
 outs()<<"]\n\ndef sourceResult : Nat := "<<value->getZExtValue()<<"\n\n";
 outs()<<"theorem certificate : Scalar.Certificate code sourceResult := by decide\n\n";
 outs()<<"theorem source_refinement {s u trace} (initial : Scalar.Invariant sourceResult s)\n"
         "    (run : Replacement.Execution (Scalar.Step code) s trace u) :\n"
         "    Scalar.Invariant sourceResult u ∧ u.heap = s.heap ∧\n"
         "    Replacement.Execution (Scalar.SourceStep sourceResult) (Scalar.decode s) trace (Scalar.decode u) :=\n"
         "  Scalar.scalar_trace certificate initial run\n\n";
 outs()<<"theorem terminates (h : Replacement.Heap) (r : Scalar.Word) :\n"
         "    Replacement.Execution (Scalar.Step code) ⟨0, r, h, false⟩ [sourceResult]\n"
         "      ⟨2, BitVec.ofNat 64 sourceResult, h, true⟩ :=\n"
         "  Scalar.scalar_terminates certificate h r\n\nend Replacement.EBPFOS.Generated."<<label<<"\n";
 return 0;
}
}

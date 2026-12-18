// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/IR/ProfDataUtils.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include <fstream>
#include <map>
#include <set>
namespace component_link::warnings {
using namespace llvm;

// The table number is an untrusted request. Only the resident kernel can
// authorize an owner, call site and warning context for this image.
static std::string location(CallInst &call) {
  std::string key;
  raw_string_ostream out(key);
  auto *loc=call.getDebugLoc().get();
  while(loc) {
    auto *scope=loc->getScope();
    auto *fn=scope->getSubprogram();
    if(!fn || !loc->getLine() || loc->getFilename().empty())return {};
    if(!loc->getInlinedAt() && fn->getName()!=call.getFunction()->getName())return {};
    SmallString<128> path(loc->getFilename());
    if(!sys::path::is_absolute(path)) {
      path=loc->getDirectory();
      sys::path::append(path,loc->getFilename());
    }
    sys::path::remove_dots(path,true);
    out<<'\t'<<fn->getName()<<'\t'<<path<<'\t'<<loc->getLine()
       <<'\t'<<loc->getColumn()<<'\t'<<loc->getDiscriminator();
    loc=loc->getInlinedAt();
  }
  return key;
}

static bool resumeSite(CallInst &c) {
  auto *a=dyn_cast<InlineAsm>(c.getCalledOperand());
  if (!a || !a->hasSideEffects() || a->getDialect()!=InlineAsm::AD_ATT ||
      a->isAlignStack() || a->canThrow() || c.arg_size()!=5 || !c.getType()->isVoidTy() ||
      c.doesNotReturn() || c.isMustTailCall() || c.hasOperandBundles() ||
      a->getConstraintString()!="i,i,i,i,i,~{dirflag},~{fpsr},~{flags}")return false;
  if (a->getAsmString()!=
      "1: ud2\n.pushsection __bug_table,\"aw\"\n\t912: \t2: \n"
      "\t\t.long 1b - .\t# bug_entry::bug_addr\n"
      "\t.long ${0:c} - .\t# bug_entry::format\n"
      "\t.word ${3:c}\t# bug_entry::flags\n"
      "\t.org 2b + ${4:c}\n.popsection\n")return false;
  auto *format=dyn_cast<GlobalVariable>(c.getArgOperand(0));
  auto *file=dyn_cast<GlobalVariable>(c.getArgOperand(1));
  auto *line=dyn_cast<ConstantInt>(c.getArgOperand(2));
  if(!file || !file->isConstant() || !file->hasDefinitiveInitializer() ||
     !line || !line->getType()->isIntegerTy(32) || !c.getDebugLoc() ||
     !line->equalsInt(c.getDebugLoc().getLine()))return false;
  auto *path=dyn_cast<ConstantDataArray>(file->getInitializer());
  if(!path || !path->isCString() || path->getAsCString().empty() ||
     !c.getDebugLoc()->getFilename().ends_with(("/"+path->getAsCString()).str()))return false;
  auto *flags=dyn_cast<ConstantInt>(c.getArgOperand(3));
  auto *size=dyn_cast<ConstantInt>(c.getArgOperand(4));
  return format && format->isConstant() && format->hasDefinitiveInitializer() &&
      format->getValueType()==ArrayType::get(Type::getInt8Ty(c.getContext()),1) &&
      format->getInitializer()->isNullValue() && flags && flags->getBitWidth()==32 &&
      flags->equalsInt(0x903) && size && size->getBitWidth()==64 && size->equalsInt(12);
}
// A clear bit bypasses both the secondary flag load and the cold call.
// Keep the second test out of line so BPF can branch directly on a set bit.
static void splitFlagTest(BasicBlock *arm) {
  auto *pred=arm->getSinglePredecessor();
  auto *br=cast<BranchInst>(pred->getTerminator());
  auto *either=dyn_cast<BinaryOperator>(br->getCondition());
  if(br->getSuccessor(1)!=arm || !either || either->getOpcode()!=Instruction::Or ||
     !either->hasOneUse() || either->getParent()!=pred)return;
  auto maskTest=[&](Value *value) -> BinaryOperator* {
    auto *cmp=dyn_cast<ICmpInst>(value);
    if(!cmp || cmp->getPredicate()!=ICmpInst::ICMP_EQ || cmp->getParent()!=pred ||
       !PatternMatch::match(cmp->getOperand(1),PatternMatch::m_Zero()))return nullptr;
    auto *mask=dyn_cast<BinaryOperator>(cmp->getOperand(0));
    return mask && mask->getParent()==pred && mask->getOpcode()==Instruction::And &&
           isa<ConstantInt>(mask->getOperand(1)) ? mask : nullptr;
  };
  auto *first=either->getOperand(0), *second=either->getOperand(1);
  auto *mask=maskTest(second);
  if(!mask || !maskTest(first) || !second->hasOneUse() || !mask->hasOneUse())return;
  auto *load=dyn_cast<LoadInst>(mask->getOperand(0));
  if(!load || load->getParent()!=pred || !load->isSimple() || !load->hasOneUse() ||
     !isa<GlobalVariable>(load->getPointerOperand()))return;
  for(auto *i=load->getNextNode();i!=br;i=i->getNextNode())
    if(i->mayHaveSideEffects() || i->mayReadFromMemory())return;

  auto *join=br->getSuccessor(0);
  auto *check=BasicBlock::Create(pred->getContext(),"check.flag",pred->getParent(),arm);
  auto *test=BranchInst::Create(join,arm,second,check);
  test->setDebugLoc(br->getDebugLoc());
  for(auto &phi:join->phis())phi.addIncoming(phi.getIncomingValueForBlock(pred),check);
  arm->replacePhiUsesWith(pred,check);
  br->setCondition(first);
  br->setSuccessor(1,check);
  br->setMetadata(LLVMContext::MD_prof,nullptr);
  either->eraseFromParent();
  load->moveBefore(test);
  mask->moveBefore(test);
  cast<Instruction>(second)->moveBefore(test);
}

inline int lower(const char *input, const char *sitesFile, const char *output) {
  std::ifstream records(sitesFile);
  std::map<std::string,uint32_t> table;
  std::set<uint32_t> ids;
  std::string row;
  while(std::getline(records,row)) {
    auto tab=row.find('\t');
    uint32_t id;
    if(tab==std::string::npos || StringRef(row).take_front(tab).getAsInteger(10,id) ||
       !ids.insert(id).second || !table.emplace(row.substr(tab),id).second)return 2;
  }
  if(!records.eof() || table.empty())return 2;
  LLVMContext ctx; SMDiagnostic err;
  auto mod=parseIRFile(input,err,ctx);
  if(!mod){err.print(input,errs());return 2;}
  SmallVector<std::pair<CallInst*,uint32_t>,16> sites;
  for(auto &f:*mod)for(auto &i:instructions(f))
    if(auto *c=dyn_cast<CallInst>(&i); c && c->isInlineAsm()) {
      auto *a=cast<InlineAsm>(c->getCalledOperand());
      if(!StringRef(a->getAsmString()).contains("__bug_table"))continue;
      if(!resumeSite(*c))return 3;
      auto key=location(*c);
      auto found=table.find(key);
      if(found==table.end()) {
        errs()<<"No unique site for "<<f.getName()<<key<<"\n";
        return 3;
      }
      sites.emplace_back(c,found->second);
      table.erase(found);
    }
  if(!table.empty()) {
    errs()<<"Unmatched resident warning site "<<table.begin()->second<<"\n";
    return 3;
  }
  StringRef name="bpf_ebpfos_warn_once";
  if(sites.empty() || mod->getNamedValue(name))return 3;
  DIBuilder db(*mod,true);
  auto *file=db.createFile("warning-site",".");
  auto *word=db.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
  auto *sig=db.createSubroutineType(db.getOrCreateTypeArray({nullptr,word}));
  auto *fn=Function::Create(FunctionType::get(Type::getVoidTy(ctx),{Type::getInt32Ty(ctx)},false),
                            GlobalValue::ExternalLinkage,name,*mod);
  fn->setSection(".ksyms");fn->setDSOLocal(false);
  fn->setSubprogram(db.createFunction(file,name,name,file,1,sig,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  db.finalize();
  for(auto [site,id]:sites) {
    IRBuilder<> b(site);b.SetCurrentDebugLocation(site->getDebugLoc());
    auto *call=b.CreateCall(fn,{b.getInt32(id)});
    if (call->getNextNode()!=site)return 4;
    outs()<<id<<"\t"<<site->getFunction()->getName()<<"\t";
    site->getArgOperand(2)->printAsOperand(outs(),false);outs()<<"\t";
    auto *next=site->getNextNode();
    site->eraseFromParent();
    if(call->getNextNode()!=next || !next)return 5;
    outs()<<next->getOpcodeName()<<"\n";
  }
  // Move complete cold call arms, including post-warning reloads.
  // Keep address computations in their original forward control flow.
  for(auto &entry:*mod) {
    if(entry.hasLocalLinkage() || !entry.getSection().starts_with("component/"))continue;
    // BPF can branch on a set bit directly, but has no jump-if-clear.
    // Put the join first for unprofiled optional work gated by an i1 argument.
    SmallVector<BranchInst*,4> flags;
    for(auto &block:entry) {
      auto *br=dyn_cast<BranchInst>(block.getTerminator());
      if(br && br->isConditional() && isa<Argument>(br->getCondition()) &&
         !br->getMetadata(LLVMContext::MD_prof))
        flags.push_back(br);
    }
    for(auto *br:flags) {
      auto *arm=br->getSuccessor(0), *join=br->getSuccessor(1);
      if(arm!=br->getParent()->getNextNode() || !arm->getSinglePredecessor() ||
         !join->getPrevNode() || join->getPrevNode()->getSingleSuccessor()!=join)
        continue;
      auto *end=arm;
      while(end && end!=join)end=end->getNextNode();
      if(end)entry.splice(entry.end(),&entry,arm->getIterator(),join->getIterator());
    }
    SmallVector<BasicBlock*,8> cold;
    for(auto &pred:entry) {
      auto *guard=dyn_cast<BranchInst>(pred.getTerminator());
      uint64_t taken,other;
      if(!guard || !guard->isConditional() ||
         !extractBranchWeights(*guard,taken,other) || taken==other)continue;
      unsigned unlikely=taken>other ? 1 : 0;
      auto *arm=guard->getSuccessor(unlikely);
      if(pred.getNextNode()!=arm || arm->getSinglePredecessor()!=&pred ||
         !arm->getSingleSuccessor() || arm->getNextNode()!=guard->getSuccessor(1-unlikely))
        continue;
      for(auto &inst:*arm) {
        auto *call=dyn_cast<CallInst>(&inst);
        if(call && call->getCalledFunction() && !call->getCalledFunction()->isIntrinsic()) {
          cold.push_back(arm);
          break;
        }
      }
    }
    for(auto *arm:cold) {
      arm->moveAfter(&entry.back());
      splitFlagTest(arm);
    }
  }
  if(verifyModule(*mod,&errs()))return 6;
  std::error_code ec;raw_fd_ostream out(output,ec,sys::fs::OF_None);
  if(ec)return 7;
  WriteBitcodeToFile(*mod,out);
  out.close();
  return out.has_error() ? 7 : 0;
}
} // namespace component_link::warnings

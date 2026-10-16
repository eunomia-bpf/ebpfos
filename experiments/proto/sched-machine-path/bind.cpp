// SPDX-License-Identifier: GPL-2.0-only
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "tools/componentizer/plan/koperation_binding.h"
static bool word(const btf *types,unsigned id){
 for(unsigned depth=0;depth<32;++depth){
  auto *type=btf__type_by_id(types,id);if(!type)return false;
  if(btf_is_mod(type)||btf_is_typedef(type)){id=type->type;continue;}
  return btf_is_int(type)&&type->size==8&&btf_int_bits(type)==64&&
         btf_int_offset(type)==0&&btf_int_encoding(type)==0;
 }return false;
}
int main(int argc,char **argv){if(argc!=4)return 2;llvm::LLVMContext c;llvm::SMDiagnostic e;auto m=llvm::parseIRFile(argv[1],e,c);if(!m)return 3;auto *bt=btf__parse(argv[2],nullptr);if(libbpf_get_error(bt))return 4;int id=btf__find_by_name_kind(bt,"bpf_ebpfos_kop_tzcnt64",BTF_KIND_FUNC);if(id<1)return 5;auto *function=btf__type_by_id(bt,id);
 auto *prototype=btf__type_by_id(bt,function->type);
 if(!prototype||!btf_is_func_proto(prototype)||btf_vlen(prototype)!=1||
    !word(bt,prototype->type)||!word(bt,btf_params(prototype)[0].type))return 9;
 auto *table=m->getOrInsertNamedMetadata("ebpfos.koperation.bindings");unsigned old=koperation_data::descriptorId(*m,"tzcnt64");if(old&&old!=unsigned(id))return 6;if(!old)table->addOperand(llvm::MDNode::get(c,{llvm::MDString::get(c,"tzcnt64"),llvm::ConstantAsMetadata::get(llvm::ConstantInt::get(llvm::Type::getInt32Ty(c),id))}));llvm::outs()<<"descriptor,previous_id,execution_id\ntzcnt64,"<<old<<','<<id<<'\n';btf__free(bt);if(llvm::verifyModule(*m,&llvm::errs()))return 7;std::error_code ec;llvm::raw_fd_ostream out(argv[3],ec);if(ec)return 8;llvm::WriteBitcodeToFile(*m,out);return 0;}

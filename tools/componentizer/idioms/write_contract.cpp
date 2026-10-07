// SPDX-License-Identifier: GPL-2.0-only
// Source field-write contracts and complete-closure fixture preparation.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdarg>
#include <cstdio>
#include <fstream>
#include <optional>
#include <map>
#include <vector>
#include <set>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Output("out", cl::Required),
    Report("report", cl::Required), Image("btf"), Header("header");
static cl::list<std::string> Types("type", cl::ZeroOrMore);
static cl::opt<bool> AuditOnly("audit-only");
static unsigned strip(const btf *image, unsigned id) {
  while (auto *type=btf__type_by_id(image,id)) {
    if (!btf_is_mod(type) && !btf_is_typedef(type) && !btf_is_type_tag(type)) break;
    id=type->type;
  }
  return id;
}
struct Field { std::string name; unsigned type; };
static std::optional<Field> field(const btf *image, unsigned id,
                                  uint64_t offset, uint64_t width) {
  auto *record=btf__type_by_id(image,strip(image,id));
  if (!record || !btf_is_struct(record)) return std::nullopt;
  for (unsigned index=0; index<btf_vlen(record); ++index) {
    if (btf_member_bitfield_size(record,index) || btf_member_bit_offset(record,index)%8) continue;
    auto member=btf_members(record)[index];
    uint64_t start=btf_member_bit_offset(record,index)/8;
    auto size=btf__resolve_size(image,member.type);
    if (size<0 || offset<start || offset-start>uint64_t(size) ||
        width>uint64_t(size)-(offset-start)) continue;
    std::string name=btf__name_by_offset(image,member.name_off);
    auto *type=btf__type_by_id(image,strip(image,member.type));
    if (type && btf_is_struct(type)) {
      auto nested=field(image,member.type,offset-start,width);
      if (nested) return Field{name.empty()?nested->name:name+"."+nested->name,nested->type};
    } else if (offset==start && width==uint64_t(size) && type &&
               (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)))
      return Field{name,member.type};
  }
  return std::nullopt;
}
static void offsets(const btf *image, unsigned id, FILE *header,
                    const std::string &name, uint64_t base=0) {
  auto *type=btf__type_by_id(image,strip(image,id));
  if (!type || (!btf_is_struct(type) && !btf_is_union(type))) return;
  for (unsigned index=0;index<btf_vlen(type);++index) {
    auto member=btf_members(type)[index];
    if (btf_member_bitfield_size(type,index) || btf_member_bit_offset(type,index)%8) continue;
    const char *field=btf__name_by_offset(image,member.name_off);
    uint64_t offset=base+btf_member_bit_offset(type,index)/8;
    if (!*field) offsets(image,member.type,header,name,offset);
    else fprintf(header,"enum { SOURCE_OFFSET_%s_%s = %llu };\n",
        name.c_str(),field,(unsigned long long)offset);
  }
}
static void dump(void *context, const char *format, va_list args) {
  vfprintf(static_cast<FILE *>(context),format,args);
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  LLVMContext context; SMDiagnostic diagnostic;
  auto module=parseIRFile(Input,diagnostic,context);
  if (!module) { diagnostic.print(argv[0],errs()); return 1; }
  if (!module->getModuleInlineAsm().empty()) report_fatal_error("unresolved file assembly in closure");
  btf *image=Image.empty()?nullptr:btf__parse(Image.c_str(),nullptr);
  if ((!AuditOnly || !Header.empty()) && (!image || libbpf_get_error(image)))
    report_fatal_error("source BTF required");
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> ids;
  if (image && !libbpf_get_error(image))
    for (unsigned id=1;id<btf__type_cnt(image);++id) {
      auto *type=btf__type_by_id(image,id);
      if (btf_is_func(type) || btf_is_struct(type))
        ids[{btf_kind(type),btf__name_by_offset(image,type->name_off)}].push_back(id);
    }
  auto unique=[&](unsigned kind,const std::string &name) -> int {
    auto found=ids.find({kind,name});
    if (found==ids.end()) return -1;
    if (found->second.size()!=1) report_fatal_error(Twine("ambiguous source BTF name: ")+name);
    return found->second.front();
  };
  std::ofstream report(Report);
  if (!report) report_fatal_error("cannot write field contract");
  report<<"function\targument\ttype\tfield\toffset\tbytes\tvolatile\tatomic\n";
  unsigned definitions=0,writes=0,calls=0;
  std::map<std::string,std::set<unsigned>> accessedTypes;
  for (Function &function:*module) {
    if (function.isDeclaration()) continue;
    ++definitions;
    // Normalize the compiled ABI and remove source profiling instrumentation
    // in both test arms. No source instruction is erased or substituted.
    if (!AuditOnly) {
    function.setCallingConv(CallingConv::C);
    function.setVisibility(GlobalValue::DefaultVisibility);
    function.setSection(".text");
    for (auto name:{"target-cpu","target-features","tune-cpu","fentry-call",
                   "fentry-record","patchable-function-entry","patchable-function-prefix"})
      function.removeFnAttr(name);
    }
    SmallVector<Metadata *,8> authority;
    int id=AuditOnly?-1:unique(BTF_KIND_FUNC,function.getName().str());
    auto *signature=id>0?btf__type_by_id(image,btf__type_by_id(image,id)->type):nullptr;
    for (Instruction &instruction:instructions(function)) {
      if (auto *call=dyn_cast<CallBase>(&instruction)) {
        if (call->isInlineAsm()) report_fatal_error("closure has an unlifted instruction");
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if (!callee) report_fatal_error("closure has an unresolved indirect target");
        if (!callee->isIntrinsic()) {
          if (callee->isDeclaration()) report_fatal_error("closure has an external implementation");
          if (!AuditOnly) call->setCallingConv(CallingConv::C);
          ++calls;
        }
        if (!AuditOnly && isa<MemIntrinsic>(instruction))
          report_fatal_error("memory intrinsic needs its own write contract");
      }
      if (AuditOnly) continue;
      auto *store=dyn_cast<StoreInst>(&instruction);
      if (isa<AtomicRMWInst>(instruction) || isa<AtomicCmpXchgInst>(instruction))
        report_fatal_error("atomic effect needs its own write contract");
      if (!store) continue;
      if (!store->getValueOperand()->getType()->isIntegerTy() || store->isAtomic())
        report_fatal_error("non-scalar or atomic store needs a separate contract");
      APInt offset(module->getDataLayout().getIndexSizeInBits(store->getPointerAddressSpace()),0);
      auto *base=store->getPointerOperand()->stripAndAccumulateConstantOffsets(
          module->getDataLayout(),offset,true);
      auto *argument=dyn_cast<Argument>(base);
      auto width=module->getDataLayout().getTypeStoreSize(store->getValueOperand()->getType());
      if (!argument || argument->getParent()!=&function || !signature ||
          !btf_is_func_proto(signature) || btf_vlen(signature)!=function.arg_size() ||
          !offset.isSignedIntN(64) || offset.isNegative() || width.isScalable())
        report_fatal_error("write has no exact argument/extent contract");
      auto *pointer=btf__type_by_id(image,strip(image,btf_params(signature)[argument->getArgNo()].type));
      if (!pointer || !btf_is_ptr(pointer)) report_fatal_error("write argument is not a source pointer");
      unsigned typeId=strip(image,pointer->type);
      auto selected=field(image,typeId,offset.getZExtValue(),width.getFixedValue());
      if (!selected) report_fatal_error("write is not an exact scalar BTF field");
      auto typeName=btf__name_by_offset(image,btf__type_by_id(image,typeId)->name_off);
      accessedTypes[typeName].insert(typeId);
      report<<function.getName().str()<<'\t'<<argument->getArgNo()<<'\t'<<typeName<<'\t'
            <<selected->name<<'\t'<<offset.getZExtValue()<<'\t'<<width.getFixedValue()<<'\t'
            <<store->isVolatile()<<'\t'<<store->isAtomic()<<'\n';
      auto number=[&](uint64_t value){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
      authority.push_back(MDNode::get(context,{number(argument->getArgNo()),MDString::get(context,typeName),
          MDString::get(context,selected->name),number(offset.getZExtValue()),number(width.getFixedValue())}));
      ++writes;
    }
    if (!AuditOnly) function.setMetadata("ebpfos.source.write.fields",MDNode::get(context,authority));
  }
  if (!Header.empty()) {
    FILE *header=fopen(Header.c_str(),"w");
    if (!header) report_fatal_error("cannot create fixture header");
    auto *printer=btf_dump__new(image,dump,header,nullptr);
    if (!printer || libbpf_get_error(printer)) report_fatal_error("cannot dump BTF types");
    fputs("/* Test fixtures: exact source BTF, no native object imports. */\n",header);
    for (const auto &name:Types) {
      // A linked image can contain multiple layouts with the same tag. The
      // source function's prototype selects its layout, not the first name.
      auto accessed=accessedTypes.find(name);
      int id;
      if (accessed==accessedTypes.end()) id=unique(BTF_KIND_STRUCT,name);
      else {
        if (accessed->second.size()!=1)
          report_fatal_error(Twine("conflicting accessed BTF layouts: ")+name);
        id=*accessed->second.begin();
      }
      if (id<=0 || btf_dump__dump_type(printer,id)) report_fatal_error("missing fixture type");
      auto *type=btf__type_by_id(image,id);
      fprintf(header,"enum { SOURCE_SIZE_%s = %u };\n",name.c_str(),type->size);
      offsets(image,id,header,name);
    }
    btf_dump__free(printer); fclose(header);
  }
  if (image && !libbpf_get_error(image)) btf__free(image);
  if (verifyModule(*module,&errs())) return 1;
  std::error_code error; raw_fd_ostream output(Output,error,sys::fs::OF_None);
  if (error) return 1;
  WriteBitcodeToFile(*module,output);
  outs()<<"WRITE_CLOSURE definitions="<<definitions<<" fields="<<writes<<" calls="<<calls<<'\n';
}

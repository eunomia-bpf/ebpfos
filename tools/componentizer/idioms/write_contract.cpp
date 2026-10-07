// SPDX-License-Identifier: GPL-2.0-only
// Source field-write contracts and complete-closure fixture preparation.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "llvm/Passes/PassBuilder.h"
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
// The differential oracle executes the original x86 instructions. It needs
// the same component ABI preparation but produces no BPF write contract.
static cl::opt<bool> OracleABI("oracle-abi");
static unsigned strip(const btf *image, unsigned id) {
  while (auto *type=btf__type_by_id(image,id)) {
    if (!btf_is_mod(type) && !btf_is_typedef(type) && !btf_is_type_tag(type)) break;
    id=type->type;
  }
  return id;
}
struct Field {
  std::string name; uint64_t offset, bytes;
  bool pointerClear=false, pointerArgument=false;
};
// LLVM may coalesce adjacent source fields into one ordinary integer store.
// Describe complete leaves without changing the store. Pointer leaves need
// a complete zero write or a matching pointer argument. Padding, partial
// leaves, unions and bitfields fail. These records grant no pointer authority.
static std::optional<std::vector<Field>> fields(const btf *image, unsigned id,
                                               uint64_t offset, uint64_t width,
                                               bool zero=false,
                                               std::optional<unsigned> pointee=std::nullopt) {
  auto *record=btf__type_by_id(image,strip(image,id));
  if (!width) return std::vector<Field>{};
  if (record && (btf_is_int(record) || btf_is_enum(record) || btf_is_enum64(record)) &&
      offset==0 && width==uint64_t(btf__resolve_size(image,id)))
    return std::vector<Field>{{"",0,width}};
  // Keep complete pointer writes: zero clears a cell, while a matching
  // argument records its source identity. Neither grants lifetime, ownership
  // transfer, publication synchronization or a different pointer kind.
  if (record && btf_is_ptr(record) && offset==0 &&
      width==uint64_t(btf__resolve_size(image,id)) &&
      (zero || (pointee && *pointee==strip(image,record->type))))
    return std::vector<Field>{{"",0,width,zero,!zero}};
  std::vector<Field> result;
  if (record && btf_is_array(record)) {
    auto *array=btf_array(record);
    auto size=btf__resolve_size(image,array->type);
    if (size<=0) return std::nullopt;
    while (width) {
      uint64_t index=offset/size, start=index*size, count=std::min<uint64_t>(width,uint64_t(size)-offset%size);
      if (index>=array->nelems) return std::nullopt;
      auto element=fields(image,array->type,offset%size,count,zero,pointee);
      if (!element) return std::nullopt;
      for (auto leaf:*element)
        result.push_back({"["+std::to_string(index)+"]"+
            (leaf.name.empty() || leaf.name.front()=='['?"":".")+leaf.name,
            start+leaf.offset,leaf.bytes,leaf.pointerClear,leaf.pointerArgument});
      offset+=count; width-=count;
    }
    return result;
  }
  if (!record || !btf_is_struct(record)) return std::nullopt;
  for (unsigned index=0; index<btf_vlen(record); ++index) {
    auto member=btf_members(record)[index];
    uint64_t start=btf_member_bit_offset(record,index)/8;
    auto size=btf__resolve_size(image,member.type);
    if (size<0) return std::nullopt;
    if (!size) continue; // Zero-length layout markers cover no bytes.
    if (offset>=start && offset-start>=uint64_t(size)) continue;
    if (offset<start || btf_member_bitfield_size(record,index) ||
        btf_member_bit_offset(record,index)%8) return std::nullopt;
    uint64_t count=std::min(width,uint64_t(size)-(offset-start));
    auto nested=fields(image,member.type,offset-start,count,zero,pointee);
    if (!nested) return std::nullopt;
    std::string name=btf__name_by_offset(image,member.name_off);
    auto *type=btf__type_by_id(image,strip(image,member.type));
    for (auto leaf:*nested)
      result.push_back({name.empty()?leaf.name:name+(leaf.name.empty() ||
          btf_is_array(type)?"":".")+leaf.name,start+leaf.offset,leaf.bytes,
          leaf.pointerClear,leaf.pointerArgument});
    offset+=count; width-=count;
    if (!width) return result;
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
struct Footprint { uint64_t start,step,count,width; };
static std::optional<Footprint> footprint(Value *pointer, Value *base,
                                          uint64_t width, ScalarEvolution &evolution) {
  auto *offset=evolution.getMinusSCEV(evolution.getSCEV(pointer),evolution.getSCEV(base));
  auto constant=[](const SCEV *value) -> std::optional<uint64_t> {
    auto *number=dyn_cast<SCEVConstant>(value);
    if (!number || !number->getAPInt().isSignedIntN(64) || number->getAPInt().isNegative())
      return std::nullopt;
    return number->getAPInt().getZExtValue();
  };
  if (auto start=constant(offset)) return Footprint{*start,0,1,width};
  auto *recurrence=dyn_cast<SCEVAddRecExpr>(offset);
  if (!recurrence || !recurrence->isAffine()) return std::nullopt;
  auto start=constant(recurrence->getStart());
  auto step=constant(recurrence->getStepRecurrence(evolution));
  auto trips=constant(evolution.getBackedgeTakenCount(recurrence->getLoop()));
  if (!start || !step || !trips || *trips==UINT64_MAX ||
      (*step && *trips>(UINT64_MAX-*start)/ *step)) return std::nullopt;
  // The source loop itself establishes the finite set. Reject wraparound;
  // the stock verifier still checks every execution-time access and bound.
  auto end=evolution.getUnsignedRange(offset).getUnsignedMax();
  if (end.getActiveBits()>64 || end.getZExtValue()>*start+*step* *trips)
    return std::nullopt;
  return Footprint{*start,*step,*trips+1,width};
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  LLVMContext context; SMDiagnostic diagnostic;
  auto module=parseIRFile(Input,diagnostic,context);
  if (!module) { diagnostic.print(argv[0],errs()); return 1; }
  if (!module->getModuleInlineAsm().empty()) report_fatal_error("unresolved file assembly in closure");
  btf *image=Image.empty()?nullptr:btf__parse(Image.c_str(),nullptr);
  if (((!AuditOnly && !OracleABI) || !Header.empty()) && (!image || libbpf_get_error(image)))
    report_fatal_error("source BTF required");
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> ids;
  if (image && !libbpf_get_error(image))
    for (unsigned id=1;id<btf__type_cnt(image);++id) {
      auto *type=btf__type_by_id(image,id);
      if (btf_is_func(type) || btf_is_struct(type) || btf_is_typedef(type) ||
          btf_is_enum(type) || btf_is_enum64(type))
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
  report<<"function\targument\ttype\tfield\toffset\tbytes\tvolatile\tatomic\tstride\tcount\tpointer_clear\tpointer_argument\n";
  unsigned definitions=0,writes=0,calls=0;
  FunctionAnalysisManager analyses;
  PassBuilder builder;
  builder.registerFunctionAnalyses(analyses);
  std::map<std::string,std::set<unsigned>> accessedTypes;
  std::map<std::string,std::set<unsigned>> parameterTypes;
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
    SmallVector<Metadata *,8> ranges;
    int id=AuditOnly || OracleABI?-1:unique(BTF_KIND_FUNC,function.getName().str());
    auto *signature=id>0?btf__type_by_id(image,btf__type_by_id(image,id)->type):nullptr;
    // Read-only pointer arguments still need exact fixture layouts.
    // Their source prototype selects a type; its name grants no permission.
    if (signature && btf_is_func_proto(signature) &&
        btf_vlen(signature)==function.arg_size()) {
      for (unsigned index=0;index<function.arg_size();++index) {
        auto *argument=function.getArg(index);
        if (!argument->getType()->isPointerTy() || argument->use_empty()) continue;
        auto *pointer=btf__type_by_id(image,strip(image,btf_params(signature)[index].type));
        if (!pointer || !btf_is_ptr(pointer)) continue;
        unsigned target=strip(image,pointer->type);
        auto *record=btf__type_by_id(image,target);
        if (!record || !btf_is_struct(record)) continue;
        std::string name=btf__name_by_offset(image,record->name_off);
        if (!name.empty()) parameterTypes[name].insert(target);
        for (unsigned alias=pointer->type;alias!=target;) {
          auto *type=btf__type_by_id(image,alias);
          if (btf_is_typedef(type))
            parameterTypes[btf__name_by_offset(image,type->name_off)].insert(alias);
          alias=type->type;
        }
      }
    }
    for (Instruction &instruction:instructions(function)) {
      if (auto *call=dyn_cast<CallBase>(&instruction)) {
        if (call->isInlineAsm()) {
          // Empty templates retain operand/clobber semantics in LLVM/BPF.
          if (!OracleABI && !cast<InlineAsm>(call->getCalledOperand())->getAsmString().empty())
            report_fatal_error("closure has an unlifted instruction");
          continue;
        }
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if (!callee) report_fatal_error("closure has an unresolved indirect target");
        if (!callee->isIntrinsic()) {
          if (callee->isDeclaration()) report_fatal_error("closure has an external implementation");
          if (!AuditOnly) call->setCallingConv(CallingConv::C);
          ++calls;
        }
        if (!AuditOnly && !OracleABI && call->mayWriteToMemory() && callee->isIntrinsic() &&
            !isa<MemIntrinsic>(call) && !isa<DbgInfoIntrinsic>(call) &&
            callee->getIntrinsicID()!=Intrinsic::assume &&
            callee->getIntrinsicID()!=Intrinsic::lifetime_start &&
            callee->getIntrinsicID()!=Intrinsic::lifetime_end)
          report_fatal_error("effectful intrinsic needs its own write contract");
      }
      if (AuditOnly || OracleABI) continue;
      auto *store=dyn_cast<StoreInst>(&instruction);
      auto *memory=dyn_cast<MemIntrinsic>(&instruction);
      auto *rmw=dyn_cast<AtomicRMWInst>(&instruction);
      auto *exchange=dyn_cast<AtomicCmpXchgInst>(&instruction);
      if (!store && !memory && !rmw && !exchange) continue;
      Value *value=store?store->getValueOperand():rmw?rmw->getValOperand():
          exchange?exchange->getNewValOperand():nullptr;
      bool atomic=rmw || exchange || (store && store->isAtomic());
      auto *null=dyn_cast_or_null<ConstantPointerNull>(value);
      auto *pointerArgument=dyn_cast_or_null<Argument>(value);
      if (pointerArgument && (!pointerArgument->getType()->isPointerTy() ||
          pointerArgument->getType()->getPointerAddressSpace()!=0)) pointerArgument=nullptr;
      bool zero=null && null->getType()->getAddressSpace()==0;
      if (auto *integer=dyn_cast_or_null<ConstantInt>(value)) zero=integer->isZero();
      if (auto *set=dyn_cast_or_null<MemSetInst>(memory))
        if (auto *byte=dyn_cast<ConstantInt>(set->getValue())) zero=byte->isZero();
      if (value && !value->getType()->isIntegerTy() &&
          !(null && zero && !atomic) && !(pointerArgument && !atomic))
        report_fatal_error("non-scalar write needs a separate contract");
      if (atomic && !value->getType()->isIntegerTy(32) && !value->getType()->isIntegerTy(64))
        report_fatal_error("atomic width needs a separate contract");
      if (atomic && (isa<PtrToIntInst>(value) ||
          (exchange && isa<PtrToIntInst>(exchange->getCompareOperand()))))
        report_fatal_error("pointer-derived atomic value needs a separate contract");
      Value *destination=store?store->getPointerOperand():rmw?rmw->getPointerOperand():
          exchange?exchange->getPointerOperand():memory->getDest();
      bool isVolatile=store?store->isVolatile():rmw?rmw->isVolatile():
          exchange?exchange->isVolatile():memory->isVolatile();
      uint64_t bytes;
      if (memory) {
        auto *length=dyn_cast<ConstantInt>(memory->getLength());
        if (!length || length->getValue().getActiveBits()>64)
          report_fatal_error("memory intrinsic needs a constant extent contract");
        bytes=length->getZExtValue();
      } else {
        auto size=module->getDataLayout().getTypeStoreSize(value->getType());
        if (size.isScalable()) report_fatal_error("scalable write needs a separate contract");
        bytes=size.getFixedValue();
      }
      // Retain the instruction, ordering and success/failure semantics. These
      // are source footprints, not ownership transfers or verifier references.
      if (atomic && (store?store->getAlign():rmw?rmw->getAlign():exchange->getAlign()).value()<bytes)
        report_fatal_error("atomic write lacks natural alignment");
      Value *base=getUnderlyingObject(destination);
      auto &evolution=analyses.getResult<ScalarEvolutionAnalysis>(function);
      auto extent=footprint(destination,base,bytes,evolution);
      if (extent && bytes>UINT64_MAX-(extent->start+extent->step*(extent->count-1)))
        report_fatal_error("write extent wraps the address space");
      auto *argument=dyn_cast<Argument>(base);
      auto number=[&](uint64_t value){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
      auto recordRange=[&](StringRef type, StringRef name, uint64_t argumentIndex) {
        if (pointerArgument) report_fatal_error("non-scalar write needs a separate contract");
        report<<function.getName().str()<<'\t'<<argumentIndex<<'\t'<<type.str()<<'\t'
              <<name.str()<<'\t'<<extent->start<<'\t'<<bytes<<'\t'<<isVolatile<<'\t'<<atomic<<'\t'
              <<extent->step<<'\t'<<extent->count<<"\t0\t-1\n";
        ranges.push_back(MDNode::get(context,{number(argumentIndex),MDString::get(context,type),
            number(extent->start),number(extent->step),number(extent->count),number(bytes)}));
        ++writes;
      };
      if (auto *allocation=dyn_cast<AllocaInst>(base)) {
        auto *count=dyn_cast<ConstantInt>(allocation->getArraySize());
        auto size=module->getDataLayout().getTypeAllocSize(allocation->getAllocatedType());
        if (!extent || !count || count->getValue().getActiveBits()>64 || size.isScalable() ||
            (count->getZExtValue() && size.getFixedValue()>UINT64_MAX/count->getZExtValue()))
          report_fatal_error("stack write has no fixed allocation contract");
        uint64_t limit=size.getFixedValue()*count->getZExtValue();
        uint64_t end=extent->start+extent->step*(extent->count-1);
        if (end>limit || bytes>limit-end) report_fatal_error("stack write exceeds allocation");
        recordRange("stack","allocation",UINT64_MAX);
        continue;
      }
      if (!argument || argument->getParent()!=&function || !signature ||
          !btf_is_func_proto(signature) || btf_vlen(signature)!=function.arg_size() ||
          !extent)
        report_fatal_error("write has no exact argument/extent contract");
      auto *pointer=btf__type_by_id(image,strip(image,btf_params(signature)[argument->getArgNo()].type));
      if (!pointer || !btf_is_ptr(pointer)) report_fatal_error("write argument is not a source pointer");
      unsigned typeId=strip(image,pointer->type);
      auto *sourceType=btf__type_by_id(image,typeId);
      // An integer-element buffer has no enclosing record layout. Express
      // every footprint in bytes, including copies spanning several elements.
      // The caller must prove its actual allocation, alignment and lifetime.
      if (sourceType && btf_is_int(sourceType)) {
        recordRange("bytes","buffer",argument->getArgNo());
        continue;
      }
      if (extent->count!=1) report_fatal_error("write is not an exact scalar BTF field");
      bool pointerLayout=!atomic &&
          module->getDataLayout().getPointerSize(0)==8 && btf__pointer_size(image)==8 &&
          !module->getDataLayout().isNonIntegralAddressSpace(0);
      std::optional<unsigned> pointee;
      if (pointerLayout && pointerArgument && signature &&
          pointerArgument->getArgNo()<btf_vlen(signature)) {
        auto *source=btf__type_by_id(image,strip(image,
            btf_params(signature)[pointerArgument->getArgNo()].type));
        if (source && btf_is_ptr(source)) pointee=strip(image,source->type);
      }
      auto selected=fields(image,typeId,extent->start,bytes,pointerLayout && zero,pointee);
      if (pointerArgument && (!selected || selected->size()!=1 ||
          !selected->front().pointerArgument))
        report_fatal_error("non-scalar write needs a separate contract");
      if (!selected || (atomic && selected->size()!=1))
        report_fatal_error("write is not an exact scalar BTF field");
      std::string typeName=btf__name_by_offset(image,btf__type_by_id(image,typeId)->name_off);
      unsigned namedId=typeId;
      // Anonymous records obtain their public name from this exact prototype's
      // typedef chain. Never select a same-sized unrelated record by name.
      if (typeName.empty()) {
        for (unsigned id=pointer->type;id!=typeId;) {
          auto *alias=btf__type_by_id(image,id);
          if (btf_is_typedef(alias)) {
            typeName=btf__name_by_offset(image,alias->name_off); namedId=id; break;
          }
          id=alias->type;
        }
      }
      accessedTypes[typeName].insert(namedId);
      for (auto leaf:*selected) {
        report<<function.getName().str()<<'\t'<<argument->getArgNo()<<'\t'<<typeName<<'\t'
              <<leaf.name<<'\t'<<leaf.offset<<'\t'<<leaf.bytes<<'\t'
              <<isVolatile<<'\t'<<atomic<<"\t0\t1\t"<<leaf.pointerClear<<'\t'
              <<(leaf.pointerArgument?int(pointerArgument->getArgNo()):-1)<<'\n';
        authority.push_back(MDNode::get(context,{number(argument->getArgNo()),MDString::get(context,typeName),
            MDString::get(context,leaf.name),number(leaf.offset),number(leaf.bytes),number(leaf.pointerClear),
            number(leaf.pointerArgument?pointerArgument->getArgNo():uint64_t(-1))}));
        ++writes;
      }
    }
    if (!AuditOnly && !OracleABI) {
      function.setMetadata("ebpfos.source.write.fields",MDNode::get(context,authority));
      function.setMetadata("ebpfos.source.write.ranges",MDNode::get(context,ranges));
    }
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
      if (accessed==accessedTypes.end()) {
        auto parameter=parameterTypes.find(name);
        if (parameter!=parameterTypes.end()) {
          if (parameter->second.size()!=1)
            report_fatal_error(Twine("conflicting parameter BTF layouts: ")+name);
          id=*parameter->second.begin();
        } else {
          id=unique(BTF_KIND_STRUCT,name);
          if (id<=0) id=unique(BTF_KIND_TYPEDEF,name);
          if (id<=0) id=unique(BTF_KIND_ENUM,name);
          if (id<=0) id=unique(BTF_KIND_ENUM64,name);
        }
      }
      else {
        if (accessed->second.size()!=1)
          report_fatal_error(Twine("conflicting accessed BTF layouts: ")+name);
        id=*accessed->second.begin();
        if (auto parameter=parameterTypes.find(name);parameter!=parameterTypes.end())
          for (unsigned other:parameter->second)
            if (strip(image,other)!=strip(image,id))
              report_fatal_error(Twine("conflicting parameter BTF layouts: ")+name);
      }
      if (id<=0 || btf_dump__dump_type(printer,id)) report_fatal_error("missing fixture type");
      auto size=btf__resolve_size(image,id);
      if (size<0) report_fatal_error("fixture type has no fixed size");
      fprintf(header,"enum { SOURCE_SIZE_%s = %llu };\n",name.c_str(),(unsigned long long)size);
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

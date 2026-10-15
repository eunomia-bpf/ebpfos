// SPDX-License-Identifier: GPL-2.0-only
// Source field-write contracts and complete-closure fixture preparation.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolutionExpressions.h"
#include "aggregate_returns.h"
#include "locked_bits_footprint.h"
#include "bitfield_writes.h"
#include "debug_parameters.h"
#include "../../ownership/btf_c_enums.h"
#include "../../ownership/btf_c_layouts.h"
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
    Report("report", cl::Required), Image("btf"), Header("header"), BitsReport("bits-report");
static cl::list<std::string> Types("type", cl::ZeroOrMore), HeaderGlobals("global",cl::ZeroOrMore);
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
// Zeroing a complete numeric representation does not interpret a union view.
static bool numericStorage(const btf *image,unsigned id) {
  auto *type=btf__type_by_id(image,strip(image,id));
  if (!type)return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))return true;
  if (btf_is_array(type))return numericStorage(image,btf_array(type)->type);
  if (!btf_is_struct(type) && !btf_is_union(type))return false;
  for (unsigned i=0;i<btf_vlen(type);++i)
    if (!numericStorage(image,btf_members(type)[i].type))return false;
  return true;
}
// Only by-value, complete subobjects. No union interpretation or pointer hop.
static void subobjects(const btf *image,unsigned id,uint64_t offset,std::set<unsigned> &types) {
  id=strip(image,id);
  auto *type=btf__type_by_id(image,id);
  auto size=btf__resolve_size(image,id);
  if (!type || size<=0 || offset>=uint64_t(size))return;
  if (!offset)types.insert(id);
  if (btf_is_array(type)) {
    unsigned element=btf_array(type)->type;
    auto width=btf__resolve_size(image,element);
    if (width>0)subobjects(image,element,offset%width,types);
  } else if (btf_is_struct(type)) {
    for (unsigned i=0;i<btf_vlen(type);++i) {
      uint64_t start=btf_member_bit_offset(type,i)/8;
      if (!btf_member_bitfield_size(type,i) && !(btf_member_bit_offset(type,i)%8) && offset>=start)
        subobjects(image,btf_members(type)[i].type,offset-start,types);
    }
  }
}
struct Borrow { Argument *argument; uint64_t offset; };
static std::optional<Borrow> borrow(Value *value,const DataLayout &layout) {
  if (!value || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()!=0)
    return std::nullopt;
  APInt offset(layout.getIndexSizeInBits(0),0);
  while (auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt part(offset.getBitWidth(),0); bool overflow=false;
    if (!gep->isInBounds() || gep->getPointerAddressSpace()!=0 ||
        !gep->accumulateConstantOffset(layout,part))return std::nullopt;
    offset=offset.sadd_ov(part,overflow);
    if (overflow)return std::nullopt;
    value=gep->getPointerOperand();
  }
  auto *argument=dyn_cast<Argument>(value);
  if (!argument || argument->getType()->getPointerAddressSpace()!=0 || offset.isNegative() ||
      offset.getActiveBits()>64)return std::nullopt;
  return Borrow{argument,offset.getZExtValue()};
}
// A nominal pointer cell is not the extent or lifetime of its stored value.
static unsigned pointerCell(const btf *image,unsigned id,uint64_t offset) {
  id=strip(image,id);
  auto *type=btf__type_by_id(image,id);
  if (!type)return 0;
  if (btf_is_ptr(type))return offset?0:id;
  if (btf_is_array(type)) {
    auto *array=btf_array(type);
    auto size=btf__resolve_size(image,array->type);
    if (size<=0 || offset/size>=array->nelems)return 0;
    return pointerCell(image,array->type,offset%size);
  }
  if (!btf_is_struct(type))return 0;
  for (unsigned i=0;i<btf_vlen(type);++i) {
    if (btf_member_bitfield_size(type,i) || btf_member_bit_offset(type,i)%8)continue;
    const auto &member=btf_members(type)[i];
    uint64_t start=btf_member_bit_offset(type,i)/8;
    auto size=btf__resolve_size(image,member.type);
    if (size>0 && offset>=start && offset-start<uint64_t(size))
      return pointerCell(image,member.type,offset-start);
  }
  return 0;
}
static bool bytePath(Value *value,LoadInst *root,SmallPtrSetImpl<Value *> &path) {
  if (value==root)return true;
  if (!path.insert(value).second)return false;
  bool matched=false;
  if (auto *gep=dyn_cast<GEPOperator>(value))
    matched=gep->getPointerAddressSpace()==0 && gep->getSourceElementType()->isIntegerTy(8) &&
        bytePath(gep->getPointerOperand(),root,path);
  path.erase(value);
  return matched;
}
// LLVM may coalesce adjacent source fields into one ordinary integer store.
// Describe complete leaves without changing the store. Pointer leaves need
// a complete zero write or a matching typed borrow. Padding, partial leaves
// and interpreted unions/bitfields fail; complete numeric-zero representations
// are recorded separately. These records grant no pointer authority.
static std::optional<std::vector<Field>> fields(const btf *image, unsigned id,
                                               uint64_t offset, uint64_t width,
                                               bool zero=false,
                                               const std::set<unsigned> &pointees={},bool unionZero=false) {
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
      (zero || pointees.count(strip(image,record->type))))
    return std::vector<Field>{{"",0,width,zero,!zero}};
  if (record && btf_is_union(record) && unionZero && offset==0 && width==record->size &&
      numericStorage(image,id))
    return std::vector<Field>{{"<zero-storage>",0,width}};
  std::vector<Field> result;
  if (record && btf_is_array(record)) {
    auto *array=btf_array(record);
    auto size=btf__resolve_size(image,array->type);
    if (size<=0) return std::nullopt;
    while (width) {
      uint64_t index=offset/size, start=index*size, count=std::min<uint64_t>(width,uint64_t(size)-offset%size);
      if (index>=array->nelems) return std::nullopt;
      auto element=fields(image,array->type,offset%size,count,zero,pointees,unionZero);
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
    auto nested=fields(image,member.type,offset-start,count,zero,pointees,unionZero);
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
// A fixture can need a record reached through its source argument's member.
// Follow by-value layout and at most one pointer: never choose the first
// duplicate tag or search an unrelated object graph for a convenient layout.
static void memberTypes(const btf *image,unsigned id,StringRef name,bool pointer,
                        std::set<std::pair<unsigned,bool>> &seen,std::set<unsigned> &selected) {
  id=strip(image,id);
  if (!seen.insert({id,pointer}).second)return;
  auto *type=btf__type_by_id(image,id);
  if (!type)return;
  if (btf_is_struct(type) || btf_is_union(type)) {
    if (name==btf__name_by_offset(image,type->name_off))selected.insert(id);
    for (unsigned i=0;i<btf_vlen(type);++i)
      memberTypes(image,btf_members(type)[i].type,name,pointer,seen,selected);
  } else if (btf_is_array(type))
    memberTypes(image,btf_array(type)->type,name,pointer,seen,selected);
  else if (btf_is_ptr(type) && !pointer)
    memberTypes(image,type->type,name,true,seen,selected);
}
struct Footprint { uint64_t start,step,count,width; };
// Follow the pointer graph, including advancing loop PHIs and exit PHIs.
// Every terminal must be the same source argument. Cycles add no authority:
// the unchanged address expression still needs stock caller-context bounds.
static Argument *pointerArgumentRoot(Value *pointer,bool bytesOnly=false) {
  SmallVector<Value *> pending{pointer};
  SmallPtrSet<Value *,16> seen;
  Argument *root=nullptr;
  while (!pending.empty()) {
    Value *value=pending.pop_back_val();
    if (!seen.insert(value).second)continue;
    if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()!=0)
      return nullptr;
    if (auto *argument=dyn_cast<Argument>(value)) {
      if (root && root!=argument)return nullptr;
      root=argument;
    } else if (auto *gep=dyn_cast<GEPOperator>(value)) {
      if (bytesOnly && !gep->getSourceElementType()->isIntegerTy(8))return nullptr;
      pending.push_back(gep->getPointerOperand());
    }
    else if (auto *phi=dyn_cast<PHINode>(value)) {
      for (Value *incoming:phi->incoming_values())pending.push_back(incoming);
    } else if (auto *select=dyn_cast<SelectInst>(value)) {
      pending.push_back(select->getTrueValue()); pending.push_back(select->getFalseValue());
    } else if (auto *cast=dyn_cast<BitCastOperator>(value))
      pending.push_back(cast->getOperand(0));
    else return nullptr; // Loads, calls, erased pointers and mixed objects.
  }
  return root;
}
// Structural agreement for the explicit result buffer, not a same-size cast.
static bool aggregateLayout(const btf *image,unsigned id,Type *value,const DataLayout &layout,
                            bool opaqueUnion=false) {
  auto *type=btf__type_by_id(image,strip(image,id));
  if (!type || !value || !value->isSized() || layout.getTypeAllocSize(value).isScalable() ||
      btf__resolve_size(image,id)!=int64_t(layout.getTypeAllocSize(value).getFixedValue()))return false;
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))
    return value->isIntegerTy(type->size*8);
  if (btf_is_ptr(type))return value->isPointerTy() && value->getPointerAddressSpace()==0;
  // Global storage may contain an untouched union. Agree on its extent only;
  // fields() still refuses every access requiring a union interpretation.
  if (opaqueUnion && btf_is_union(type))return value->isStructTy() || value->isArrayTy();
  if (btf_is_array(type)) {
    auto *array=dyn_cast<ArrayType>(value);
    return array && array->getNumElements()==btf_array(type)->nelems &&
        aggregateLayout(image,btf_array(type)->type,array->getElementType(),layout,opaqueUnion);
  }
  auto *record=dyn_cast<StructType>(value);
  if (!record || !btf_is_struct(type) || record->getNumElements()!=btf_vlen(type))return false;
  auto *offsets=layout.getStructLayout(record);
  for (unsigned i=0;i<btf_vlen(type);++i)
    if (btf_member_bitfield_size(type,i) ||
        btf_member_bit_offset(type,i)!=offsets->getElementOffsetInBits(i) ||
        !aggregateLayout(image,btf_members(type)[i].type,record->getElementType(i),layout,opaqueUnion))return false;
  return true;
}
// Some image encoders omit aggregate-return FUNCs. The source debug return
// record can select a unique complete BTF layout without inventing a function
// prototype. Initially support direct integer fields only; other arguments
// of a missing prototype receive no pointer/write contract.
static unsigned debugResult(const btf *image,Function &function) {
  auto *scope=function.getSubprogram();
  if (!scope || !scope->getType() || !scope->getType()->getTypeArray().size())return 0;
  DIType *description=scope->getType()->getTypeArray()[0];
  while (auto *alias=dyn_cast_or_null<DIDerivedType>(description)) {
    if (alias->getTag()!=dwarf::DW_TAG_typedef && alias->getTag()!=dwarf::DW_TAG_const_type)return 0;
    description=alias->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(description);
  if (!record || record->isForwardDecl() || record->getTag()!=dwarf::DW_TAG_structure_type)return 0;
  SmallVector<DIDerivedType *> members;
  for (DINode *node:record->getElements()) {
    auto *member=dyn_cast<DIDerivedType>(node);
    if (!member || member->getTag()!=dwarf::DW_TAG_member)return 0;
    members.push_back(member);
  }
  unsigned selected=0;
  for (unsigned id=1;id<btf__type_cnt(image);++id) {
    auto *type=btf__type_by_id(image,id);
    if (!btf_is_struct(type) || record->getName()!=btf__name_by_offset(image,type->name_off) ||
        record->getSizeInBits()!=type->size*8 || members.size()!=btf_vlen(type) ||
        !aggregateLayout(image,id,function.getParamStructRetType(0),function.getParent()->getDataLayout()))continue;
    bool same=true;
    for (unsigned i=0;i<members.size();++i) {
      auto member=btf_members(type)[i];
      auto *scalar=btf__type_by_id(image,strip(image,member.type));
      auto *source=members[i]->getBaseType();
      while (auto *alias=dyn_cast_or_null<DIDerivedType>(source))source=alias->getBaseType();
      auto *integer=dyn_cast_or_null<DIBasicType>(source);
      same &= scalar && btf_is_int(scalar) && integer &&
          (integer->getEncoding()==dwarf::DW_ATE_signed || integer->getEncoding()==dwarf::DW_ATE_unsigned) &&
          bool(btf_int_encoding(scalar)&BTF_INT_SIGNED)==(integer->getEncoding()==dwarf::DW_ATE_signed) &&
          members[i]->getName()==btf__name_by_offset(image,member.name_off) &&
          members[i]->getOffsetInBits()==btf_member_bit_offset(type,i) &&
          members[i]->getSizeInBits()==scalar->size*8;
    }
    if (!same)continue;
    if (selected)report_fatal_error("ambiguous source debug aggregate result");
    selected=id;
  }
  return selected;
}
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
// A decoded subword atomic can touch part of one scalar leaf. This does not
// permit partial pointer representations, unions, padding or adjacent fields.
static std::optional<Field> lockedScalarField(const btf *image,unsigned id,
                                             uint64_t offset,uint64_t bytes) {
  auto *type=btf__type_by_id(image,strip(image,id));
  auto size=type?btf__resolve_size(image,id):-1;
  if (!type || size<=0 || offset>=uint64_t(size) || bytes>uint64_t(size)-offset)return {};
  if (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))return Field{"",offset,bytes};
  if (btf_is_array(type)) {
    auto *array=btf_array(type);auto width=btf__resolve_size(image,array->type);
    if (width<=0 || bytes>uint64_t(width)-offset%width)return {};
    auto field=lockedScalarField(image,array->type,offset%width,bytes);if (!field)return {};
    field->name="["+std::to_string(offset/width)+"]"+(field->name.empty()?"":".")+field->name;
    field->offset+=offset/width*width;return field;
  }
  if (!btf_is_struct(type))return {};
  for (unsigned i=0;i<btf_vlen(type);++i) {
    const auto &member=btf_members(type)[i];auto start=btf_member_bit_offset(type,i)/8;
    auto width=btf__resolve_size(image,member.type);
    if (width<=0 || offset<start || offset-start>=uint64_t(width))continue;
    if (btf_member_bitfield_size(type,i) || btf_member_bit_offset(type,i)%8 ||
        bytes>uint64_t(width)-(offset-start))return {};
    auto field=lockedScalarField(image,member.type,offset-start,bytes);if (!field)return {};
    std::string name=btf__name_by_offset(image,member.name_off);
    field->name=name+(field->name.empty() || field->name.front()=='['?"":".")+field->name;
    field->offset+=start;return field;
  }
  return {};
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
  // Matching-image BTF can retain equivalent recursive types from different
  // compilation units. Use libbpf's structural deduplication, not tag equality.
  // Distinct layouts remain distinct and still face the checks below.
  if (image && !libbpf_get_error(image) && btf__dedup(image,nullptr))
    report_fatal_error("cannot deduplicate source BTF");
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> ids;
  if (image && !libbpf_get_error(image))
    for (unsigned id=1;id<btf__type_cnt(image);++id) {
      auto *type=btf__type_by_id(image,id);
      if (btf_is_func(type) || btf_is_var(type) || btf_is_struct(type) || btf_is_typedef(type) ||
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
  std::ofstream bitReport;
  if (!BitsReport.empty()) {
    bitReport.open(BitsReport);
    if (!bitReport)report_fatal_error("cannot write bitfield contract");
    bitReport<<"function\targument\ttype\tfield\tbit_offset\tbit_width\tstorage_offset\tstorage_bytes\n";
  }
  bool projections=false;
  for (Function &function:*module)
    for (Instruction &instruction:instructions(function))
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        Value *value=store->getValueOperand();
        if (value->getType()->isPointerTy() && !isa<Argument>(value) && !isa<ConstantPointerNull>(value))
          projections=true;
      }
  report<<"function\targument\ttype\tfield\toffset\tbytes\tvolatile\tatomic\tstride\tcount\tpointer_clear\tpointer_argument";
  if (projections)report<<"\tpointer_offset";
  report<<'\n';
  auto rowEnd=[&](int64_t offset=-1) {
    if (projections)report<<'\t'<<offset;
    report<<'\n';
  };
  unsigned definitions=0,writes=0,calls=0;
  FunctionAnalysisManager analyses;
  PassBuilder builder;
  builder.registerFunctionAnalyses(analyses);
  std::unique_ptr<ebpfos::BTF> operationImage;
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
    SmallVector<Metadata *,8> globals;
    SmallVector<Metadata *,8> bitfields;
    int id=AuditOnly || OracleABI?-1:unique(BTF_KIND_FUNC,function.getName().str());
    auto *signature=id>0?btf__type_by_id(image,btf__type_by_id(image,id)->type):nullptr;
    unsigned resultArgument=function.arg_size() && function.getArg(0)->hasStructRetAttr()?1:0;
    bool exact=signature && btf_is_func_proto(signature) &&
        btf_vlen(signature)+resultArgument==function.arg_size();
    auto parameters=!exact && !resultArgument && !AuditOnly && !OracleABI?
        source_writes::debugParameters(image,signature,function):std::vector<unsigned>{};
    if (exact && resultArgument &&
        !aggregateLayout(image,signature->type,function.getParamStructRetType(0),module->getDataLayout()))
      report_fatal_error("aggregate result layout differs from source BTF");
    unsigned resultId=exact && resultArgument?signature->type:
        resultArgument && !signature && !AuditOnly && !OracleABI?debugResult(image,function):0;
    auto sourceParameter=[&](unsigned index)->const btf_type * {
      if (exact && index>=resultArgument)return btf__type_by_id(image,
          strip(image,btf_params(signature)[index-resultArgument].type));
      return index<parameters.size()?btf__type_by_id(image,
          strip(image,parameters[index])):nullptr;
    };
    // Read-only pointer arguments still need exact fixture layouts.
    // Their source prototype selects a type; its name grants no permission.
    if (exact || !parameters.empty() || resultId) {
      for (unsigned index=0;index<function.arg_size();++index) {
        auto *argument=function.getArg(index);
        if (!argument->getType()->isPointerTy() || argument->use_empty()) continue;
        auto *pointer=sourceParameter(index);
        if (index>=resultArgument && (!pointer || !btf_is_ptr(pointer))) continue;
        unsigned rootId=index<resultArgument?resultId:pointer->type;
        unsigned target=strip(image,rootId);
        auto *record=btf__type_by_id(image,target);
        if (!record || !btf_is_struct(record)) continue;
        std::string name=btf__name_by_offset(image,record->name_off);
        if (!name.empty()) parameterTypes[name].insert(target);
        for (unsigned alias=rootId;alias!=target;) {
          auto *type=btf__type_by_id(image,alias);
          if (btf_is_typedef(type))
            parameterTypes[btf__name_by_offset(image,type->name_off)].insert(alias);
          alias=type->type;
        }
      }
    }
    for (Instruction &instruction:instructions(function)) {
      // Preserve already-lowered, exact-width locked scalar instructions.
      // Reuse their decoded footprint; unrecognized assembly still refuses.
      if (!AuditOnly && !OracleABI && isa<CallInst>(instruction) && ebpfos::koperationFunction(instruction)) {
        if (!operationImage)operationImage=std::make_unique<ebpfos::BTF>(Image.c_str());
        auto effect=ebpfos::lockedBitsFootprint(instruction,*operationImage);
        auto location=effect?borrow(effect->address,module->getDataLayout()):std::nullopt;
        auto *parameter=location?sourceParameter(location->argument->getArgNo()):nullptr;
        auto field=parameter && btf_is_ptr(parameter)?lockedScalarField(image,parameter->type,
            location->offset,effect->bytes):std::nullopt;
        if (!field || !location || location->argument->getParent()!=&function)
          report_fatal_error(Twine("locked instruction has no exact scalar argument field: effect=")+Twine(bool(effect))+" argument="+Twine(bool(location))+" prototype="+Twine(bool(parameter))+" kind="+Twine(parameter?btf_kind(parameter):0));
        unsigned typeId=strip(image,parameter->type);
        auto *record=btf__type_by_id(image,typeId);
        if (!record || !btf_is_struct(record))
          report_fatal_error("locked instruction needs a typed record argument");
        std::string type=btf__name_by_offset(image,record->name_off);
        if (type.empty())report_fatal_error("locked instruction needs a named source record");
        auto number=[&](uint64_t value){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
        authority.push_back(MDNode::get(context,{number(location->argument->getArgNo()),
            MDString::get(context,type),MDString::get(context,field->name),number(field->offset),
            number(field->bytes),number(0),number(uint64_t(-1))}));
        accessedTypes[type].insert(typeId);
        report<<function.getName().str()<<'\t'<<location->argument->getArgNo()<<'\t'<<type<<'\t'
              <<field->name<<'\t'<<field->offset<<'\t'<<field->bytes<<"\t0\t1\t0\t1\t0\t-1";
        rowEnd();++writes;continue;
      }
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
      auto pointerBorrow=borrow(value,module->getDataLayout());
      auto *pointerArgument=pointerBorrow?pointerBorrow->argument:nullptr;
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
      if (!isa<Argument>(base) && !isa<AllocaInst>(base) && !isa<GlobalVariable>(base))
        if (auto *root=pointerArgumentRoot(destination))base=root;
      auto &evolution=analyses.getResult<ScalarEvolutionAnalysis>(function);
      auto extent=footprint(destination,base,bytes,evolution);
      if (extent && bytes>UINT64_MAX-(extent->start+extent->step*(extent->count-1)))
        report_fatal_error("write extent wraps the address space");
      auto *argument=dyn_cast<Argument>(base);
      auto number=[&](uint64_t value){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),value));};
      // Preserve byte stores reached through one exact source pointer field.
      // This declares the path, not authority over the pointed-to allocation.
      // The actual loaded pointer and every byte access stay stock-checked.
      if (auto *loaded=dyn_cast<LoadInst>(base)) {
        auto cell=borrow(loaded->getPointerOperand(),module->getDataLayout());
        auto *parameter=cell && cell->argument->getParent()==&function?
            sourceParameter(cell->argument->getArgNo()):nullptr;
        unsigned root=parameter && btf_is_ptr(parameter)?strip(image,parameter->type):0;
        auto *record=btf__type_by_id(image,root);
        unsigned pointer=cell && record && btf_is_struct(record)?pointerCell(image,root,cell->offset):0;
        unsigned target=pointer?strip(image,btf__type_by_id(image,pointer)->type):0;
        auto *pointee=btf__type_by_id(image,target);
        auto selected=cell && pointer?fields(image,root,cell->offset,bytes==1?
            module->getDataLayout().getPointerSize(0):0,true):std::nullopt;
        SmallPtrSet<Value *,8> path;
        if (store && value->getType()->isIntegerTy(8) && !atomic &&
            !loaded->isAtomic() && !loaded->isVolatile() &&
            loaded->getType()->isPointerTy() && loaded->getType()->getPointerAddressSpace()==0 &&
            btf__pointer_size(image)==module->getDataLayout().getPointerSize(0) &&
            (!target || (pointee && btf_is_int(pointee) && pointee->size==1)) &&
            selected && selected->size()==1 && selected->front().pointerClear &&
            bytePath(destination,loaded,path)) {
          auto *type=btf__type_by_id(image,root);
          StringRef name=btf__name_by_offset(image,type->name_off);
          const auto &field=selected->front();
          report<<function.getName().str()<<'\t'<<cell->argument->getArgNo()
                <<"\tborrowed-bytes\t"<<field.name<<"\tdynamic\t1\t"<<isVolatile
                <<"\t0\tdynamic\tdynamic\t0\t-1";
          rowEnd();
          instruction.setMetadata("ebpfos.source.write.borrowed",MDNode::get(context,{
              MDString::get(context,function.getName()),number(cell->argument->getArgNo()),
              MDString::get(context,name),MDString::get(context,field.name),number(cell->offset),number(1)}));
          ++writes;
          continue;
        }
      }
      auto recordRange=[&](StringRef type, StringRef name, uint64_t argumentIndex) {
        if (pointerArgument) report_fatal_error("non-scalar write needs a separate contract");
        report<<function.getName().str()<<'\t'<<argumentIndex<<'\t'<<type.str()<<'\t'
              <<name.str()<<'\t'<<extent->start<<'\t'<<bytes<<'\t'<<isVolatile<<'\t'<<atomic<<'\t'
              <<extent->step<<'\t'<<extent->count<<"\t0\t-1";
        rowEnd();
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
      if (auto *global=dyn_cast<GlobalVariable>(base)) {
        int variable=unique(BTF_KIND_VAR,global->getName().str());
        if (variable<=0 || !global->hasInitializer() || global->isConstant() ||
            global->isThreadLocal() || global->isExternallyInitialized() ||
            global->getAddressSpace()!=0 || !extent || extent->count!=1 ||
            pointerArgument || !aggregateLayout(image,btf__type_by_id(image,variable)->type,
                global->getValueType(),module->getDataLayout(),true))
          report_fatal_error("global write has no exact source storage contract");
        auto selected=fields(image,btf__type_by_id(image,variable)->type,
            extent->start,bytes);
        if (!selected || (atomic && selected->size()!=1))
          report_fatal_error("global write is not an exact scalar BTF field");
        for (auto leaf:*selected) {
          std::string name=global->getName().str()+
              (leaf.name.empty() || leaf.name.front()=='['?"":".")+leaf.name;
          report<<function.getName().str()<<"\t-1\tglobal\t"<<name<<'\t'
                <<leaf.offset<<'\t'<<leaf.bytes<<'\t'<<isVolatile<<'\t'<<atomic
                <<"\t0\t1\t0\t-1";
          rowEnd();
          globals.push_back(MDNode::get(context,{ValueAsMetadata::get(global),
              MDString::get(context,leaf.name),number(leaf.offset),number(leaf.bytes)}));
          ++writes;
        }
        continue;
      }
      if (!argument || argument->getParent()!=&function ||
          (!exact && parameters.empty() && !(resultId && argument->getArgNo()==0)))
        report_fatal_error("write has no exact argument/extent contract");
      auto *pointer=sourceParameter(argument->getArgNo());
      bool result=argument->getArgNo()<resultArgument;
      if (!result && (!pointer || !btf_is_ptr(pointer))) report_fatal_error("write argument is not a source pointer");
      unsigned rootId=result?resultId:pointer->type;
      unsigned typeId=strip(image,rootId);
      auto *sourceType=btf__type_by_id(image,typeId);
      // A source void* byte stream has no BTF object layout. Declare only
      // existing non-atomic i8 stores reached through byte GEPs/PHIs from
      // that same formal pointer. No erased addresses, loaded pointers,
      // record projections, larger stores or pointer representations.
      // The stock verifier must still prove actual caller storage/bounds.
      bool rawByte=typeId==0 && value && value->getType()->isIntegerTy(8) &&
          !atomic && pointerArgumentRoot(destination,true)==argument;
      if (!extent) {
        // Source-dependent integer-buffer accesses retain their exact SSA
        // address and width. This is a declaration, never an allocation or
        // permission: the stock verifier must prove the actual caller bounds.
        auto *offset=evolution.getMinusSCEV(evolution.getSCEV(destination),evolution.getSCEV(base));
        if ((!rawByte && (!sourceType || !btf_is_int(sourceType))) || isa<SCEVConstant>(offset) ||
            argument->getType()->getPointerAddressSpace()!=0)
          report_fatal_error("write has no exact argument/extent contract");
        if (value && value->getType()->isPointerTy())
          report_fatal_error("non-scalar write needs a separate contract");
        report<<function.getName().str()<<'\t'<<argument->getArgNo()
              <<"\tsymbolic-bytes\tbuffer\tdynamic\t"<<bytes<<'\t'<<isVolatile<<'\t'<<atomic
              <<"\tdynamic\tdynamic\t0\t-1";
        rowEnd();
        instruction.setMetadata("ebpfos.source.write.symbolic",MDNode::get(context,{
            number(argument->getArgNo()),number(rawByte?8:sourceType->size*8),number(bytes)}));
        ++writes;
        continue;
      }
      // An integer-element buffer has no enclosing record layout. Express
      // every footprint in bytes, including copies spanning several elements.
      // The caller must prove its actual allocation, alignment and lifetime.
      if (rawByte || (sourceType && btf_is_int(sourceType))) {
        recordRange("bytes","buffer",argument->getArgNo());
        continue;
      }
      if (extent->count!=1) report_fatal_error("write is not an exact scalar BTF field");
      bool pointerLayout=!atomic &&
          module->getDataLayout().getPointerSize(0)==8 && btf__pointer_size(image)==8 &&
          !module->getDataLayout().isNonIntegralAddressSpace(0);
      std::set<unsigned> pointees;
      if (pointerLayout && pointerArgument) {
        auto *source=sourceParameter(pointerArgument->getArgNo());
        if (source && btf_is_ptr(source)) {
          if (value==pointerArgument)pointees.insert(strip(image,source->type));
          else subobjects(image,source->type,pointerBorrow->offset,pointees);
        }
      }
      auto selected=fields(image,typeId,extent->start,bytes,pointerLayout && zero,pointees,!atomic && zero);
      if (!selected && store && !pointerArgument) {
        auto bits=source_writes::maskedBitFields(image,typeId,extent->start,*store);
        if (bits && sourceType && *btf__name_by_offset(image,sourceType->name_off)) {
          std::string type=btf__name_by_offset(image,sourceType->name_off);
          accessedTypes[type].insert(typeId);
          for (auto field:*bits) {
            report<<function.getName().str()<<'\t'<<argument->getArgNo()<<"\tbitfield\t"
                  <<type<<'.'<<field.name<<'\t'<<extent->start<<'\t'<<bytes<<"\t0\t0\t0\t1\t0\t-1";
            rowEnd();
            if (bitReport.is_open())bitReport<<function.getName().str()<<'\t'<<argument->getArgNo()
                <<'\t'<<type<<'\t'<<field.name<<'\t'<<field.offset<<'\t'<<field.width
                <<'\t'<<extent->start<<'\t'<<bytes<<'\n';
            bitfields.push_back(MDNode::get(context,{number(argument->getArgNo()),MDString::get(context,type),
                MDString::get(context,field.name),number(field.offset),number(field.width),
                number(extent->start),number(bytes)}));
            ++writes;
          }
          continue;
        }
      }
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
        for (unsigned id=rootId;id!=typeId;) {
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
              <<(leaf.pointerArgument?int(pointerArgument->getArgNo()):-1);
        rowEnd(leaf.pointerArgument?int64_t(pointerBorrow->offset):-1);
        SmallVector<Metadata *,8> description={number(argument->getArgNo()),MDString::get(context,typeName),
            MDString::get(context,leaf.name),number(leaf.offset),number(leaf.bytes),number(leaf.pointerClear),
            number(leaf.pointerArgument?pointerArgument->getArgNo():uint64_t(-1))};
        if (leaf.pointerArgument && value!=pointerArgument)description.push_back(number(pointerBorrow->offset));
        authority.push_back(MDNode::get(context,description));
        ++writes;
      }
    }
    if (!AuditOnly && !OracleABI) {
      function.setMetadata("ebpfos.source.write.fields",MDNode::get(context,authority));
      function.setMetadata("ebpfos.source.write.ranges",MDNode::get(context,ranges));
      function.setMetadata("ebpfos.source.write.globals",MDNode::get(context,globals));
      function.setMetadata("ebpfos.source.write.bitfields",bitfields.empty()?nullptr:MDNode::get(context,bitfields));
    }
    if (!AuditOnly) explicitAggregateReturn(function);
  }
  if (!Header.empty()) {
    FILE *header=fopen(Header.c_str(),"w");
    if (!header) report_fatal_error("cannot create fixture header");
    e2::CDeclarationPrinter printing{header};
    auto *printer=btf_dump__new(image,e2::CDeclarationPrinter::print,&printing,nullptr);
    if (!printer || libbpf_get_error(printer)) report_fatal_error("cannot dump BTF types");
    fputs("/* Test fixtures: exact source BTF, no native object imports. */\n#pragma once\n",header);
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
          std::set<unsigned> children;
          std::set<std::pair<unsigned,bool>> seen;
          for (const auto &entry:parameterTypes)
            for (unsigned root:entry.second)memberTypes(image,root,name,false,seen,children);
          if (children.size()>1)report_fatal_error(Twine("conflicting source member BTF layouts: ")+name);
          if (!children.empty())id=*children.begin();
          else {
            id=unique(BTF_KIND_STRUCT,name);
            if (id<=0) id=unique(BTF_KIND_TYPEDEF,name);
            if (id<=0) id=unique(BTF_KIND_ENUM,name);
            if (id<=0) id=unique(BTF_KIND_ENUM64,name);
          }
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
    for (const auto &name:HeaderGlobals) {
      int id=unique(BTF_KIND_VAR,name);
      auto *global=module->getGlobalVariable(name,true);
      auto *type=id>0?btf__type_by_id(image,id):nullptr;
      if (!global || !global->hasInitializer() || !type ||
          !aggregateLayout(image,type->type,global->getValueType(),module->getDataLayout(),true) ||
          btf_dump__dump_type(printer,type->type))report_fatal_error("missing fixture global layout");
      btf_dump_emit_type_decl_opts options{};
      options.sz=sizeof(options);options.field_name=name.c_str();
      fputs("extern ",header);
      if (btf_dump__emit_type_decl(printer,type->type,&options))
        report_fatal_error("cannot declare fixture global layout");
      fprintf(header,";\nenum { SOURCE_SIZE_GLOBAL_%s = %llu };\n",name.c_str(),
          (unsigned long long)btf__resolve_size(image,type->type));
    }
    e2::retainNamedEnumTypes(image,printer,printing,Header);
    e2::retainSourceCLayouts(image,printer,printing,Header,*module);
    btf_dump__free(printer); fclose(header);
  }
  if (image && !libbpf_get_error(image)) btf__free(image);
  if (verifyModule(*module,&errs())) return 1;
  std::error_code error; raw_fd_ostream output(Output,error,sys::fs::OF_None);
  if (error) return 1;
  WriteBitcodeToFile(*module,output);
  outs()<<"WRITE_CLOSURE definitions="<<definitions<<" fields="<<writes<<" calls="<<calls<<'\n';
}

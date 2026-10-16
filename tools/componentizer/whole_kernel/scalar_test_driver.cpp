// SPDX-License-Identifier: GPL-2.0-only
// Signature-based differential driver. Source bodies and storage are cloned;
// the driver supplies scalar values, unobserved pointers or source-described
// storage for constant-offset integer and pointer-field reads, and records results.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "../idioms/numeric_address_uses.h"
#include "../idioms/integer_result_abi.h"
#include "../linker_data_aliases.h"
#include <optional>
#include <tuple>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Out("out", cl::Required);
static cl::opt<std::string> Entry("entry", cl::Required);
static cl::opt<std::string> LinkerMap("linker-map", cl::init(""));
static cl::opt<bool> Native("native", cl::init(false));
static cl::opt<bool> ExportOnly("export-only", cl::init(false));
static cl::opt<bool> MemoryInput("memory-input", cl::init(false));
static cl::list<std::string> ScalarArgumentMasks("scalar-argument-mask",
    cl::desc("diagnostic input domain: zero-based scalar argument=unsigned mask"));
static cl::list<std::string> ScalarGlobalWords("scalar-global-word",
    cl::desc("diagnostic state input: mutable integer global=zero-based input word"));

struct MemoryRead { int64_t offset; IntegerType *type; Align alignment; };
struct MemoryPointer { int64_t offset; unsigned target; };
struct MemoryObject {
  DIType *type; uint64_t bytes; Align alignment;
  int64_t first, last; uint64_t prefix;
  SmallVector<MemoryRead,4> reads;SmallVector<MemoryPointer,2> pointers;
};
struct MemoryDescription { SmallVector<MemoryObject,4> objects; };

// Generate owned storage from the source description without borrowing kernel
// storage or replacing the body. This diagnostic supports fixed field
// reads and fixed pointer fields, including constant enclosing-record views;
// dynamic addresses and writes need other inputs.
static std::optional<MemoryDescription> memoryDescription(Argument &argument) {
  auto &layout=argument.getParent()->getParent()->getDataLayout();
  auto *scope=argument.getParent()->getSubprogram();
  if (!scope || !scope->getType())return std::nullopt;
  auto signature=scope->getType()->getTypeArray();
  if (signature.size()!=argument.getParent()->arg_size()+1)return std::nullopt;
  auto unqualified=[](DIType *type) {
    while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      auto tag=derived->getTag();
      if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      type=derived->getBaseType();
    }
    return type;
  };
  auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(
      dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1])));
  if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type)return std::nullopt;
  auto *pointee=unqualified(pointer->getBaseType());
  if (!pointee || !pointee->getSizeInBits() || pointee->getSizeInBits()%8)return std::nullopt;
  auto object=[](DIType *type) {
    return MemoryObject{type,type->getSizeInBits()/8,
        Align(std::max<uint64_t>(8,type->getAlignInBits()/8)),
        0,int64_t(type->getSizeInBits()/8),0,{}, {}};
  };
  MemoryDescription result{{object(pointee)}};
  SmallVector<std::tuple<Value *,int64_t,unsigned>,8> pending{{&argument,0,0}};
  DenseMap<Value *,std::pair<int64_t,unsigned>> seen;
  bool integerRead=false;
  auto includeSpan=[&](unsigned node,int64_t offset,uint64_t bytes) {
    if(bytes>INT64_MAX)return false;
    int64_t end;
    if(__builtin_add_overflow(offset,int64_t(bytes),&end))return false;
    auto &storage=result.objects[node];
    storage.first=std::min(storage.first,offset);storage.last=std::max(storage.last,end);
    return true;
  };
  while (!pending.empty()) {
    auto [value,offset,node]=pending.pop_back_val();
    auto [found,inserted]=seen.try_emplace(value,std::make_pair(offset,node));
    if (!inserted) {if(found->second!=std::make_pair(offset,node))return std::nullopt;continue;}
    if (!includeSpan(node,offset,0))return std::nullopt;
    for (User *user:value->users()) {
      if (isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
      if (auto *load=dyn_cast<LoadInst>(user)) {
        auto *type=dyn_cast<IntegerType>(load->getType());
        auto &storage=result.objects[node];
        if (load->getPointerOperand()!=value || load->isAtomic())return std::nullopt;
        if (load->getType()->isPointerTy()) {
          if(offset<0 || uint64_t(offset)>storage.bytes ||
             layout.getTypeStoreSize(load->getType()).getFixedValue()>storage.bytes-uint64_t(offset))return std::nullopt;
          // A source pointer field used only as a boxed number needs its
          // representation initialized, not a fabricated pointee. Both the
          // native and BPF drivers store the same input word in this field.
          bool numeric=!load->use_empty();
          for(User *use:load->users()) {
            if(isa<DbgVariableIntrinsic>(use))continue;
            auto *cast=dyn_cast<PtrToIntInst>(use);
            numeric &= cast && ebpfos::numericAddressUses(*cast);
          }
          if(numeric && load->getType()->getPointerAddressSpace()==0 &&
              layout.getPointerSizeInBits(0)==64) {
            storage.alignment=std::max(storage.alignment,load->getAlign());
            storage.reads.push_back({offset,Type::getInt64Ty(argument.getContext()),load->getAlign()});
            integerRead=true;continue;
          }
          auto *record=dyn_cast<DICompositeType>(storage.type);DIType *target=nullptr;
          if(!record || load->getType()->getPointerAddressSpace()!=0)return std::nullopt;
          for(DINode *element:record->getElements()) {
            auto *member=dyn_cast<DIDerivedType>(element);
            if(!member || member->getTag()!=dwarf::DW_TAG_member || member->getOffsetInBits()!=uint64_t(offset)*8)continue;
            auto *field=dyn_cast_or_null<DIDerivedType>(unqualified(member->getBaseType()));
            if(!field || field->getTag()!=dwarf::DW_TAG_pointer_type)continue;
            auto *next=unqualified(field->getBaseType());
            if(target && target!=next)return std::nullopt;
            target=next;
          }
          if(!target || !target->getSizeInBits() || target->getSizeInBits()%8)return std::nullopt;
          unsigned child=result.objects.size();bool present=false;
          for(auto link:storage.pointers)if(link.offset==offset){child=link.target;present=true;break;}
          if(!present) {
            storage.pointers.push_back({offset,child});result.objects.push_back(object(target));
          }
          pending.push_back({load,0,child});continue;
        }
        if(!type || type->getBitWidth()>64)return std::nullopt;
        if(!includeSpan(node,offset,layout.getTypeStoreSize(type).getFixedValue()))return std::nullopt;
        storage.alignment=std::max(storage.alignment,load->getAlign());
        storage.reads.push_back({offset,type,load->getAlign()});integerRead=true;continue;
      }
      if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        APInt next(layout.getPointerSizeInBits(0),offset,true);
        if (gep->getPointerOperand()!=value || !gep->accumulateConstantOffset(layout,next))return std::nullopt;
        // Retain the whole aggregate needed by an inbounds source view, not
        // just the bytes eventually loaded through it.
        if (gep->getSourceElementType()->isAggregateType() &&
            !includeSpan(node,offset,layout.getTypeAllocSize(gep->getSourceElementType()).getFixedValue()))return std::nullopt;
        pending.push_back({gep,next.getSExtValue(),node});continue;
      }
      if (auto *select=dyn_cast<SelectInst>(user)) {
        // Owned source inputs are non-NULL. Follow only an explicit NULL
        // guard on this formal; arbitrary pointer selections remain unsupported.
        auto *compare=dyn_cast<ICmpInst>(select->getCondition());
        if(!compare || !compare->isEquality())return std::nullopt;
        bool guarded=(compare->getOperand(0)==&argument && isa<ConstantPointerNull>(compare->getOperand(1))) ||
                     (compare->getOperand(1)==&argument && isa<ConstantPointerNull>(compare->getOperand(0)));
        unsigned nonnull=compare->getPredicate()==ICmpInst::ICMP_EQ ? 2 : 1;
        if(!guarded || select->getOperand(nonnull)!=value ||
           !isa<ConstantPointerNull>(select->getOperand(3-nonnull)))return std::nullopt;
        pending.push_back({select,offset,node});continue;
      }
      if (auto *cast=dyn_cast<BitCastInst>(user)) {
        if (!cast->getType()->isPointerTy())return std::nullopt;
        pending.push_back({cast,offset,node});continue;
      }
      return std::nullopt;
    }
  }
  if (!integerRead)return std::nullopt;
  for(auto &storage:result.objects) {
    if(storage.first==INT64_MIN)return std::nullopt;
    storage.prefix=alignTo(uint64_t(-storage.first),
        std::max<uint64_t>(8,storage.type->getAlignInBits()/8));
    if(storage.prefix>INT64_MAX || uint64_t(storage.last)>UINT64_MAX-storage.prefix)return std::nullopt;
    storage.bytes=storage.prefix+uint64_t(storage.last);
    for(auto read:storage.reads)
      if(commonAlignment(storage.alignment,storage.prefix+read.offset)<read.alignment)return std::nullopt;
  }
  return result;
}

class References : public ValueMaterializer {
  Module &unit;
public:
  SmallVector<std::pair<GlobalVariable *, GlobalVariable *>, 8> globals;
  explicit References(Module &m) : unit(m) {}
  Value *materialize(Value *value) override {
    if (auto *f = dyn_cast<Function>(value)) {
      auto *copy = Function::Create(f->getFunctionType(), f->getLinkage(),
          f->getAddressSpace(), f->getName(), &unit);
      copy->copyAttributesFrom(f); copy->setCallingConv(f->getCallingConv());
      copy->setComdat(nullptr); return copy;
    }
    if (auto *g = dyn_cast<GlobalVariable>(value)) {
      auto *copy = new GlobalVariable(unit, g->getValueType(), g->isConstant(),
          g->isDeclaration() ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage,
          nullptr, g->getName(), nullptr, g->getThreadLocalMode(), g->getAddressSpace());
      copy->copyAttributesFrom(g); copy->setComdat(nullptr);
      copy->setLinkage(g->isDeclaration() ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage);
      if (g->hasInitializer()) globals.emplace_back(g, copy);
      return copy;
    }
    return nullptr;
  }
};

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext c; SMDiagnostic diagnostic;
  auto source = parseIRFile(Input, diagnostic, c);
  if (!source) { diagnostic.print(argv[0], errs()); return 1; }
  ebpfos::resolveLinkerDataAliases(*source, LinkerMap);
  auto *original = source->getFunction(Entry);
  if (ExportOnly) {
    // Compiler controls already contain their C test driver. Export the
    // selected real body as WK does, retaining every body and call unchanged.
    if (!original || original->isDeclaration())return 2;
    original->setLinkage(GlobalValue::ExternalLinkage);
    original->setVisibility(GlobalValue::DefaultVisibility);original->setComdat(nullptr);
    if (verifyModule(*source,&errs()))return 1;
    std::error_code ec;raw_fd_ostream output(Out,ec);if(ec)return 1;
    WriteBitcodeToFile(*source,output);return 0;
  }
  if (!original || original->isDeclaration() || original->isVarArg() ||
      original->arg_size() > 5) return 2;
  auto sretBytes = ebpfos::integerSRetBytes(*original);
  auto resultBytes = sretBytes ? sretBytes : ebpfos::integerResultBytes(*original);
  if (resultBytes ? *resultBytes > 40 :
      (!original->getReturnType()->isIntegerTy() ||
       original->getReturnType()->getIntegerBitWidth() > 64)) return 2;
  DenseMap<unsigned,MemoryDescription> memory;
  for (Argument &arg : original->args()) {
    if (sretBytes && !arg.getArgNo()) continue;
    // The request word is cast to the exact source integer width below.
    if (arg.getType()->isIntegerTy() &&
        arg.getType()->getIntegerBitWidth() <= 64) continue;
    // An ignored pointer needs no fixture pointee. Test NULL and an aligned
    // caller frame, without fabricating data for an observed source argument.
    if (!arg.getType()->isPointerTy() || arg.getType()->getPointerAddressSpace()!=0 ||
        arg.hasNonNullAttr() || arg.getDereferenceableBytes() ||
        arg.getDereferenceableOrNullBytes() || arg.hasByValAttr()) return 2;
    if (MemoryInput) {
      auto description=memoryDescription(arg);
      if (!description) {errs()<<"memory test requires complete source storage and constant field reads\n";return 2;}
      memory.try_emplace(arg.getArgNo(),std::move(*description));continue;
    }
    for (User *user : arg.users()) if (!isa<DbgVariableIntrinsic>(user)) return 2;
  }
  // This reusable scalar test does not supply a stand-in for another body.
  // Non-leaves need their actual compiled component, not a test replacement.
  for (Instruction &i : instructions(original)) if (auto *call = dyn_cast<CallBase>(&i)) {
    // Native source instructions stay in the separate oracle. The BPF input
    // must already contain their compiler lowering before this leaf check.
    if (Native && call->isInlineAsm()) continue;
    // The compiler's empty memory-clobber barrier remains an ordering
    // constraint in the source body and emits no machine operation.
    if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand()); assembly &&
        assembly->getAsmString().empty() && assembly->hasSideEffects() &&
        assembly->getConstraintString() == "~{memory}" && call->arg_empty() &&
        call->getType()->isVoidTy()) continue;
    auto *f = call->getCalledFunction();
    if (!f || !f->isIntrinsic()) { errs() << "scalar test requires a complete leaf body\n"; return 2; }
  }
  if (auto *units = source->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands()) if (auto *cu = dyn_cast<DICompileUnit>(node)) {
      cu->replaceEnumTypes(nullptr); cu->replaceRetainedTypes(nullptr);
      cu->replaceGlobalVariables(nullptr); cu->replaceImportedEntities(nullptr);
      cu->replaceMacros(nullptr);
    }
  auto unit = std::make_unique<Module>(source->getModuleIdentifier(), c);
  unit->setDataLayout(source->getDataLayout()); unit->setTargetTriple(source->getTargetTriple());
  unit->setSourceFileName(source->getSourceFileName());
  if (auto *flags = source->getModuleFlagsMetadata())
    for (MDNode *node : flags->operands()) unit->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
  References references(*unit); ValueToValueMapTy mapping;
  auto *root = cast<Function>(references.materialize(original)); mapping[original] = root;
  auto dest = root->arg_begin();
  for (Argument &arg : original->args()) { mapping[&arg] = &*dest++; }
  SmallVector<ReturnInst *, 8> returns;
  CloneFunctionInto(root, original, mapping, CloneFunctionChangeType::DifferentModule,
      returns, "", nullptr, nullptr, &references);
  for (size_t n = 0; n < references.globals.size(); ++n) {
    auto [from, to] = references.globals[n];
    to->setInitializer(cast<Constant>(MapValue(from->getInitializer(), mapping, RF_None, nullptr, &references)));
    SmallVector<MDNode *, 2> debug; from->getMetadata(LLVMContext::MD_dbg, debug);
    for (MDNode *node : debug) to->addMetadata(LLVMContext::MD_dbg,
        *MapMetadata(node, mapping, RF_None, nullptr, &references));
  }
  root->setLinkage(GlobalValue::ExternalLinkage);
  root->removeFnAttr(Attribute::AlwaysInline); root->addFnAttr(Attribute::NoInline);
  // Native instrumentation is outside the source algorithm in both arms.
  for (StringRef name : {"fentry-call", "fentry-record", "patchable-function-entry",
                        "patchable-function-prefix"}) root->removeFnAttr(name);
  auto *entry = Function::Create(FunctionType::get(Type::getInt32Ty(c),
      {PointerType::get(c, 0)}, false), GlobalValue::ExternalLinkage, "__v_scalar_driver", *unit);
  if (!Native) entry->setSection("syscall");
  entry->addFnAttr(Attribute::NoInline); entry->addFnAttr(Attribute::OptimizeNone);
  IRBuilder<> b(BasicBlock::Create(c, "entry", entry));
  auto *storage = ArrayType::get(b.getInt64Ty(), 6);
  SmallPtrSet<GlobalVariable *, 4> initializedGlobals;
  for (const std::string &description : ScalarGlobalWords) {
    auto [name, wordText] = StringRef(description).split('=');
    unsigned index;
    auto *global = unit->getGlobalVariable(name, true);
    // A singleton wrapper has the same scalar storage at offset zero.
    Type *leaf = global ? global->getValueType() : nullptr;
    while (auto *record = dyn_cast_or_null<StructType>(leaf)) {
      if (record->isOpaque() || record->getNumElements()!=1) break;
      auto *child=record->getElementType(0);
      auto &layout=unit->getDataLayout();
      if (layout.getStructLayout(record)->getElementOffset(0)!=0 ||
          layout.getTypeAllocSize(record)!=layout.getTypeAllocSize(child)) break;
      leaf=child;
    }
    auto *integer = dyn_cast_or_null<IntegerType>(leaf);
    if (wordText.getAsInteger(10, index) || index >= 5 || !integer ||
        integer->getBitWidth() > 64 || integer->getBitWidth() < 8 ||
        !isPowerOf2_32(integer->getBitWidth()) || !global->hasInitializer() ||
        global->isConstant() || global->isThreadLocal() || global->getAddressSpace() ||
        global->getSection().contains("percpu") || !initializedGlobals.insert(global).second) {
      errs() << "invalid scalar global word: " << description << '\n'; return 1;
    }
    auto *slot = b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, index);
    auto *word = b.CreateAlignedLoad(b.getInt64Ty(), slot, Align(8));
    b.CreateAlignedStore(b.CreateZExtOrTrunc(word, integer), global,
        global->getAlign().valueOrOne());
  }
  SmallVector<Value *, 5> args;
  DenseMap<unsigned, uint64_t> scalarMasks;
  for (const std::string &description : ScalarArgumentMasks) {
    auto [indexText, maskText] = StringRef(description).split('=');
    unsigned index; uint64_t mask;
    if (indexText.getAsInteger(10, index) || maskText.getAsInteger(0, mask) ||
        index >= root->arg_size() || !root->getArg(index)->getType()->isIntegerTy() ||
        !scalarMasks.try_emplace(index, mask).second) {
      errs() << "invalid scalar argument mask: " << description << '\n'; return 1;
    }
  }
  AllocaInst *resultStorage = nullptr;
  if (resultBytes) {
    auto *type = sretBytes ? root->getArg(0)->getParamStructRetType() : root->getReturnType();
    resultStorage = b.CreateAlloca(type, nullptr, "integer.result.storage");
    resultStorage->setAlignment(unit->getDataLayout().getABITypeAlign(type));
    b.CreateMemSet(resultStorage, b.getInt8(0), *resultBytes, resultStorage->getAlign());
  }
  for (Argument &arg : root->args()) {
    if (sretBytes && !arg.getArgNo()) { args.push_back(resultStorage); continue; }
    unsigned inputIndex = arg.getArgNo() - (sretBytes ? 1 : 0);
    auto *slot = b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, inputIndex);
    auto *word = b.CreateAlignedLoad(b.getInt64Ty(), slot, Align(8));
    Value *scalar = word;
    if (auto mask = scalarMasks.find(arg.getArgNo()); mask != scalarMasks.end())
      scalar = b.CreateAnd(word, b.getInt64(mask->second));
    auto found=memory.find(arg.getArgNo());
    if (found!=memory.end()) {
      SmallVector<GlobalVariable *,4> buffers;SmallVector<Value *,4> roots;
      for(auto &object:found->second.objects) {
        auto *bytes=ArrayType::get(b.getInt8Ty(),object.bytes);
        auto *data=new GlobalVariable(*unit,bytes,false,GlobalValue::InternalLinkage,
            ConstantAggregateZero::get(bytes),"__v_memory_input"+std::to_string(arg.getArgNo()));
        data->setAlignment(object.alignment);buffers.push_back(data);
        roots.push_back(b.CreateConstInBoundsGEP2_64(bytes,data,0,object.prefix));
      }
      auto *inputSlot=b.CreateConstInBoundsGEP2_32(storage,entry->getArg(0),0,
          (arg.getArgNo()+1)%5);
      auto *inputWord=b.CreateAlignedLoad(b.getInt64Ty(),inputSlot,Align(8));
      for(unsigned node=0;node<buffers.size();++node) {
        auto &object=found->second.objects[node];auto *data=buffers[node];auto *bytes=data->getValueType();
        for(auto read:object.reads) {
          auto *address=b.CreateInBoundsGEP(bytes,data,{b.getInt64(0),b.getInt64(object.prefix+read.offset)});
          b.CreateAlignedStore(b.CreateZExtOrTrunc(inputWord,read.type),address,
              commonAlignment(object.alignment,object.prefix+read.offset));
        }
        for(auto link:object.pointers) {
          auto *address=b.CreateInBoundsGEP(bytes,data,{b.getInt64(0),b.getInt64(object.prefix+link.offset)});
          b.CreateAlignedStore(roots[link.target],address,commonAlignment(object.alignment,object.prefix+link.offset));
        }
        errs()<<"MEMORY_INPUT arg="<<arg.getArgNo()<<" node="<<node<<" bytes="<<object.bytes
              <<" prefix="<<object.prefix<<" integer_reads="<<object.reads.size()<<" pointer_fields="<<object.pointers.size()<<'\n';
      }
      args.push_back(roots[0]);
    } else if (arg.getType()->isPointerTy())
      args.push_back(b.CreateSelect(b.CreateICmpEQ(b.CreateAnd(word,b.getInt64(1)),b.getInt64(0)),
          ConstantPointerNull::get(cast<PointerType>(arg.getType())),entry->getArg(0)));
    else args.push_back(b.CreateZExtOrTrunc(scalar, arg.getType()));
  }
  auto *call = b.CreateCall(root, args); call->setCallingConv(root->getCallingConv());
  Value *result;
  if (resultBytes) {
    SmallVector<AttributeSet, 5> attributes;
    for (unsigned i = 0; i < root->arg_size(); ++i)
      attributes.push_back(root->getAttributes().getParamAttrs(i));
    call->setAttributes(AttributeList::get(c, {}, {}, attributes));
    if (!sretBytes) {
      // Store each physical integer lane, rather than the aggregate: an
      // aggregate store may overwrite initialized padding with undef bytes.
      // This is observation code only; keep the original return and body.
      SmallVector<unsigned, 8> path;
      auto observe = [&](auto &&self, Type *type, uint64_t offset) -> void {
        if (type->isIntegerTy()) {
          auto *address = b.CreateConstGEP1_64(b.getInt8Ty(), resultStorage, offset);
          auto *lane = b.CreateExtractValue(call, path);
          auto *bytes = IntegerType::get(c, alignTo(type->getIntegerBitWidth(), 8));
          b.CreateAlignedStore(b.CreateZExtOrTrunc(lane, bytes), address, Align(1));
        } else if (auto *array = dyn_cast<ArrayType>(type)) {
          uint64_t stride = unit->getDataLayout().getTypeAllocSize(array->getElementType()).getFixedValue();
          for (unsigned i = 0; i < array->getNumElements(); ++i) {
            path.push_back(i); self(self, array->getElementType(), offset + i * stride); path.pop_back();
          }
        } else {
          auto *record = cast<StructType>(type);
          const auto *layout = unit->getDataLayout().getStructLayout(record);
          for (unsigned i = 0; i < record->getNumElements(); ++i) {
            path.push_back(i); self(self, record->getElementType(i), offset + layout->getElementOffset(i)); path.pop_back();
          }
        }
      };
      observe(observe, root->getReturnType(), 0);
    }
    // Observe every returned byte. Caller-initialized padding is diagnostic
    // storage, not a claim about unspecified native padding bytes.
    for (unsigned offset = 0; offset < *resultBytes; offset += 8) {
      Value *word = b.getInt64(0);
      for (unsigned byte = 0; byte < 8 && offset + byte < *resultBytes; ++byte) {
        auto *address = b.CreateConstGEP1_64(b.getInt8Ty(), resultStorage, offset + byte);
        auto *value = b.CreateAlignedLoad(b.getInt8Ty(), address, Align(1));
        word = b.CreateOr(word, b.CreateShl(b.CreateZExt(value, b.getInt64Ty()), byte * 8));
      }
      b.CreateAlignedStore(word,
          b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, offset / 8), Align(8));
    }
    result = b.getInt64(*resultBytes);
  } else result = b.CreateZExtOrTrunc(call, b.getInt64Ty());
  b.CreateAlignedStore(result, b.CreateConstInBoundsGEP2_32(storage, entry->getArg(0), 0, 5), Align(8));
  b.CreateRet(b.getInt32(0));
  DIBuilder debug(*unit, true);
  auto *file = debug.createFile("scalar-differential-driver", ".");
  auto *cu = debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM scalar differential test", true, "", 0);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({
      debug.createBasicType("int", 32, dwarf::DW_ATE_signed), debug.createPointerType(nullptr, 64)}));
  auto *scope = debug.createFunction(file, entry->getName(), entry->getName(), file, 1,
      signature, 1, DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  scope->replaceUnit(cu); entry->setSubprogram(scope);
  debug.createParameterVariable(scope, "ctx", 1, file, 1, cast<DIType>(signature->getTypeArray()[1]), true);
  for (Instruction &i : entry->getEntryBlock()) i.setDebugLoc(DILocation::get(c, 1, 0, scope));
  debug.finalize();
  if (!Native) {
    auto *license = new GlobalVariable(*unit, ArrayType::get(b.getInt8Ty(), 4), true,
        GlobalValue::ExternalLinkage, ConstantDataArray::getString(c, "GPL"), "__v_license");
    license->setSection("license");
  }
  // A source leaf and its globals can originate in different compile units.
  // Cloning their debug scopes does not register each CU in named metadata.
  // Retain every referenced source unit before LLVM checks the result.
  DebugInfoFinder sourceDebug;
  sourceDebug.processModule(*unit);
  auto *compileUnits=unit->getOrInsertNamedMetadata("llvm.dbg.cu");
  SmallPtrSet<MDNode *,8> registered;
  for(auto *cu:compileUnits->operands())registered.insert(cu);
  for(auto *cu:sourceDebug.compile_units())
    if(registered.insert(cu).second)compileUnits->addOperand(cu);
  if (verifyModule(*unit, &errs())) return 1;
  std::error_code ec; raw_fd_ostream output(Out, ec);
  if (ec) return 1;
  WriteBitcodeToFile(*unit, output); return 0;
}

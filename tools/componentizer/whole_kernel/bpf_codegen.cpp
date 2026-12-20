// SPDX-License-Identifier: GPL-2.0-only
#include "bpf_spill_layout.h"
#include "fixed_arity_calls.h"
#include "../idioms/image_nonnull_contracts.h"
#include "../idioms/pointer_predicates.h"
#include "../debug_linkage.h"
#include "llvm/IR/IntrinsicsBPF.h"
#include "llvm/IR/InlineAsm.h"
#include <map>
#include <set>
#include "native_sequence_inputs.h"
#include "source_native_storage.h"
#include "native_scalar_results.h"
#include "native_context_alignment.h"
#include "../plan/koperation_emitter.h"
#include "../plan/koperation_rebind.h"
#include "../idioms/koperation_descriptors.h"
#include "../sections/native_sections.h"
#include "../component_link/cpu_coordinates.h"
#include "owned_types.h"
#include "field_ranges.h"
#include "readonly_results.h"
#include "null_results.h"
#include "typed_readonly_results.h"
#include "record_readonly_results.h"
#include "global_writes.h"
#include "../idioms/constant_copy_bytes.h"
#include "../idioms/constant_pointer_arguments.h"
#include "../idioms/finite_effect_loops.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/CodeGen/MachineModuleInfo.h"
#include "llvm/CodeGen/Passes.h"
#include "llvm/CodeGen/LinkAllCodegenComponents.h"
#include "llvm/CodeGen/TargetPassConfig.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/InitializePasses.h"
#include "llvm/IR/DiagnosticInfo.h"
#include "llvm/IR/DiagnosticPrinter.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/Support/JSON.h"
#include <optional>

namespace ebpfos {
static bool hasConstantBase(llvm::Value *pointer) {
  using namespace llvm;
  SmallVector<const Value *, 4> bases;
  getUnderlyingObjects(pointer, bases);
  return llvm::any_of(bases, [](const Value *base) {
    auto *global = dyn_cast<GlobalVariable>(base);
    return global && global->isConstant();
  });
}

static bool hasByteStep(llvm::PHINode &phi, llvm::BasicBlock *latch) {
  using namespace llvm;
  auto *step = dyn_cast<GetElementPtrInst>(phi.getIncomingValueForBlock(latch));
  return step && step->getParent() == latch && step->getPointerOperand() == &phi &&
         step->getSourceElementType()->isIntegerTy(8) &&
         step->getNumIndices() == 1 &&
         PatternMatch::match(step->getOperand(1), PatternMatch::m_One());
}

// Two strings advance together until a mismatch or a zero byte. Strength
// reduction can replace both pointers with a single unbounded byte offset.
static void retainComparisonPointers(llvm::Loop &loop, llvm::BasicBlock *entry) {
  using namespace llvm;
  auto *header = loop.getHeader();
  auto *latch = loop.getLoopLatch();
  if (!latch || latch == header) return;
  auto *branch = dyn_cast<BranchInst>(header->getTerminator());
  auto *back = dyn_cast<BranchInst>(latch->getTerminator());
  if (!branch || !branch->isConditional() || !back || !back->isConditional()) return;
  auto *equal = dyn_cast<ICmpInst>(branch->getCondition());
  auto *end = dyn_cast<ICmpInst>(back->getCondition());
  if (!equal || !equal->isEquality() || !end || !end->isEquality() ||
      branch->getSuccessor(equal->getPredicate() == ICmpInst::ICMP_NE) != latch ||
      back->getSuccessor(end->getPredicate() == ICmpInst::ICMP_EQ) != header ||
      !PatternMatch::match(end->getOperand(1), PatternMatch::m_Zero()) ||
      (end->getOperand(0) != equal->getOperand(0) &&
       end->getOperand(0) != equal->getOperand(1))) return;
  PHINode *cursors[2];
  for (unsigned i = 0; i != 2; ++i) {
    auto *load = dyn_cast<LoadInst>(equal->getOperand(i));
    if (!load || !load->isSimple() || load->getParent() != header ||
        !load->getType()->isIntegerTy(8)) return;
    auto *phi = dyn_cast<PHINode>(load->getPointerOperand());
    if (!phi || phi->getParent() != header || !hasByteStep(*phi, latch) ||
        hasConstantBase(phi->getIncomingValueForBlock(entry))) return;
    cursors[i] = phi;
  }
  if (cursors[0] == cursors[1]) return;
  // Each backedge value is dereferenced on the next trip. Freezing it
  // preserves every defined address and keeps the recurrences separate.
  for (auto *phi : cursors) {
    auto index = phi->getBasicBlockIndex(latch);
    auto *step = cast<GetElementPtrInst>(phi->getIncomingValue(index));
    auto *next = new FreezeInst(step, "cursor", step->getNextNode());
    next->setDebugLoc(step->getDebugLoc());
    phi->setIncomingValue(index, next);
  }
}

// A second loop can count down the length of the same buffer. In that
// case the two loops can share an integer induction variable even after
// the scan's exit value has been separated.
static bool lengthStartsLoop(llvm::PHINode &cursor, llvm::Value *base,
                             const llvm::LoopInfo &loops) {
  using namespace llvm;
  auto startsOtherLoop = [&](User *user) {
    auto *phi = dyn_cast<PHINode>(user);
    return phi && phi->getParent() != cursor.getParent() &&
           loops.isLoopHeader(phi->getParent());
  };
  for (auto *word : cursor.users()) {
    if (!isa<PtrToIntInst>(word)) continue;
    for (auto *use : word->users()) {
      auto *length = dyn_cast<BinaryOperator>(use);
      if (!length || length->getOpcode() != Instruction::Sub ||
          length->getOperand(0) != word ||
          !PatternMatch::match(length->getOperand(1),
                               PatternMatch::m_PtrToInt(PatternMatch::m_Specific(base))))
        continue;
      // A narrower count can still be strength-reduced with the scan.
      for (auto *user : length->users())
        if (startsOtherLoop(user) ||
            (isa<TruncInst>(user) && llvm::any_of(user->users(), startsOtherLoop)))
          return true;
    }
  }
  return false;
}

// Keep the pointer carried by a byte scan separate from the integer used
// after the loop. Otherwise strength reduction can turn the load address
// into a base plus an unbounded integer induction variable.
static void retainByteScanPointers(llvm::Function &function) {
  using namespace llvm;
  if (function.size() < 2) return;
  DominatorTree dominance(function);
  LoopInfo loops(dominance);
  SmallVector<Instruction *, 4> escaping;
  SmallPtrSet<Value *, 4> scanned;
  for (Loop *loop : loops.getLoopsInPreorder()) {
    auto *header = loop->getHeader();
    auto *entry = loop->getLoopPredecessor();
    auto *latch = loop->getLoopLatch();
    if (!entry || !latch) continue;
    // Two cursors advanced together in a compare loop: keep each
    // pointer step separate so strength reduction cannot merge them.
    if (loop->getNumBlocks() == 2)
      retainComparisonPointers(*loop, entry);
    // A switch over the loaded byte may share one increment block (latch)
    // for every case; the other cases inspect the next byte or resume at
    // the cursor. Keep that two-block shape as a byte scan too.
    auto *dispatch = dyn_cast<SwitchInst>(header->getTerminator());
    bool switchScan = latch != header && loop->getNumBlocks() == 2 && dispatch &&
                      latch->getSingleSuccessor() == header;
    for (auto &phi : header->phis()) {
      if (!phi.getType()->isPointerTy()) continue;
      auto *step = dyn_cast<GetElementPtrInst>(phi.getIncomingValueForBlock(latch));
      if (!step || step->getPointerOperand() != &phi ||
          !step->getSourceElementType()->isIntegerTy(8) ||
          step->getNumIndices() != 1 ||
          !PatternMatch::match(step->getOperand(1), PatternMatch::m_StrictlyPositive()))
        continue;
      bool unitStep = PatternMatch::match(step->getOperand(1), PatternMatch::m_One());
      bool readsByte = false, inspected = false, usedOutside = false;
      for (auto *user : phi.users()) {
        if (auto *load = dyn_cast<LoadInst>(user)) {
          readsByte |= load->getParent() == header && load->getType()->isIntegerTy(8) &&
                       (!switchScan || dispatch->getCondition() == load);
          inspected |= load->getParent() == header;
        }
        if (auto *call = dyn_cast<CallInst>(user))
          inspected |= call->getParent() == header && call->getCalledFunction() &&
                       !call->getCalledFunction()->isIntrinsic() &&
                       llvm::is_contained(call->args(), &phi);
        if (switchScan ? isa<GetElementPtrInst>(user) : isa<PtrToIntInst, GetElementPtrInst>(user))
          usedOutside |= !loop->contains(cast<Instruction>(user));
      }
      bool switchCursor = switchScan && readsByte && usedOutside;
      bool length = (loop->getNumBlocks() == 1 && loop->hasDedicatedExits() &&
                     readsByte && usedOutside) || switchCursor;
      // A scan may compare the advanced pointer with its end before
      // reading the next byte, or read the current byte and then advance.
      auto *branch = dyn_cast<BranchInst>(step->getParent()->getTerminator());
      auto *cmp = branch && branch->isConditional()
                      ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
      // Leave simple counted loops alone. In particular, a fixed-size
      // checksum can rely on the counter to bound its last byte load.
      bool endTest = latch != header && cmp && cmp->isEquality() &&
                     ((cmp->getOperand(0) == step && loop->isLoopInvariant(cmp->getOperand(1))) ||
                      (cmp->getOperand(1) == step && loop->isLoopInvariant(cmp->getOperand(0)))) &&
                     loop->isLoopExiting(step->getParent()) &&
                     (readsByte || llvm::any_of(step->users(), [&](User *user) {
                       auto *load = dyn_cast<LoadInst>(user);
                       return load && loop->contains(load) && load->getType()->isIntegerTy(8);
                     }));
      // A fixed positive stride whose cursor is inspected and then used
      // outside the loop keeps its pointer recurrence as well.
      bool fixedStride = !unitStep && inspected && usedOutside;
      auto *start = phi.getIncomingValueForBlock(entry);
      bool reusedLength = lengthStartsLoop(phi, start, loops);
      if (!length && !endTest && !fixedStride && !reusedLength) continue;
      // Keep the indexed form for a bounded constant pool, including a
      // literal fallback selected alongside a dynamic buffer. Stepping the
      // pointer itself can hide the fixed limit on that path.
      SmallVector<const Value *, 4> bases;
      getUnderlyingObjects(start, bases);
      if (llvm::any_of(bases, [](const Value *base) {
            auto *global = dyn_cast<GlobalVariable>(base);
            return global && global->isConstant();
          })) continue;
      // An inspected read, a second use of the length, a second loop
      // over the same buffer (or a countdown from the scan's length), a
      // switch cursor, a fixed stride, or an end-pointer branch already
      // consuming the step can make strength reduction rebuild the address
      // from an integer index. Only the backedge takes this value and the
      // next iteration reads through it; keep the step opaque on the
      // backedge. Constant pool alternatives retain their existing bounds.
      auto *next = new FreezeInst(step, "scan.next", step->getNextNode());
      next->setDebugLoc(step->getDebugLoc());
      phi.setIncomingValueForBlock(latch, next);
      if (length || switchCursor || fixedStride || reusedLength) {
        escaping.push_back(&phi);
        scanned.insert(phi.getIncomingValueForBlock(entry));
      }
    }
  }
  if (escaping.empty()) return;

  // A reverse search of the same buffer can make strength reduction
  // count bytes in the forward scan again. Keep the descending index
  // separate from its uses after the search as well.
  for (Loop *loop : loops.getLoopsInPreorder()) {
    auto *latch = loop->getLoopLatch();
    if (!latch) continue;
    for (auto &index : loop->getHeader()->phis()) {
      if (!index.getType()->isIntegerTy() ||
          !PatternMatch::match(index.getIncomingValueForBlock(latch),
              PatternMatch::m_Add(PatternMatch::m_Specific(&index),
                                  PatternMatch::m_AllOnes())))
        continue;
      for (auto *user : index.users()) {
        auto *addr = dyn_cast<GetElementPtrInst>(user);
        if (!addr || !loop->contains(addr) || addr->getNumIndices() != 1 ||
            !addr->getSourceElementType()->isIntegerTy(8) ||
            !scanned.contains(addr->getPointerOperand())) continue;
        escaping.push_back(&index);
        break;
      }
    }
  }
  formLCSSAForInstructions(escaping, dominance, loops, nullptr);
}

// Late lowering exposes byte comparisons and packed integer reads. Expand
// small counted scans before register allocation obscures their induction.
static void expandByteReads(llvm::Module &module) {
  llvm::LoopAnalysisManager loops;
  llvm::FunctionAnalysisManager functions;
  llvm::CGSCCAnalysisManager calls;
  llvm::ModuleAnalysisManager modules;
  llvm::PassBuilder builder;
  builder.registerLoopAnalyses(loops);
  builder.registerFunctionAnalyses(functions);
  builder.registerCGSCCAnalyses(calls);
  builder.registerModuleAnalyses(modules);
  builder.crossRegisterProxies(loops,functions,calls,modules);
  llvm::FunctionPassManager passes;
  passes.addPass(FiniteEffectLoops(FiniteEffectLoops::Mode::ByteReads));
  for (auto &function:module)
    if (function.size()>1) passes.run(function,functions);
}

// Retained AOT entries can predate the resident calling context. Only the
// whole function's own native declaration can request a sleepable section.
// Calls and component annotations never supply that permission. The kernel
// still checks the program and each call in its actual lock and RCU state.
static void selectResidentEntryContext(llvm::Module &module, const BTF &image) {
  for (auto &function : module) {
    auto section = function.getSection();
    if (function.isDeclaration() || !section.consume_front("component/") ||
        section != function.getName()) continue;
    auto ids = image.find(BTF_KIND_FUNC, section);
    if (ids.size() != 1 || btf_vlen(image.type(ids.front())) == BTF_FUNC_EXTERN) continue;
    auto tags = image.declTagIds.find(ids.front());
    if (tags == image.declTagIds.end()) continue;
    for (auto tag : tags->second)
      if (btf_decl_tag(image.type(tag))->component_idx == -1 &&
          image.name(tag) == "fn:sleepable") {
        function.setSection(("component.s/" + section).str());
        break;
      }
  }
}

// Option B is a source precondition, not an unconditional pointer proof.
// Transport actual unchecked memory-use coordinates, preserving executable IR.
// Only source branch edges establish a prior NULL test; optimizer attributes
// and nominal parameter types cannot seed this inference.
inline llvm::Value *sourceInvariantBase(llvm::Value *pointer) {
  using namespace llvm;
  Value *base=pointer;SmallPtrSet<Value *,16> seen;
  while(seen.insert(base).second) {
    Value *next=getUnderlyingObject(base);
    if(auto *intrinsic=dyn_cast<IntrinsicInst>(next))
      if(intrinsic->getIntrinsicID()==Intrinsic::bpf_passthrough)
        next=intrinsic->getArgOperand(1);
    if(next==base)break;
    base=next;
  }
  return base;
}

// A parameter keeps its position and, with debug information, its source
// name, so a version that reorders or renames parameters matches nothing.
inline std::string sourceArgumentKey(llvm::Argument &argument) {
  using namespace llvm;
  std::string key="arg"+std::to_string(argument.getArgNo());
  auto *subprogram=argument.getParent()->getSubprogram();
  for(Instruction &instruction:instructions(*argument.getParent()))
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
      if(auto *variable=debug->getVariable();variable && variable->getArg()==argument.getArgNo()+1 &&
         variable->getScope() && variable->getScope()->getSubprogram()==subprogram)
        return key+":"+variable->getName().str();
  return key;
}

// A dereferenced pointer's field path: how the function obtains it,
// independent of source coordinates. "argN:name" is a parameter, "@name" a
// global, "call:name" a direct call's result, an unchanged inline-assembly
// result with its signature and operand paths, "PATH+OFFSET" a pointer loaded
// at a constant byte offset from PATH (with the CO-RE relocations of the
// access in brackets), "{PATH|PATH}" a merge. A recursive walk retains a
// back-reference to its enclosing expression, so an unchanged field walk
// can match across versions without unrolling it or assuming a trip bound.
// Other expressions and names LLVM made unique ('.') have no path.
inline std::optional<std::string> sourceFieldPath(llvm::Value *value, unsigned depth,
                                                  llvm::SmallVectorImpl<llvm::Value *> &active) {
  using namespace llvm;
  value=sourceInvariantBase(value);
  if(auto *argument=dyn_cast<Argument>(value))return sourceArgumentKey(*argument);
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
    if(global->getName().contains('.'))return std::nullopt;
    return "@"+global->getName().str();
  }
  if(auto *integer=dyn_cast<ConstantInt>(value)) {
    std::string text;raw_string_ostream stream(text);integer->printAsOperand(stream,true);
    return stream.str();
  }
  auto recursive=llvm::find(active,value);
  if(recursive!=active.end())return "^"+std::to_string(recursive-active.begin());
  if(depth>8)return std::nullopt;
  active.push_back(value);
  std::optional<std::string> path;
  if(auto *conversion=dyn_cast<IntToPtrInst>(value)) {
    if(auto origin=sourceFieldPath(conversion->getOperand(0),depth+1,active))
      path="inttoptr:"+std::to_string(conversion->getOperand(0)->getType()->getIntegerBitWidth())+":"+*origin;
  } else if(auto *load=dyn_cast<LoadInst>(value)) {
    const DataLayout &layout=load->getModule()->getDataLayout();
    Value *address=load->getPointerOperand();
    APInt total(layout.getIndexTypeSizeInBits(address->getType()),0);
    std::string relocated;
    for(unsigned step=0;step<64;++step) {
      APInt offset(total.getBitWidth(),0);
      address=address->stripAndAccumulateConstantOffsets(layout,offset,true);
      total+=offset;
      if(auto *intrinsic=dyn_cast<IntrinsicInst>(address);
         intrinsic && intrinsic->getIntrinsicID()==Intrinsic::bpf_passthrough) {
        address=intrinsic->getArgOperand(1);continue;
      }
      // A BPF CO-RE field access adds a load of a relocation global whose
      // name spells the type and its field path.
      if(auto *gep=dyn_cast<GEPOperator>(address);gep && gep->getNumIndices()==1)
        if(auto *index=dyn_cast<LoadInst>(gep->idx_begin()->get()))
          if(auto *global=dyn_cast<GlobalVariable>(index->getPointerOperand());
             global && global->getName().starts_with("llvm.")) {
            relocated+="["+global->getName().str()+"]";
            address=gep->getPointerOperand();continue;
          }
      break;
    }
    if(isa<Argument>(address) || isa<GlobalVariable>(address) || isa<LoadInst>(address) ||
       isa<CallBase>(address) || isa<PHINode>(address) || isa<SelectInst>(address))
      if(auto parent=sourceFieldPath(address,depth+1,active))
        path=*parent+"+"+std::to_string(total.getSExtValue())+relocated;
  } else if(auto *call=dyn_cast<CallBase>(value)) {
    if(auto *callee=call->getCalledFunction();callee && !callee->getName().contains('.'))
      path="call:"+callee->getName().str();
    else if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand())) {
      // Reuse only the original expression, including its signature and
      // operands. Changed assembly or an unknown operand matches no fact.
      std::string text;raw_string_ostream stream(text);
      assembly->printAsOperand(stream,true);
      call->getFunctionType()->print(stream);
      bool known=true;
      for(Value *operand:call->args()) {
        auto origin=sourceFieldPath(operand,depth+1,active);
        if(!origin) {known=false;break;}
        stream<<"["<<origin->size()<<":"<<*origin<<"]";
      }
      if(known)path="asm:"+stream.str();
    }
  } else if(isa<PHINode>(value) || isa<SelectInst>(value)) {
    std::set<std::string> merged;bool known=true;
    auto add=[&](Value *incoming) {
      auto part=sourceFieldPath(incoming,depth+1,active);
      if(part)merged.insert(*part);else known=false;
    };
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *incoming:phi->incoming_values())add(incoming);
    else {add(cast<SelectInst>(value)->getTrueValue());add(cast<SelectInst>(value)->getFalseValue());}
    if(known && !merged.empty()) {
      std::string text="{";
      for(auto &part:merged)text+=(text.size()>1?"|":"")+part;
      path=text+"}";
    }
  }
  active.pop_back();
  return path;
}

inline std::optional<std::string> sourceFieldPath(llvm::Value *base) {
  llvm::SmallVector<llvm::Value *,16> active;
  return sourceFieldPath(base,0,active);
}

// Visit every load, store, atomic and decoded KOperation memory use through a pointer the
// source may leave NULL (not a local, a global or a constant), with its base
// pointer and whether a dominating source branch tests that pointer first.
template<typename Visit>
inline void forEachSourceUse(llvm::Function &function, Visit &&visit) {
  using namespace llvm;
  DominatorTree dominance(function);
  for(Instruction &instruction:instructions(function)) {
    auto use=[&](Value *pointer) {
      if(!pointer || pointer->getType()->getPointerAddressSpace())return;
      Value *base=sourceInvariantBase(pointer);
      if(isa<AllocaInst>(base) || isa<GlobalVariable>(base) || isa<ConstantPointerNull>(base))return;
      visit(instruction,base,image_nonnull_detail::sourceNonnullByBranch(base,instruction,dominance));
    };
    Value *pointer=nullptr;
    if(auto *load=dyn_cast<LoadInst>(&instruction))pointer=load->getPointerOperand();
    else if(auto *store=dyn_cast<StoreInst>(&instruction))pointer=store->getPointerOperand();
    else if(auto *atomic=dyn_cast<AtomicRMWInst>(&instruction))pointer=atomic->getPointerOperand();
    else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction))pointer=atomic->getPointerOperand();
    use(pointer);
    // The decoded source footprint is already shared with pointer-result
    // inference. Backend preparation loads/stores for that very access use
    // this call's line, so retain its original condition at the same site.
    if(auto *call=dyn_cast<CallBase>(&instruction))
      for(Use &operand:call->args())
        if(koperationMemoryAccess(*call,operand))use(operand.get());
  }
}

// The unmodified image's facts: each function's field paths that the source
// dereferences without a prior test. A later guarded use does not establish
// a check before an earlier dereference of the same pointer.
using SourceInvariantFacts=std::map<std::string,std::set<std::string>>;

inline SourceInvariantFacts sourceInvariantFacts(llvm::Module &module) {
  SourceInvariantFacts facts;
  for(llvm::Function &function:module) {
    if(function.isDeclaration() || !function.getSubprogram() || function.getName().contains('.'))continue;
    std::set<std::string> unchecked;
    forEachSourceUse(function,[&](llvm::Instruction &,llvm::Value *base,bool checked) {
      if(!checked)if(auto path=sourceFieldPath(base))unchecked.insert(*path);
    });
    facts[function.getName().str()]=std::move(unchecked);
  }
  return facts;
}

// ORIGINAL is null for a module compiled from the unmodified image: its own
// unchecked uses are the source's. A changed version passes the original
// functions' facts: a use is tagged only when its function has an original
// and its base's field path is unchecked there. A coordinate that also holds
// an unchecked use outside that set is left out, and a function with such a
// use lacking a source line gets no tag, since BTF line information gives
// that instruction a neighbour's coordinate. Every other dereference stays
// nullable, as before option B.
inline unsigned describeSourceInvariantDereferences(llvm::Module &module,
                                                    const SourceInvariantFacts *original=nullptr) {
  using namespace llvm;
  SmallPtrSet<Argument *,32> arguments;
  unsigned sites=0;
  for(Function &function:module) {
    if(function.isDeclaration() || !function.getSubprogram())continue;
    const std::set<std::string> *allowed=nullptr;
    if(original) {
      auto found=function.getName().contains('.') ? original->end() :
                 original->find(function.getName().str());
      if(found==original->end())continue;
      allowed=&found->second;
    }
    std::map<std::string,std::set<uint32_t>> positions,excluded;
    SmallPtrSet<Argument *,8> local;
    bool unplaced=false;
    forEachSourceUse(function,[&](Instruction &instruction,Value *base,bool checked) {
      if(checked)return;
      bool keep=!allowed;
      if(allowed)if(auto path=sourceFieldPath(base))keep=allowed->count(*path);
      auto location=instruction.getDebugLoc();
      if(!location || !location.getLine()) {
        unplaced|=!keep;
        return;
      }
      // Match BTFDebug::constructLineInfo/populateFileContent exactly.
      auto *sourceScope=location->getScope()->getSubprogram();
      auto *file=sourceScope ? sourceScope->getFile():nullptr;if(!file)return;
      std::string path=file->getFilename().str();
      if(!file->getFilename().starts_with("/") && !file->getDirectory().empty())
        path=file->getDirectory().str()+"/"+path;
      if(path.empty() || path.find('|')!=std::string::npos || path.find(';')!=std::string::npos)return;
      uint32_t coordinate=(location.getLine()<<10)|(location.getCol()&1023);
      if(!keep) {excluded[path].insert(coordinate);return;}
      positions[path].insert(coordinate);
      if(auto *argument=dyn_cast<Argument>(base))local.insert(argument);
    });
    if(allowed && unplaced)continue;
    for(auto &[file,coordinates]:excluded)
      for(uint32_t coordinate:coordinates)positions[file].erase(coordinate);
    std::string condition="source:unchecked:";
    for(auto &[file,coordinates]:positions) {
      if(coordinates.empty())continue;
      if(condition.back()!=':')condition+=';';
      condition+=file+'|';bool first=true;
      for(uint32_t coordinate:coordinates) {
        if(!first)condition+=',';first=false;condition+=std::to_string(coordinate);
      }
      sites+=coordinates.size();
    }
    if(condition.back()==':')continue;
    arguments.insert(local.begin(),local.end());
    declareDebugTags(function,"btf_decl_tag",{condition});
    scope::record(function,"B");
  }
  unsigned described=describeNonnullArguments(module,true,[&](Argument &argument) {
    return arguments.contains(&argument);
  });
  if(sites || described)errs()<<"SOURCE_INVARIANTS sites="<<sites<<" arg_nonnull="<<described<<'\n';
  return sites;
}

inline bool writeSourceInvariantFacts(const SourceInvariantFacts &facts, llvm::StringRef path) {
  using namespace llvm;
  json::Object functions;
  for(auto &[name,paths]:facts) {
    json::Array list;for(auto &path:paths)list.push_back(path);
    functions[name]=std::move(list);
  }
  std::error_code error;raw_fd_ostream output(path,error,sys::fs::OF_Text);
  if(error){errs()<<"cannot write option B facts: "<<error.message()<<'\n';return false;}
  output<<json::Value(json::Object{{"functions",std::move(functions)}})<<'\n';
  output.close();
  if(output.has_error()){output.clear_error();errs()<<"cannot write option B facts\n";return false;}
  return true;
}

inline std::optional<SourceInvariantFacts> readSourceInvariantFacts(llvm::StringRef path) {
  using namespace llvm;
  auto buffer=MemoryBuffer::getFile(path);
  if(!buffer){errs()<<"cannot read option B facts: "<<buffer.getError().message()<<'\n';return std::nullopt;}
  auto parsed=json::parse((*buffer)->getBuffer());
  if(!parsed){errs()<<"invalid option B facts: "<<toString(parsed.takeError())<<'\n';return std::nullopt;}
  auto *functions=parsed->getAsObject() ? parsed->getAsObject()->getObject("functions") : nullptr;
  if(!functions){errs()<<"option B facts name no functions\n";return std::nullopt;}
  SourceInvariantFacts facts;
  for(auto &[name,value]:*functions) {
    auto &paths=facts[name.str()];
    if(auto *list=value.getAsArray())for(auto &path:*list)if(auto text=path.getAsString())paths.insert(text->str());
  }
  return facts;
}

} // namespace ebpfos

// Resolve image-dependent operation IDs on the retained LLVM calls. The
// shared emitter owns their encoding; no emitted BPF instruction is edited.
static bool bindKoperations(Module &module, StringRef path, koperation_data::KoperationNames &names) {
 auto buffer=MemoryBuffer::getFile(path);
 if(!buffer){errs()<<"cannot read KOperation bindings: "<<buffer.getError().message()<<'\n';return false;}
 struct Binding { uint32_t id; uint64_t shifts; };
 DenseMap<unsigned,Binding> bindings;
 SmallVector<StringRef,32> lines;(*buffer)->getBuffer().split(lines,'\n');
 for(StringRef line:lines) {
  line=line.trim();if(line.empty() || line=="old_id,new_id,payload_id_shifts")continue;
  SmallVector<StringRef,3> fields;line.split(fields,',');
  unsigned old=0,id=0;uint64_t shifts=0;
  if(fields.size()!=3 || fields[0].getAsInteger(10,old) ||
     fields[1].getAsInteger(10,id) || fields[2].getAsInteger(10,shifts) ||
     !old || shifts>>52 || !bindings.try_emplace(old,Binding{id,shifts}).second) {
   errs()<<"invalid KOperation binding row: "<<line<<'\n';return false;
  }
 }
 // A numeric mapping can merge distinct source IDs. Validate the target
 // table before changing calls. Zero denotes an unavailable operation.
 if(auto *table=module.getNamedMetadata("ebpfos.koperation.bindings")) {
  table->clearOperands();
  for(auto [old,name]:names) {
   auto found=bindings.find(old);
   unsigned id=found==bindings.end() ? old:found->second.id;
   if(id)table->addOperand(MDNode::get(module.getContext(),{name,ConstantAsMetadata::get(
       ConstantInt::get(Type::getInt32Ty(module.getContext()),id))}));
  }
  names.clear();
  if(!koperation_data::readKoperationNames(*table,names))return false;
 }
 for(Function &function:module)for(Instruction &instruction:instructions(function)) {
  auto *call=dyn_cast<CallBase>(&instruction);
  if(!call)continue;
  unsigned old=ebpfos::koperationFunction(*call);if(!old)continue;
  auto found=bindings.find(old);
  if(found==bindings.end()) {
   errs()<<"KOperation has no target image binding or payload: "<<old<<'\n';return false;
  }
  const auto &binding=found->second;
  if(!koperation_data::rebindKoperation(*call,binding.id,binding.shifts))return false;
 }
 return true;
}

// Names survive object packing so the final loader can relocate calls against
// the running image's BTF, whose ordinals can differ from the Native base.
static void retainKoperationNames(Module &module, const koperation_data::KoperationNames &names) {
 std::vector<std::pair<std::string,std::string>> records;
 for(auto [id,name]:names)
  records.emplace_back(std::to_string(id),"bpf_ebpfos_kop_"+name->getString().str());
 if(!records.empty())ebpfos::emitNativeRecords(module,".BPF.koperations",records);
}
enum CodegenExit { InvocationFailure=2, InputFailure=3, TargetFailure=4,
                   OutputFailure=5, SelectionSetupFailure=6, PrinterSetupFailure=7,
                   BodyEmissionFailure=8 };
int main(int argc,char **argv) {
 if(argc==2 && (StringRef(argv[1])=="--version" || StringRef(argv[1])=="-version")) {
  cl::PrintVersionMessage();
  outs()<<"Target: bpf (modified upstream LLVM BPF target)\n";
  return 0;
 }
 StringRef input,outputPath,cpu="v4",stackLimit="32768",operationBindings,poolNamespace,typeBtf;
 StringRef sourceFactsIn,sourceFactsOut;
 SmallVector<const char *,8> backendOptions{argv[0]};
 bool stackSizes=false,sourceInvariants=false;
 for(int i=1;i<argc;++i) {
  StringRef argument=argv[i];
  if(argument=="-mtriple=bpf" || argument=="-filetype=obj")continue;
  if(argument=="-stack-size-section"){stackSizes=true;continue;}
  if(argument=="--source-invariants"){sourceInvariants=true;continue;}
  if(argument.consume_front("--source-invariants-from=")){sourceFactsIn=argument;continue;}
  if(argument.consume_front("--source-invariant-facts=")){sourceFactsOut=argument;continue;}
  if(argument.consume_front("-mcpu=")){cpu=argument;continue;}
  if(argument.consume_front("--type-btf=")){typeBtf=argument;continue;}
  if(argument.consume_front("--aot-pool-namespace=")){poolNamespace=argument;continue;}
  if(argument.consume_front("--koperation-bindings=")){operationBindings=argument;continue;}
  if(argument.consume_front("--llvm-option=")){backendOptions.push_back(argument.data());continue;}
  if(argument.consume_front("--bpf-stack-size=") || argument.consume_front("-bpf-stack-size=")) {
   stackLimit=argument;continue;
  }
  if(argument=="-o" && i+1<argc){outputPath=argv[++i];continue;}
  if(!argument.starts_with("-") && input.empty()){input=argument;continue;}
  errs()<<"unsupported codegen argument: "<<argv[i]<<'\n';return InvocationFailure;
 }
 if(input.empty() || (outputPath.empty() && sourceFactsOut.empty()) || (cpu!="v3" && cpu!="v4") ||
    (sourceInvariants && !sourceFactsIn.empty())) {
  errs()<<"usage: bpf-codegen [-mtriple=bpf] [-mcpu=v3|v4] [-filetype=obj] [--bpf-stack-size=BYTES] [--source-invariants | --source-invariants-from=FACTS.json] [--source-invariant-facts=FACTS.json] [--koperation-bindings=CSV] [--aot-pool-namespace=NAME] [--llvm-option=OPTION] INPUT.bc [-o OUTPUT.o]\n";return InvocationFailure;
 }
 LLVMInitializeBPFTargetInfo();LLVMInitializeBPFTarget();LLVMInitializeBPFTargetMC();
 LLVMInitializeBPFAsmPrinter();LLVMInitializeBPFAsmParser();
 // LLVM already supports larger frames. Its historical 512-byte policy
 // must not prevent emission of representable BPF stack offsets; the
 // receiving kernel enforces its configured per-frame and call-stack budget.
 auto *stackOption=cl::getRegisteredOptions().lookup("bpf-stack-size");
 if(!stackOption || stackOption->addOccurrence(0,"bpf-stack-size",stackLimit))return InvocationFailure;
 auto &registry=*PassRegistry::getPassRegistry();initializeCore(registry);initializeCodeGen(registry);
 // Keep upstream register allocation and machine optimization available to
 // focused code-quality comparisons. LLVM parses its own options; the default
 // invocation and the module's source/ABI contracts remain unchanged.
 if(backendOptions.size()>1)
  cl::ParseCommandLineOptions(backendOptions.size(),backendOptions.data());
 bool failed=false;LLVMContext context;
 context.setDiagnosticHandlerCallBack([](const DiagnosticInfo &diagnostic,void *opaque){
  *static_cast<bool *>(opaque) |= diagnostic.getSeverity()==DS_Error;
  DiagnosticPrinterRawOStream printer(errs());diagnostic.print(printer);errs()<<'\n';
 },&failed,true);
 SMDiagnostic error;auto module=parseIRFile(input,error,context);
 if(!module){error.print(argv[0],errs());return InputFailure;}
 // Direct emission can bypass packaging, even with an explicit numeric
 // binding table. Validate before using any ID for register selection.
 koperation_data::KoperationNames names;
 if(auto *table=module->getNamedMetadata("ebpfos.koperation.bindings"))
  if(!koperation_data::readKoperationNames(*table,names))return InputFailure;
 if(typeBtf.empty()) if(const char *path=std::getenv("EBPFOS_TYPE_BTF"))typeBtf=path;
 if(!typeBtf.empty()) {
  ebpfos::BTF image(typeBtf.str().c_str());
  if(!poolNamespace.empty()) ebpfos::selectResidentEntryContext(*module,image);
  ebpfos::component_link::bindCpuCoordinates(*module,image);
  koperation_data::bindPreservedRegisters(*module,image);
 }
 if(!poolNamespace.empty()) module->setModuleFlag(Module::Warning,"ebpfos.aot.pool.namespace",MDString::get(context,poolNamespace));
 if(!operationBindings.empty() && !bindKoperations(*module,operationBindings,names))return InputFailure;
 if(!poolNamespace.empty())
  ebpfos::specializeConstantPointerArguments(*module,ebpfos::ConstantArgumentMode::EntrySelector);
 retainKoperationNames(*module,names);
 std::string message;auto *target=TargetRegistry::lookupTarget("bpf",message);
 if(!target){errs()<<message<<'\n';return TargetFailure;}
 TargetOptions options;
 options.EmitStackSizeSection=stackSizes;
 std::unique_ptr<TargetMachine> targetMachine(target->createTargetMachine("bpf",cpu,"",options,std::nullopt,std::nullopt,CodeGenOptLevel::Default));
 auto *machine=static_cast<LLVMTargetMachine *>(targetMachine.get());
 if(!Triple(module->getTargetTriple()).isBPF() || module->getDataLayout()!=machine->createDataLayout()) {
  errs()<<"BPF codegen requires the lowered target and data layout\n";return TargetFailure;
 }
 if(!poolNamespace.empty()) ebpfos::expandByteReads(*module);
 ebpfos::retainNativeContextSlotAlignment(*module);
 ebpfos::normalizeNarrowScalarResults(*module);
 ebpfos::canonicalizeNativeSequenceConstants(*module);
 ebpfos::markNativeSequenceInputs(*module);
 ebpfos::owned_types::emit(*module);
 ebpfos::field_ranges::emit(*module);
 for(Function &function:*module)if(!function.isDeclaration())
  ebpfos::lowerConstantByteCopies(function);
 ebpfos::describeRequiredCallbackArguments(*module);
 ebpfos::describeCallbackOwnerArguments(*module);
 ebpfos::describeReadonlyResults(*module);
 ebpfos::describeNullResults(*module);
 ebpfos::describeTypedReadonlyResults(*module);
 ebpfos::describeArgumentResults(*module);
 ebpfos::describeReadonlyRecordResults(*module);
 ebpfos::describeKernelGlobalWrites(*module);
 // Option B holds for the unmodified image only: a module compiled from
 // its units passes --source-invariants. A changed version passes the
 // original functions' facts (--source-invariants-from) and keeps only the
 // dereferences unchecked there, matched by field path; without either,
 // its pointers stay nullable as before option B. --source-invariant-facts
 // writes this module's facts, for a module of the unmodified image.
 if(!sourceFactsOut.empty() &&
    !ebpfos::writeSourceInvariantFacts(ebpfos::sourceInvariantFacts(*module),sourceFactsOut))
  return OutputFailure;
 if(outputPath.empty())return 0;
 if(sourceInvariants)ebpfos::describeSourceInvariantDereferences(*module);
 else if(!sourceFactsIn.empty()) {
  auto facts=ebpfos::readSourceInvariantFacts(sourceFactsIn);
  if(!facts)return InputFailure;
  ebpfos::describeSourceInvariantDereferences(*module,&*facts);
 }
 ebpfos::lowerPointerSelects(*module);
 ebpfos::materializeBooleanResults(*module);
 if(!poolNamespace.empty())
  for(Function &function:*module) ebpfos::retainByteScanPointers(function);
 SmallString<256> pendingPath;int outputDescriptor;
 sys::fs::file_status outputStatus;
 auto statusError=sys::fs::status(outputPath,outputStatus,false);
 // Caller-owned descriptor links, devices and pipes remain streams. Named
 // regular files are the publication boundary and use atomic replacement.
 bool streamOutput=outputPath=="-" || (!statusError && !sys::fs::is_regular_file(outputStatus));
 std::error_code ec;
 std::unique_ptr<raw_fd_ostream> outputStream;
 if(streamOutput) {
  pendingPath=outputPath;outputStream=std::make_unique<raw_fd_ostream>(outputPath,ec,sys::fs::OF_None);
 } else {
  ec=sys::fs::createUniqueFile(Twine(outputPath)+".pending-%%%%%%",outputDescriptor,pendingPath);
  if(!ec)outputStream=std::make_unique<raw_fd_ostream>(outputDescriptor,true);
 }
 if(ec){errs()<<ec.message()<<'\n';return OutputFailure;}
 auto &output=*outputStream;
 legacy::PassManager passes;passes.add(createTargetTransformInfoWrapperPass(machine->getTargetIRAnalysis()));
 auto *configuration=machine->createPassConfig(passes);
 configuration->setDisableVerify(false);
 configuration->insertPass(&StackSlotColoringID,new NaturalSpillAlignment());
 passes.add(configuration);
 auto *info=new MachineModuleInfoWrapperPass(machine);passes.add(info);
 if(configuration->addISelPasses())return SelectionSetupFailure;
 configuration->addMachinePasses();configuration->setInitialized();
 if(machine->addAsmPrinter(passes,output,nullptr,CodeGenFileType::ObjectFile,info->getMMI().getContext()))return PrinterSetupFailure;
 passes.add(createFreeMachineFunctionPass());
 // Expected backend rejections keep their diagnostic and normal body-error
 // status. Internal crashes remain crashes; output errors keep their status.
 struct EmissionOutput {raw_fd_ostream &stream;StringRef pending;};
 EmissionOutput emission{output,pendingPath};
 ScopedFatalErrorHandler errors([](void *opaque,const char *reason,bool crash) {
  auto &emission=*static_cast<EmissionOutput *>(opaque);
  errs()<<"LLVM ERROR: "<<reason<<"\nretained incomplete BPF output: "<<emission.pending<<'\n';
  if(!crash)std::exit(emission.stream.has_error()?5:8);
 },&emission);
 // A variadic callee called at a fixed arity becomes a fixed-argument
 // function, the only form the verifier accepts.
 ebpfos::fixedArityCalls(*module);
 ebpfos::lowerSourceStaticCalls(*module);
 ebpfos::emitSourceNativeStorage(*module);
 passes.run(*module);output.close();
 if(output.has_error()) {
  output.clear_error();errs()<<"retained incomplete BPF output: "<<pendingPath<<'\n';return OutputFailure;
 }
 if(failed) {
  errs()<<"retained incomplete BPF output: "<<pendingPath<<'\n';return BodyEmissionFailure;
 }
 if(!streamOutput)if(auto error=sys::fs::rename(pendingPath,outputPath)) {
  errs()<<error.message()<<"; retained BPF output: "<<pendingPath<<'\n';return OutputFailure;
 }
 return 0;
}

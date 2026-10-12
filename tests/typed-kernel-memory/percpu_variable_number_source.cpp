// SPDX-License-Identifier: GPL-2.0-only
// Generate one identical GS instruction-family source for the native and BPF
// arms. Only the template handle differs: native private GS test storage, or
// the compiler's existing checked binding to Linux's original CPU area.
#include "percpu_symbol_types.h"
#include "percpu_effects.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
    if (argc != 6) return 2;
    LLVMContext context; SMDiagnostic error;
    auto module=parseIRFile(argv[1], error, context);
    if (!module) return 3;
    auto *reader=module->getFunction("read_cpu_number");
    auto *slot=module->getGlobalVariable("cpu_number");
    if (!reader || !slot || reader->arg_size()!=2) return 4;
    x86_effects::bindCpuSymbols(*module, argv[2]);
    auto *root=x86_effects::cpuTemplate(*slot);
    unsigned offset=x86_effects::cpuAreaNumber(*slot, 2);
    if (!root || !offset) return 5;
    bool native=StringRef(argv[3])=="native";
    if (native) {
        root->setSection("");
        root->setInitializer(ConstantAggregateZero::get(root->getValueType()));
        root->setMetadata("ebpfos.percpu.symbol", nullptr);
        root->setMetadata("ebpfos.percpu.area.root", nullptr);
    }
    auto *scope=reader->getSubprogram();
    if (!scope) return 5;
    reader->deleteBody();
    reader->setSubprogram(scope);
    reader->setLinkage(GlobalValue::ExternalLinkage);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", reader));
    builder.SetCurrentDebugLocation(DILocation::get(context, scope->getLine(), 0, scope));
    auto *helper=Function::Create(FunctionType::get(builder.getInt64Ty(),
        {builder.getPtrTy(), builder.getInt64Ty()}, false),
        GlobalValue::InternalLinkage, "checked_cpu_read", *module);
    helper->addFnAttr(Attribute::AlwaysInline);
    auto *entry=BasicBlock::Create(context, "entry", helper);
    auto *read=BasicBlock::Create(context, "read", helper);
    auto *skip=BasicBlock::Create(context, "skip", helper);
    IRBuilder<> body(entry);
    if (StringRef(argv[4])=="unchecked") body.CreateBr(read);
    else body.CreateCondBr(body.CreateICmpEQ(helper->getArg(1), body.getInt64(0)), read, skip);
    body.SetInsertPoint(skip); body.CreateRet(body.getInt64(~uint64_t(0)));
    body.SetInsertPoint(read);
    auto *indexed=body.CreateGEP(body.getInt8Ty(), helper->getArg(0), helper->getArg(1));
    auto *field=body.CreateGEP(body.getInt8Ty(), indexed, body.getInt64(offset));
    auto *signature=FunctionType::get(body.getInt32Ty(), {body.getPtrTy()}, false);
    auto *value=body.CreateCall(signature, InlineAsm::get(signature,
        "movl %gs:$1, $0", "=r,*m,~{dirflag},~{fpsr},~{flags}", true), {field});
    value->addParamAttr(0, Attribute::get(context, Attribute::ElementType, body.getInt32Ty()));
    body.CreateRet(body.CreateZExt(value, body.getInt64Ty()));
    auto *argument=StringRef(argv[4])=="null" ?
        static_cast<Value *>(ConstantPointerNull::get(builder.getPtrTy())) : root;
    builder.CreateRet(builder.CreateCall(helper,
        {argument, builder.CreateAnd(reader->getArg(1), builder.getInt64(1))}));
    if (verifyModule(*module, &errs())) return 6;
    std::error_code ec; raw_fd_ostream out(argv[5], ec);
    if (ec) return 7;
    WriteBitcodeToFile(*module, out);
    outs()<<"CPU_VARIABLE_SOURCE offset="<<offset<<" native="<<native<<'\n';
}

import Instances.EBPFOS.FrameGlobal
import Instances.EBPFOS.FieldJIT

namespace Replacement.EBPFOS.FrameRoundTrip
open Replacement.TypedFields
open FrameGlobal

/-- Ordinary fetched CALL/header/save/body/restore/LEAVE/RET refines the
original captured source history, starting BEFORE CALL. Every CPU can execute
fields and original TSO events during the body. This corollary has no context
migration in that body; it inserts no publication or context-switch operation.
Source body endpoint, saved frame, EXIT head and all four callee-register
post-values are constructed, not supplied. Restore, epilogue and caller bytes
come from initial images and the same fixed-code preservation proof. Remaining
contracts are explicit. -/
theorem captured_ordinary_roundtrip {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (before : Global) (cpu : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (used : Fin 4 → Bool) (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) (calleeProgram callerProgram : List FieldProgram.Instruction)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction) (callerContinuation : List Replacement.InterleavedCalls.Instruction)
    (function : Replacement.InterleavedCalls.Function) (freshStack : Nat → Nat)
    (entryAddress bodyAddress returnAddress : Nat → X86Immediate.Word) (regionCells : NativeCells.Cell → Prop) {after trace}
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource before)
    (ready : X86Program.GlobalReady FieldProgram.native before)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code =
      .call (address provider entry) :: FieldProgram.code callerProgram callerContinuation)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code calleeProgram [.exit])
    (allocated : live (NativeCells.address saved).toNat function.stackTag)
    (nativeBase : Nat) (nativeArtifact : List Bytes.Byte)
    (nativeImage : Bytes.Image (NativeCells.cpuBytes before.memory cpu) nativeBase nativeArtifact)
    (nativeFits : nativeBase + nativeArtifact.length < 2^64)
    (callWindow : Bytes.Window nativeBase nativeArtifact (before.contexts cpu).2.pc.toNat (X86Control.callBytes offset))
    (callStack : (before.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : (before.contexts cpu).2.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerWindow : Bytes.Window nativeBase nativeArtifact (entryAddress (address provider entry)).toNat X86Store.headerBytes)
    (headerCode : ∀ index, index < 4 →
      regionCells ⟨(entryAddress (address provider entry) + BitVec.ofNat 64 index).toNat / 8,
        by have bound := (entryAddress (address provider entry) + BitVec.ofNat 64 index).isLt; omega⟩)
    (saveResolved : ∀ slot ∈ NativeFrameJIT.calleeSlots used displacements,
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers X86Control.rbp + slot.2.value =
        NativeCells.address (cells slot))
    (saveWindow : Bytes.Window nativeBase nativeArtifact (entryAddress (address provider entry) + 4).toNat
      (X86Program.bytes (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)))
    (saveCode : ∀ cell, X86Program.codeCells (entryAddress (address provider entry) + 4)
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) cell → regionCells cell)
    (prefixWriters : ∀ event ∈ prologueTrace before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells,
      ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (some (NativeCells.logicalEvent event)))
    (callSite : (before.contexts cpu).2.pc + 5 + offset.signExtend 64 = entryAddress (address provider entry))
    (bodySite : (prologueNative before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells).2.pc =
      bodyAddress (address provider entry))
    (codeSafe : NativeCells.Protected regionCells before.memory)
    (prefixCodeWriters : ∀ event ∈ prologueTrace before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells,
      ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent event)))
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native before cell → regionCells cell)
    (calleeCode : ∀ cell, X86Program.codeCells (bodyAddress (address provider entry)) (calleeProgram.map FieldProgram.native) cell → regionCells cell)
    (bodyWindow : Bytes.Window nativeBase nativeArtifact (bodyAddress (address provider entry)).toNat
      (X86Program.bytes (calleeProgram.map FieldProgram.native)))
    (bodySeparate : X86Program.Separated (bodyAddress (address provider entry)) (calleeProgram.map FieldProgram.native))
    (body : Execution (X86Program.GlobalStep FieldProgram.native)
      (prologueGlobal before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells calleeProgram) trace after)
    (done : (after.contexts cpu).1 = [])
    (bodyWriters : ∀ event ∈ trace, FieldProgram.scheduledWritten schema live (some (.memory event)))
    (bodyCodeWriters : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent event)))
    (slotSafe : NativeCells.OtherProtected (X86Store.frameCells saved ret) cpu before.memory)
    (consistent : ∀ one ∈ NativeFrameJIT.calleeSlots used displacements, ∀ two ∈ NativeFrameJIT.calleeSlots used displacements,
      cells one = cells two → (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers one.1 =
        (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers two.1)
    (calleeSafe : NativeCells.OtherProtected (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells) cpu
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).1)
    (calleeWriters : ∀ event ∈ trace, ConcurrentFields.Written (NativeCells.Away (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells))
      (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ calleeProgram.map FieldProgram.native, X86Saved.Unwritten X86Control.rbp instruction)
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ NativeFrameJIT.callees used →
      ∀ instruction ∈ calleeProgram.map FieldProgram.native, X86Saved.Unwritten (ImmediateJIT.registerMap register) instruction)
    (restoreWindow : Bytes.Window nativeBase nativeArtifact
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length).toNat
      (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)))
    (restoreSeparate : X86Program.Separated
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (restoreCode : ∀ cell, X86Program.codeCells
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) cell → regionCells cell)
    (slotWriters : ∀ event ∈
      (X86Program.trace cpu (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
        (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret) ++ trace ++
        X86Program.trace cpu (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) (X86Program.cpuView after cpu).2),
      ConcurrentFields.Written (NativeCells.Away (X86Store.frameCells saved ret)) (some (NativeCells.logicalEvent event)))
    (epilogueWindow : Bytes.Window nativeBase nativeArtifact
      ((bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) +
        BitVec.ofNat 64 (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length).toNat
      [0xc9, 0xc3])
    (epilogueCode : ∀ byteAddress : X86Immediate.Word,
      (∃ index < 2, byteAddress = ((bodyAddress (address provider entry) +
        BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) + BitVec.ofNat 64
        (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length) +
        BitVec.ofNat 64 index) → regionCells ⟨byteAddress.toNat / 8, by have bound := byteAddress.isLt; omega⟩)
    (callerCode : ∀ cell, X86Program.codeCells ((before.contexts cpu).2.pc + 5) (callerProgram.map FieldProgram.native) cell → regionCells cell)
    (callerWindow : Bytes.Window nativeBase nativeArtifact ((before.contexts cpu).2.pc + 5).toNat
      (X86Program.bytes (callerProgram.map FieldProgram.native)))
    (callerSeparate : X86Program.Separated ((before.contexts cpu).2.pc + 5) (callerProgram.map FieldProgram.native))
    (returnSite : returnAddress ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1) = (before.contexts cpu).2.pc + 5) :
    let refreshed := X86Program.refresh after cpu
    let nativeFinal := restoredReturnState refreshed cpu callerProgram used displacements cells
    ∃ final sourceTrace,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector sourceTrace final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector sourceTrace final ∧
      (∃ nativeTrace, Execution (X86Store.NativeStep cpu) (before.memory, (before.contexts cpu).2) nativeTrace
        (nativeFinal.memory, (nativeFinal.contexts cpu).2)) ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) callerContinuation) final.resource nativeFinal ∧
      X86Program.GlobalReady FieldProgram.native nativeFinal ∧ NativeCells.Protected regionCells nativeFinal.memory ∧
      (nativeFinal.contexts cpu).2.pc = (before.contexts cpu).2.pc + 5 ∧
      (nativeFinal.contexts cpu).2.registers X86Control.rbp = (before.contexts cpu).2.registers X86Control.rbp ∧
      (nativeFinal.contexts cpu).2.registers X86Control.rsp = (before.contexts cpu).2.registers X86Control.rsp ∧
      (final.resource.threads (selector.resource.running cpu)).control.frames = (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
      (final.resource.threads (selector.resource.running cpu)).control.code = FieldProgram.code callerProgram callerContinuation ∧
      final.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      final.queued = selector.queued ∧ final.origins = selector.origins ∧ final.resident = selector.resident ∧
      (final.resource.threads (selector.resource.running cpu)).control.pc =
        (selector.resource.threads (selector.resource.running cpu)).control.pc + 1 ∧
      final.resource.running = selector.resource.running := by
  let slots := NativeFrameJIT.calleeSlots used displacements
  have callFetched : X86Control.FetchedCall (X86Store.view before.memory cpu (before.contexts cpu).2) offset :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu (before.contexts cpu).2)
      nativeBase nativeArtifact _ nativeImage nativeFits callWindow
  have initialHeader : X86Store.HeaderFetched (X86Store.view before.memory cpu
      {(before.contexts cpu).2 with pc := entryAddress (address provider entry)}) :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu {(before.contexts cpu).2 with pc := entryAddress (address provider entry)})
      nativeBase nativeArtifact _ nativeImage nativeFits headerWindow
  obtain ⟨initialSave, initialSaveFits⟩ := X86Program.artifact_image cpu (X86Saved.stores X86Control.rbp slots cells)
    (before.memory, {(before.contexts cpu).2 with pc := entryAddress (address provider entry) + 4})
    nativeBase nativeArtifact nativeImage nativeFits saveWindow
  obtain ⟨bodyImage, bodyFits⟩ := X86Program.artifact_image cpu (calleeProgram.map FieldProgram.native)
    (before.memory, {(before.contexts cpu).2 with pc := bodyAddress (address provider entry)})
    nativeBase nativeArtifact nativeImage nativeFits bodyWindow
  obtain ⟨restoreImage, restoreFits⟩ := X86Program.artifact_image cpu (X86Saved.loads X86Control.rbp slots cells)
    (before.memory, {(before.contexts cpu).2 with pc := (bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)})
    nativeBase nativeArtifact nativeImage nativeFits restoreWindow
  obtain ⟨callerImage, callerFits⟩ := X86Program.artifact_image cpu (callerProgram.map FieldProgram.native)
    (before.memory, {(before.contexts cpu).2 with pc := (before.contexts cpu).2.pc + 5})
    nativeBase nativeArtifact nativeImage nativeFits callerWindow
  let epilogueContext := {(before.contexts cpu).2 with pc :=
    ((bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) +
      BitVec.ofNat 64 (X86Program.bytes (X86Saved.loads X86Control.rbp slots cells)).length)}
  have epilogueOnCPU : X86Store.ReturnFetched (X86Store.view before.memory cpu epilogueContext) :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu epilogueContext)
      nativeBase nativeArtifact _ nativeImage nativeFits epilogueWindow
  have epilogueImage := epilogueOnCPU
  obtain ⟨headerImage, headerSeparate, saveImage, saveFits, saveSeparate⟩ :=
    prologue_initial_images before cpu offset saved ret slots cells (entryAddress (address provider entry)) regionCells
      callSite codeSafe prefixCodeWriters initialHeader headerCode initialSave initialSaveFits saveCode
  let entered := prologueGlobal before cpu offset saved ret slots cells calleeProgram
  let refreshed := X86Program.refresh after cpu
  obtain ⟨entryState, nativePrefix, entryLive, entryFixed, entryWF, entryTyped, entryRelated, entryReady, entrySafe,
    _, _, _, _, _, _, _, frame, _, frameRegisters, frameCode, framePC, _, _, bodies⟩ :=
    captured_prologue schema live authority components address selector innerContext before cpu task entry provider offset saved ret slots cells
      function (FieldProgram.code callerProgram callerContinuation) freshStack entryAddress bodyAddress calleeProgram continuations [.exit] regionCells
      certified wf typed active selected related ready head found compiled allocated callFetched callStack headerStack headerImage headerSeparate
      saveResolved saveImage saveFits saveSeparate prefixWriters callSite bodySite codeSafe prefixCodeWriters oldCode calleeCode bodyImage bodyFits bodySeparate
  obtain ⟨bodyState, bodySourceTrace, bodyLive, bodyFixed, _, _, bodyRelated, bodyWF, bodyTyped, bodyReady, _, bodySafe, bodyMemory, frames,
    bodyActive, bodyQueued, bodyOrigins, bodyResident, bodyCode, bodyOwners, _, _, _, _, _⟩ :=
    bodies after (trace.map X86Program.ScheduledEvent.memory) (X86Program.scheduled_global_execution body)
      (by intro event member; obtain ⟨native, present, rfl⟩ := List.mem_map.mp member; exact bodyWriters native present)
      (by intro event member; obtain ⟨native, present, rfl⟩ := List.mem_map.mp member; exact bodyCodeWriters native present)
  have owners := bodyOwners trace rfl
  have owner : bodyState.resource.running cpu = selector.resource.running cpu := congrArg (fun running => running cpu) owners
  have sourceExit : ((ThreadScheduling.view bodyState.resource).control cpu).code = [.exit] := by
    change (bodyState.resource.threads (bodyState.resource.running cpu)).control.code = _
    rw [owner]
    exact bodyCode cpu owner done
  have sourceFrames : ((ThreadScheduling.view bodyState.resource).control cpu).frames =
      frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames := by
    change (bodyState.resource.threads (bodyState.resource.running cpu)).control.frames = _
    rw [owner]
    exact frames
  have normalizedRelated := FieldProgram.refresh_related _ bodyState.resource after cpu bodyRelated
  have normalizedReady := X86Program.refresh_ready FieldProgram.native after cpu bodyReady
  have prefixView : X86Store.view (prologueNative before cpu offset saved ret slots cells).1 cpu
      (prologueNative before cpu offset saved ret slots cells).2 = (prologueNative before cpu offset saved ret slots cells).2 :=
    X86Saved.stores_view cpu X86Control.rbp slots cells _ (X86Store.frame_header_view _ _ _ _)
  have localBody := X86Program.interleaved_lower_execution FieldProgram.native (X86Program.global_project_execution entryReady body cpu)
  have startView : X86Program.cpuView entered cpu = (calleeProgram,
      prologueNative before cpu offset saved ret slots cells) := by
    simp only [entered, prologueGlobal, X86Program.cpuView, X86Program.replaceContext, put, if_pos rfl, ite_true]
    rw [prefixView]
  rw [startView] at localBody
  have entryCoverage : ∀ cell, X86Program.globalCode FieldProgram.native entered cell → regionCells cell := by
    rintro cell ⟨other, inside⟩
    by_cases same : other = cpu
    · subst other
      have actualCode : X86Program.codeCells (prologueNative before cpu offset saved ret slots cells).2.pc (calleeProgram.map FieldProgram.native) cell := by
        simpa only [entered, prologueGlobal, X86Program.replace_context] using inside
      rw [bodySite] at actualCode
      exact calleeCode cell actualCode
    · apply oldCode cell
      refine ⟨other, ?_⟩
      simpa only [entered, prologueGlobal, X86Program.replace_other _ _ other _ _ same] using inside
  have finalCoverage : ∀ cell, X86Program.globalCode FieldProgram.native refreshed cell → regionCells cell := by
    intro cell inside
    exact entryCoverage cell (X86Program.global_code_execution entryReady body cell ((X86Program.refresh_code FieldProgram.native after cpu cell).mp inside))
  have localReady : X86Program.Ready id cpu (calleeProgram.map FieldProgram.native,
      prologueNative before cpu offset saved ret slots cells) := by
    have initial := entryReady cpu
    rw [startView] at initial
    simpa only [X86Program.Ready, List.map_id] using initial
  have localTrace : Execution (X86Program.InterleavedStep id cpu)
      (calleeProgram.map FieldProgram.native, prologueNative before cpu offset saved ret slots cells) trace
      ([], (refreshed.memory, (refreshed.contexts cpu).2)) := by
    simpa only [X86Program.cpuView, done, List.map_nil, refreshed, X86Program.refresh_context] using localBody
  have updatedContinuations : put (put continuations (selector.resource.running cpu) [.exit])
      (bodyState.resource.running cpu) callerContinuation = put continuations (selector.resource.running cpu) callerContinuation := by
    rw [owner]
    funext thread
    by_cases same : thread = selector.resource.running cpu <;> simp [put, same]
  have refreshedState : (refreshed.memory, (refreshed.contexts cpu).2) = (X86Program.cpuView after cpu).2 := by
    simp only [refreshed, X86Program.refresh_context, X86Program.cpuView]
    rfl
  have refreshedPC : (refreshed.contexts cpu).2.pc = (after.contexts cpu).2.pc := by
    rw [X86Program.refresh_context]
    rfl
  have completedPC : (after.contexts cpu).2.pc = bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length := by
    have actualPC := X86Program.global_completed_pc entryReady body cpu done
    simp only [prologueGlobal, X86Program.replace_context] at actualPC
    rw [bodySite] at actualPC
    exact actualPC
  have restoreAfter := X86Program.protected_image regionCells before.memory after.memory cpu cpu
    (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
    {(before.contexts cpu).2 with pc := (bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)}
    restoreImage restoreFits restoreCode codeSafe bodySafe bodyMemory
  have epilogueAfter := X86Store.protected_return_image regionCells before.memory after.memory cpu
    {(before.contexts cpu).2 with pc := ((bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) + BitVec.ofNat 64
      (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length)}
    epilogueImage (fun index small => epilogueCode _ ⟨index, small, rfl⟩) codeSafe bodySafe bodyMemory
  have callerAfter := X86Program.protected_image regionCells before.memory after.memory cpu cpu
    (callerProgram.map FieldProgram.native) {(before.contexts cpu).2 with pc := (before.contexts cpu).2.pc + 5}
    callerImage callerFits callerCode codeSafe bodySafe bodyMemory
  obtain ⟨final, nativeRun, _, exitLive, exitFixed, finalWF, finalTyped, finalRelated, finalReady, finalSafe, pc, rbp, rsp,
    popped, code, finalActive, finalQueued, finalOrigins, finalResident, sourcePC, finalRunning⟩ :=
    captured_saved_return schema live authority components address bodyState refreshed cpu before.memory (before.contexts cpu).2 offset saved ret
      frame (selector.resource.threads (selector.resource.running cpu)).control.frames [] returnAddress callerProgram
      (put continuations (selector.resource.running cpu) [.exit]) callerContinuation regionCells used displacements cells
      (calleeProgram.map FieldProgram.native) [] certified bodyWF bodyTyped normalizedRelated normalizedReady sourceExit sourceFrames
      frameRegisters frameCode (by rw [framePC]; exact returnSite) callFetched callStack headerStack headerImage headerSeparate slotSafe
      consistent saveResolved calleeSafe saveImage saveFits saveSeparate localReady localTrace calleeWriters frameUntouched unusedUntouched
      (by
        intro index small
        change NativeCells.cpuBytes after.memory cpu ((refreshed.contexts cpu).2.pc.toNat + index) = _
        rw [refreshedPC, completedPC]
        exact restoreAfter index small)
      (by rw [refreshedPC, completedPC]; exact restoreFits) (by rw [refreshedPC, completedPC]; exact restoreSeparate)
      (by simpa only [refreshedState] using slotWriters)
      (by
        intro index small
        change NativeCells.cpuBytes after.memory cpu (((refreshed.contexts cpu).2.pc + _) + BitVec.ofNat 64 index).toNat = _
        rw [refreshedPC, completedPC]
        exact epilogueAfter index small)
      bodySafe finalCoverage callerCode (by intro index small; exact callerAfter index small) callerFits callerSeparate
  rw [updatedContinuations] at finalRelated
  let finalTrace := prologueDispatchTrace address selector cpu task entry provider (prologueTrace before cpu offset saved ret slots cells) ++
    bodySourceTrace.map ScheduledSelection.Observation.machine ++
    [.machine (.program (selector.resource.running cpu) (.exit cpu frame.native.returnPC))]
  refine ⟨final, finalTrace, ?_, ?_, ?_, finalWF, finalTyped, finalRelated, finalReady, finalSafe,
    ?_, rbp, rsp, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact bodyLive.append (Execution.cons (by simpa only [owner] using exitLive) (Execution.nil _))
  · exact bodyFixed.append (Execution.cons (by simpa only [owner] using exitFixed) (Execution.nil _))
  · have run : ∃ nativeTrace, Execution (X86Store.NativeStep cpu) (before.memory, (before.contexts cpu).2) nativeTrace
        (X86Store.frameReturn (restoreNative refreshed cpu used displacements cells).1 cpu
          (restoreNative refreshed cpu used displacements cells).2) := ⟨_, nativeRun⟩
    simpa only [restoredReturnState, X86Program.replace_context] using run
  · rw [framePC] at pc
    exact pc.trans returnSite
  · rw [owner] at popped
    exact popped
  · rw [owner] at code
    exact code.trans frameCode
  · exact finalActive.trans bodyActive
  · exact finalQueued.trans bodyQueued
  · exact finalOrigins.trans bodyOrigins
  · exact finalResident.trans bodyResident
  · rw [owner, framePC] at sourcePC
    exact sourcePC
  · exact finalRunning.trans owners


/-- Complete captured ordinary-frame roundtrip with actual all-CPU context
migrations on both sides of an original issuing-CPU publication event. Source
entry, saved frame, EXIT and destination owner are constructed. Every return
fetch derives from initial code bytes. One whole raw source program image and
the existing FieldJIT.ByteStep bind its records to the constructed source PC.
The field certificate fragment is aligned 64-bit accesses with all signed
16-bit offsets. Actual context-switch implementation, compiler/JIT
emission and instructions outside that fragment remain external obligations. -/
theorem captured_migrating_roundtrip {Context : Type} (schema : Schema) (live : Nat → Nat → Prop)
    (authority : Nat → Authority) (components : Replacement.InterleavedCalls.Components) (address : Provider → Entry → Nat)
    (selector : ScheduledSelection.State Context) (innerContext : Context) (before : Global) (cpu reader : Nat)
    (task : RuleSelection.Task) (entry : Entry) (provider : Provider) (offset : BitVec 32) (saved ret : NativeCells.Cell)
    (used : Fin 4 → Bool) (displacements : Fin (NativeFrameJIT.callees used).length → X86Load.Displacement)
    (cells : X86Load.Slot → NativeCells.Cell) (calleeProgram callerProgram : List FieldProgram.Instruction)
    (continuations : Nat → List Replacement.InterleavedCalls.Instruction) (callerContinuation : List Replacement.InterleavedCalls.Instruction)
    (function : Replacement.InterleavedCalls.Function) (freshStack : Nat → Nat)
    (entryAddress bodyAddress returnAddress : Nat → X86Immediate.Word) (regionCells : NativeCells.Cell → Prop)
    (sourceMemory : Bytes.Memory) (sourceProgram : Scalar.Program) (sourceBase encoded : Nat)
    (sourceCursors middleCursors afterCursors : Nat → Nat)
    {middle published after trace suffix}
    (certified : Replacement.InterleavedCalls.Certified (NativeCells.indexedSchema schema) authority components)
    (wf : RuleSelection.WellFormed selector)
    (typed : ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components selector.resource)
    (active : selector.active (selector.resource.running cpu) = some task)
    (selected : RuleSelection.resolve .live selector task entry = some provider)
    (related : FieldProgram.SchedulerRelated continuations selector.resource before)
    (ready : X86Program.GlobalReady FieldProgram.native before)
    (head : ((ThreadScheduling.view selector.resource).control cpu).code =
      .call (address provider entry) :: FieldProgram.code callerProgram callerContinuation)
    (found : components (address provider entry) = some function)
    (compiled : function.code = FieldProgram.code calleeProgram [.exit])
    (allocated : live (NativeCells.address saved).toNat function.stackTag)
    (nativeBase : Nat) (nativeArtifact : List Bytes.Byte)
    (nativeImage : Bytes.Image (NativeCells.cpuBytes before.memory cpu) nativeBase nativeArtifact)
    (nativeFits : nativeBase + nativeArtifact.length < 2^64)
    (callWindow : Bytes.Window nativeBase nativeArtifact (before.contexts cpu).2.pc.toNat (X86Control.callBytes offset))
    (callStack : (before.contexts cpu).2.registers X86Control.rsp - 8 = NativeCells.address ret)
    (headerStack : (before.contexts cpu).2.registers X86Control.rsp - 8 - 8 = NativeCells.address saved)
    (headerWindow : Bytes.Window nativeBase nativeArtifact (entryAddress (address provider entry)).toNat X86Store.headerBytes)
    (headerCode : ∀ index, index < 4 →
      regionCells ⟨(entryAddress (address provider entry) + BitVec.ofNat 64 index).toNat / 8,
        by have bound := (entryAddress (address provider entry) + BitVec.ofNat 64 index).isLt; omega⟩)
    (saveResolved : ∀ slot ∈ NativeFrameJIT.calleeSlots used displacements,
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers X86Control.rbp + slot.2.value =
        NativeCells.address (cells slot))
    (saveWindow : Bytes.Window nativeBase nativeArtifact (entryAddress (address provider entry) + 4).toNat
      (X86Program.bytes (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)))
    (saveCode : ∀ cell, X86Program.codeCells (entryAddress (address provider entry) + 4)
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) cell → regionCells cell)
    (prefixWriters : ∀ event ∈ prologueTrace before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells,
      ConcurrentFields.Written (fun point => Accepts live (NativeCells.indexedSchema schema point)) (some (NativeCells.logicalEvent event)))
    (callSite : (before.contexts cpu).2.pc + 5 + offset.signExtend 64 = entryAddress (address provider entry))
    (bodySite : (prologueNative before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells).2.pc =
      bodyAddress (address provider entry))
    (codeSafe : NativeCells.Protected regionCells before.memory)
    (prefixCodeWriters : ∀ event ∈ prologueTrace before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells,
      ConcurrentFields.Written (NativeCells.Away regionCells) (some (NativeCells.logicalEvent event)))
    (oldCode : ∀ cell, X86Program.globalCode FieldProgram.native before cell → regionCells cell)
    (calleeCode : ∀ cell, X86Program.codeCells (bodyAddress (address provider entry)) (calleeProgram.map FieldProgram.native) cell → regionCells cell)
    (bodyWindow : Bytes.Window nativeBase nativeArtifact (bodyAddress (address provider entry)).toNat
      (X86Program.bytes (calleeProgram.map FieldProgram.native)))
    (bodySeparate : X86Program.Separated (bodyAddress (address provider entry)) (calleeProgram.map FieldProgram.native))
    (sourcePositions : ∀ other, sourceCursors other = sourceBase + 8 *
      (if other = cpu then address provider entry else (selector.resource.threads (selector.resource.running other)).control.pc))
    (sourceCoverage : ∀ other,
      (if other = cpu then address provider entry else (selector.resource.threads (selector.resource.running other)).control.pc) +
      (if other = cpu then calleeProgram.length else (before.contexts other).1.length) ≤ sourceProgram.length)
    (body : Execution (FieldJIT.ByteStep sourceMemory schema live)
      (sourceCursors, prologueGlobal before cpu offset saved ret (NativeFrameJIT.calleeSlots used displacements) cells calleeProgram)
      trace (middleCursors, middle))
    (fence : X86TSO.Step middle.memory (some (.fence cpu)) published)
    (later : Execution (FieldJIT.ByteStep sourceMemory schema live)
      (middleCursors, {middle with memory := published}) suffix (afterCursors, after))
    (arrived : reader = X86Program.destination suffix (X86Program.destination trace cpu))
    (done : (after.contexts reader).1 = [])
    (bodyCodeWriters : ∀ event ∈ trace ++ [.memory (.fence cpu)] ++ suffix,
      ConcurrentFields.Written (NativeCells.Away regionCells) ((X86Program.memoryLabel (some event)).map NativeCells.logicalEvent))
    (slotSafe : NativeCells.OtherProtected (X86Store.frameCells saved ret) cpu before.memory)
    (consistent : ∀ one ∈ NativeFrameJIT.calleeSlots used displacements, ∀ two ∈ NativeFrameJIT.calleeSlots used displacements,
      cells one = cells two → (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers one.1 =
        (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).2.registers two.1)
    (calleeSafe : NativeCells.OtherProtected (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells) cpu
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret).1)
    (calleeWriters : ∀ event ∈ X86Program.scheduledMemoryTrace trace ++ X86Program.scheduledMemoryTrace suffix,
      ConcurrentFields.Written (NativeCells.Away (X86Saved.region (NativeFrameJIT.calleeSlots used displacements) cells))
        (some (NativeCells.logicalEvent event)))
    (frameUntouched : ∀ instruction ∈ calleeProgram.map FieldProgram.native, X86Saved.Unwritten X86Control.rbp instruction)
    (unusedUntouched : ∀ register : Fin 11, 6 ≤ register.val → register.val < 10 →
      ImmediateJIT.registerMap register ∉ NativeFrameJIT.callees used →
      ∀ instruction ∈ calleeProgram.map FieldProgram.native, X86Saved.Unwritten (ImmediateJIT.registerMap register) instruction)
    (restoreWindow : Bytes.Window nativeBase nativeArtifact
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length).toNat
      (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)))
    (restoreSeparate : X86Program.Separated
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells))
    (restoreCode : ∀ cell, X86Program.codeCells
      (bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)
      (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells) cell → regionCells cell)
    (slotWriters : ∀ event ∈ X86Program.trace cpu
      (X86Saved.stores X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
      (X86Store.callFrame before.memory cpu (before.contexts cpu).2 offset saved ret) ++ X86Program.scheduledMemoryTrace trace ++
        X86Program.scheduledMemoryTrace suffix,
      ConcurrentFields.Written (NativeCells.Away (X86Store.frameCells saved ret)) (some (NativeCells.logicalEvent event)))
    (epilogueWindow : Bytes.Window nativeBase nativeArtifact
      ((bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) +
        BitVec.ofNat 64 (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length).toNat
      [0xc9, 0xc3])
    (epilogueCode : ∀ byteAddress : X86Immediate.Word,
      (∃ index < 2, byteAddress = ((bodyAddress (address provider entry) +
        BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) + BitVec.ofNat 64
        (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length) +
        BitVec.ofNat 64 index) → regionCells ⟨byteAddress.toNat / 8, by have bound := byteAddress.isLt; omega⟩)
    (callerCode : ∀ cell, X86Program.codeCells ((before.contexts cpu).2.pc + 5) (callerProgram.map FieldProgram.native) cell → regionCells cell)
    (callerWindow : Bytes.Window nativeBase nativeArtifact ((before.contexts cpu).2.pc + 5).toNat
      (X86Program.bytes (callerProgram.map FieldProgram.native)))
    (callerSeparate : X86Program.Separated ((before.contexts cpu).2.pc + 5) (callerProgram.map FieldProgram.native))
    (returnSite : returnAddress ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1) = (before.contexts cpu).2.pc + 5)
    (sourceImage : Scalar.Image sourceMemory sourceBase sourceProgram)
    (sourceValid : ∀ raw ∈ sourceProgram, Scalar.Encodable raw)
    (sourceCallAt : sourceProgram[(selector.resource.threads (selector.resource.running cpu)).control.pc]? =
      some (TypedCalls.callInstruction encoded))
    (sourceCallTarget : Int.ofNat ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1) +
      TypedCalls.signedImmediate encoded = Int.ofNat (address provider entry))
    (sourceExitAt : sourceProgram[address provider entry + calleeProgram.length]? = some Scalar.exit) :
    let slots := NativeFrameJIT.calleeSlots used displacements
    let nativeFinal := restoredReturnState after reader callerProgram used displacements cells
    let returnTrace := X86Program.trace reader (X86Saved.loads X86Control.rbp slots cells)
      (after.memory, (after.contexts reader).2) ++
      [.load reader saved ((before.contexts cpu).2.registers X86Control.rbp), .load reader ret ((before.contexts cpu).2.pc + 5)]
    ∃ final sourceTrace,
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector sourceTrace final ∧
      Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector sourceTrace final ∧
      Execution (X86Store.NativeStep cpu) (before.memory, (before.contexts cpu).2)
        (prologueTrace before cpu offset saved ret slots cells) (prologueNative before cpu offset saved ret slots cells) ∧
      Execution X86TSO.Step before.memory
        (prologueTrace before cpu offset saved ret slots cells ++
          X86Program.scheduledMemoryTrace (trace ++ [.memory (.fence cpu)] ++ suffix) ++ returnTrace) nativeFinal.memory ∧
      Execution (X86Store.NativeStep reader) (after.memory, (after.contexts reader).2) returnTrace
        (nativeFinal.memory, (nativeFinal.contexts reader).2) ∧
      RuleSelection.WellFormed final ∧ ThreadScheduling.WellFormed (NativeCells.indexedSchema schema) live authority components final.resource ∧
      FieldProgram.SchedulerRelated (put continuations (selector.resource.running cpu) callerContinuation) final.resource nativeFinal ∧
      X86Program.GlobalReady FieldProgram.native nativeFinal ∧ NativeCells.Protected regionCells nativeFinal.memory ∧
      (nativeFinal.contexts reader).2.pc = (before.contexts cpu).2.pc + 5 ∧
      (nativeFinal.contexts reader).2.registers X86Control.rbp = (before.contexts cpu).2.registers X86Control.rbp ∧
      (nativeFinal.contexts reader).2.registers X86Control.rsp = (before.contexts cpu).2.registers X86Control.rsp ∧
      (final.resource.threads (selector.resource.running cpu)).control.frames = (selector.resource.threads (selector.resource.running cpu)).control.frames ∧
      (final.resource.threads (selector.resource.running cpu)).control.code = FieldProgram.code callerProgram callerContinuation ∧
      final.active = put selector.active (selector.resource.running cpu) (some {task with localState := task.localState + 1}) ∧
      final.queued = selector.queued ∧ final.origins = selector.origins ∧ final.resident = selector.resident ∧
      (final.resource.threads (selector.resource.running cpu)).control.pc =
        (selector.resource.threads (selector.resource.running cpu)).control.pc + 1 ∧
      final.resource.running reader = selector.resource.running cpu ∧
      ∃ (sourceEntry sourceEnd : ScheduledSelection.State Context) (sourceBodyTrace : List ThreadScheduling.Observation),
        sourceTrace = prologueDispatchTrace address selector cpu task entry provider (prologueTrace before cpu offset saved ret slots cells) ++
          sourceBodyTrace.map ScheduledSelection.Observation.machine ++
          [.machine (.program (selector.resource.running cpu)
            (.exit reader ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1)))] ∧
        FieldProgram.TraceMatches (trace ++ [.memory (.fence cpu)] ++ suffix) sourceBodyTrace ∧
        FieldJIT.Positioned (fun _ => sourceBase) sourceEnd.resource (afterCursors, after) ∧
        FieldJIT.ImageWindow sourceBase sourceProgram.length (afterCursors, after) ∧
        (∀ (current : FieldJIT.Located) (prefixEvents : List X86Program.ScheduledEvent) (other : Nat),
          Execution (FieldJIT.ByteStep sourceMemory schema live)
            (sourceCursors, prologueGlobal before cpu offset saved ret slots cells calleeProgram) prefixEvents current →
          (current.2.contexts other).1 ≠ [] →
          ∃ index raw, index < sourceProgram.length ∧ current.1 other = sourceBase + 8 * index ∧
            sourceProgram[index]? = some raw ∧ Scalar.Fetched sourceMemory (current.1 other) raw ∧
            Scalar.instructionAt sourceMemory (current.1 other) = raw) ∧
        afterCursors reader = sourceBase + 8 * (address provider entry + calleeProgram.length) ∧
        Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) selector
          (prologueDispatchTrace address selector cpu task entry provider (prologueTrace before cpu offset saved ret slots cells)) sourceEntry ∧
        Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) selector
          (prologueDispatchTrace address selector cpu task entry provider (prologueTrace before cpu offset saved ret slots cells)) sourceEntry ∧
        Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live) sourceEntry
          (sourceBodyTrace.map ScheduledSelection.Observation.machine) sourceEnd ∧
        Execution (ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed) sourceEntry
          (sourceBodyTrace.map ScheduledSelection.Observation.machine) sourceEnd ∧
        ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .live sourceEnd
          (some (.machine (.program (selector.resource.running cpu)
            (.exit reader ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1))))) final ∧
        ScheduledSelection.Step (NativeCells.indexedSchema schema) live components address .fixed sourceEnd
          (some (.machine (.program (selector.resource.running cpu)
            (.exit reader ((selector.resource.threads (selector.resource.running cpu)).control.pc + 1))))) final ∧
        (Replacement.InterleavedCalls.native (ThreadScheduling.view sourceEnd.resource) reader).pc =
          address provider entry + calleeProgram.length ∧
        TypedCalls.callTick (Scalar.instructionAt sourceMemory
            (sourceBase + 8 * (selector.resource.threads (selector.resource.running cpu)).control.pc))
          (NativeCells.address saved).toNat freshStack
          (Replacement.InterleavedCalls.native (ThreadScheduling.view
            {selector.resource with shared := NativeCells.logical (prologueNative before cpu offset saved ret slots cells).1}) cpu) =
          some (Replacement.InterleavedCalls.native (ThreadScheduling.view sourceEntry.resource) cpu) ∧
        TypedCalls.exitTick (Scalar.instructionAt sourceMemory (sourceBase + 8 * (address provider entry + calleeProgram.length)))
          (Replacement.InterleavedCalls.native (ThreadScheduling.view sourceEnd.resource) reader) =
          some (Replacement.InterleavedCalls.native (ThreadScheduling.view final.resource) reader) := by
  let slots := NativeFrameJIT.calleeSlots used displacements
  have callFetched : X86Control.FetchedCall (X86Store.view before.memory cpu (before.contexts cpu).2) offset :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu (before.contexts cpu).2)
      nativeBase nativeArtifact _ nativeImage nativeFits callWindow
  have initialHeader : X86Store.HeaderFetched (X86Store.view before.memory cpu
      {(before.contexts cpu).2 with pc := entryAddress (address provider entry)}) :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu {(before.contexts cpu).2 with pc := entryAddress (address provider entry)})
      nativeBase nativeArtifact _ nativeImage nativeFits headerWindow
  obtain ⟨initialSave, initialSaveFits⟩ := X86Program.artifact_image cpu (X86Saved.stores X86Control.rbp slots cells)
    (before.memory, {(before.contexts cpu).2 with pc := entryAddress (address provider entry) + 4})
    nativeBase nativeArtifact nativeImage nativeFits saveWindow
  obtain ⟨bodyImage, bodyFits⟩ := X86Program.artifact_image cpu (calleeProgram.map FieldProgram.native)
    (before.memory, {(before.contexts cpu).2 with pc := bodyAddress (address provider entry)})
    nativeBase nativeArtifact nativeImage nativeFits bodyWindow
  obtain ⟨restoreImage, restoreFits⟩ := X86Program.artifact_image cpu (X86Saved.loads X86Control.rbp slots cells)
    (before.memory, {(before.contexts cpu).2 with pc := (bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)})
    nativeBase nativeArtifact nativeImage nativeFits restoreWindow
  obtain ⟨callerImage, callerFits⟩ := X86Program.artifact_image cpu (callerProgram.map FieldProgram.native)
    (before.memory, {(before.contexts cpu).2 with pc := (before.contexts cpu).2.pc + 5})
    nativeBase nativeArtifact nativeImage nativeFits callerWindow
  let epilogueContext := {(before.contexts cpu).2 with pc :=
    ((bodyAddress (address provider entry) + BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) +
      BitVec.ofNat 64 (X86Program.bytes (X86Saved.loads X86Control.rbp slots cells)).length)}
  have epilogueOnCPU : X86Store.ReturnFetched (X86Store.view before.memory cpu epilogueContext) :=
    X86Immediate.artifact_fetched (X86Store.view before.memory cpu epilogueContext)
      nativeBase nativeArtifact _ nativeImage nativeFits epilogueWindow
  have epilogueImage : X86Store.ReturnFetched (X86Store.view before.memory reader epilogueContext) := by
    intro index small
    change NativeCells.cpuBytes before.memory reader (epilogueContext.pc + BitVec.ofNat 64 index).toNat = _
    rw [NativeCells.protected_bytes_cpu regionCells before.memory reader cpu _
      (epilogueContext.pc + BitVec.ofNat 64 index).isLt codeSafe (epilogueCode _ ⟨index, small, rfl⟩)]
    exact epilogueOnCPU index small
  obtain ⟨headerImage, headerSeparate, saveImage, saveFits, saveSeparate⟩ :=
    prologue_initial_images before cpu offset saved ret slots cells (entryAddress (address provider entry)) regionCells
      callSite codeSafe prefixCodeWriters initialHeader headerCode initialSave initialSaveFits saveCode
  let entered := prologueGlobal before cpu offset saved ret slots cells calleeProgram
  let fullTrace := trace ++ [.memory (.fence cpu)] ++ suffix
  have sourceWidth : encoded < 2^32 :=
    (sourceValid _ (List.mem_of_getElem? sourceCallAt)).2.2.2.2.2
  have sourceCallImage := Scalar.image_fetched_index sourceMemory sourceBase sourceProgram _ _ sourceImage sourceCallAt
  have sourceExitImage := Scalar.image_fetched_index sourceMemory sourceBase sourceProgram _ _ sourceImage sourceExitAt
  have initialWindow : FieldJIT.ImageWindow sourceBase sourceProgram.length (sourceCursors, entered) := by
    intro other
    refine ⟨(if other = cpu then address provider entry else (selector.resource.threads (selector.resource.running other)).control.pc),
      sourcePositions other, ?_⟩
    by_cases same : other = cpu
    · subst other
      simpa only [entered, prologueGlobal, X86Program.replace_context, if_pos rfl] using sourceCoverage cpu
    · simpa only [entered, prologueGlobal, X86Program.replace_other _ _ other _ _ same, if_neg same] using sourceCoverage other
  have fenceStep : FieldJIT.ByteStep sourceMemory schema live (middleCursors, middle)
      (some (.memory (.fence cpu))) (middleCursors, {middle with memory := published}) :=
    FieldJIT.ByteStep.environment (memory := sourceMemory) (schema := schema) (live := live)
      (middleCursors, middle) published (some (.fence cpu)) fence (by trivial) (by trivial)
  have fullByteBody : Execution (FieldJIT.ByteStep sourceMemory schema live)
      (sourceCursors, entered) fullTrace (afterCursors, after) := by
    simpa only [entered, fullTrace, slots, Option.toList, List.append_assoc] using body.append (Execution.cons fenceStep later)
  have erasedBody := FieldJIT.erase_execution (FieldJIT.byte_execution fullByteBody)
  have fullBody : Execution (X86Program.ScheduledStep FieldProgram.native) entered fullTrace after := erasedBody.1
  have firstErased := FieldJIT.erase_execution (FieldJIT.byte_execution body)
  have laterErased := FieldJIT.erase_execution (FieldJIT.byte_execution later)
  have readerRoute : reader = X86Program.destination fullTrace cpu := by
    dsimp only [fullTrace]
    rw [X86Program.destination_append, X86Program.destination_append]
    exact arrived
  obtain ⟨entryState, nativePrefix, entryLive, entryFixed, _, _, entryRelated, entryReady, _, _, _, _, _, _, _, _,
    frame, _, frameRegisters, frameCode, framePC, callBytes, entryPCs, bodies⟩ :=
    captured_prologue schema live authority components address selector innerContext before cpu task entry provider offset saved ret slots cells
      function (FieldProgram.code callerProgram callerContinuation) freshStack entryAddress bodyAddress calleeProgram continuations [.exit] regionCells
      certified wf typed active selected related ready head found compiled allocated callFetched callStack headerStack headerImage headerSeparate
      saveResolved saveImage saveFits saveSeparate prefixWriters callSite bodySite codeSafe prefixCodeWriters oldCode calleeCode bodyImage bodyFits bodySeparate
  obtain ⟨bodyState, bodySourceTrace, bodyLive, bodyFixed, _, bodyMatches, bodyRelated, bodyWF, bodyTyped, bodyReady, _, bodySafe, bodyMemory, frames,
    bodyActive, bodyQueued, bodyOrigins, bodyResident, bodyCode, _, bodyOwner, _, bodySegmentLive, bodySegmentFixed, bodyPosition⟩ :=
    bodies after fullTrace fullBody erasedBody.2 bodyCodeWriters
  have initialPositions : FieldJIT.Positioned (fun _ => sourceBase) entryState.resource (sourceCursors, entered) := by
    intro other
    change sourceCursors other = sourceBase + 8 * (entryState.resource.threads (entryState.resource.running other)).control.pc
    rw [entryPCs other]
    exact sourcePositions other
  have sourceBody := ScheduledSelection.scheduler_execution bodySegmentLive
  rw [ScheduledSelection.scheduler_machine_trace] at sourceBody
  have bodyPositions := FieldJIT.byte_execution_positions fullByteBody entryState.resource bodyState.resource
    (put continuations (selector.resource.running cpu) [.exit]) sourceBody bodyMatches entryRelated bodyRelated
    (fun _ => sourceBase) initialPositions
  have owner : bodyState.resource.running reader = selector.resource.running cpu := by
    rw [readerRoute]
    exact bodyOwner
  have sourceExit : ((ThreadScheduling.view bodyState.resource).control reader).code = [.exit] := by
    change (bodyState.resource.threads (bodyState.resource.running reader)).control.code = _
    rw [owner]
    exact bodyCode reader owner done
  have sourceExitPC : (bodyState.resource.threads (selector.resource.running cpu)).control.pc =
      address provider entry + calleeProgram.length := by
    have code := bodyCode reader owner done
    rw [code] at bodyPosition
    simp only [FieldProgram.code, List.length_append, List.length_map, List.length_cons, List.length_nil] at bodyPosition
    omega
  have decodedCall := callBytes sourceMemory sourceBase encoded sourceWidth sourceCallImage sourceCallTarget
  have sourceFrames : ((ThreadScheduling.view bodyState.resource).control reader).frames =
      frame :: (selector.resource.threads (selector.resource.running cpu)).control.frames := by
    change (bodyState.resource.threads (bodyState.resource.running reader)).control.frames = _
    rw [owner]
    exact frames
  have entryCoverage : ∀ cell, X86Program.globalCode FieldProgram.native entered cell → regionCells cell := by
    rintro cell ⟨other, inside⟩
    by_cases same : other = cpu
    · subst other
      have actualCode : X86Program.codeCells (prologueNative before cpu offset saved ret slots cells).2.pc (calleeProgram.map FieldProgram.native) cell := by
        simpa only [entered, prologueGlobal, X86Program.replace_context] using inside
      rw [bodySite] at actualCode
      exact calleeCode cell actualCode
    · apply oldCode cell
      refine ⟨other, ?_⟩
      simpa only [entered, prologueGlobal, X86Program.replace_other _ _ other _ _ same] using inside
  have finalCoverage : ∀ cell, X86Program.globalCode FieldProgram.native after cell → regionCells cell := by
    intro cell inside
    exact entryCoverage cell (X86Program.scheduled_code_execution entryReady fullBody cell inside)
  have completedPC : (after.contexts reader).2.pc = bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length := by
    have completed : (after.contexts (X86Program.destination fullTrace cpu)).1 = [] := by rw [← readerRoute]; exact done
    have actualPC := X86Program.scheduled_completed_pc entryReady fullBody cpu completed
    simp only [prologueGlobal, X86Program.replace_context] at actualPC
    rw [← readerRoute, bodySite] at actualPC
    exact actualPC
  have restoreAfter := X86Program.protected_image regionCells before.memory after.memory cpu reader
    (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)
    {(before.contexts cpu).2 with pc := (bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length)}
    restoreImage restoreFits restoreCode codeSafe bodySafe bodyMemory
  have epilogueAfter := X86Store.protected_return_image regionCells before.memory after.memory reader
    {(before.contexts cpu).2 with pc := ((bodyAddress (address provider entry) +
      BitVec.ofNat 64 (X86Program.bytes (calleeProgram.map FieldProgram.native)).length) + BitVec.ofNat 64
      (X86Program.bytes (X86Saved.loads X86Control.rbp (NativeFrameJIT.calleeSlots used displacements) cells)).length)}
    epilogueImage (fun index small => epilogueCode _ ⟨index, small, rfl⟩) codeSafe bodySafe bodyMemory
  have callerAfter := X86Program.protected_image regionCells before.memory after.memory cpu reader
    (callerProgram.map FieldProgram.native) {(before.contexts cpu).2 with pc := (before.contexts cpu).2.pc + 5}
    callerImage callerFits callerCode codeSafe bodySafe bodyMemory
  obtain ⟨final, _, physicalRun, nativeSuffix, exitLive, exitFixed, finalWF, finalTyped, finalRelated, finalReady, finalSafe, pc, rbp, rsp,
    popped, code, finalActive, finalQueued, finalOrigins, finalResident, sourcePC, finalRunning⟩ :=
    captured_migrating_return schema live authority components address bodyState after before cpu reader before.memory (before.contexts cpu).2
      offset saved ret frame (selector.resource.threads (selector.resource.running cpu)).control.frames [] returnAddress callerProgram calleeProgram
      (put continuations (selector.resource.running cpu) [.exit]) callerContinuation regionCells used displacements cells
      certified bodyWF bodyTyped bodyRelated bodyReady sourceExit sourceFrames frameRegisters frameCode (by rw [framePC]; exact returnSite)
      callFetched callStack headerStack headerImage headerSeparate slotSafe consistent saveResolved calleeSafe saveImage saveFits saveSeparate
      entryReady firstErased.1 fence laterErased.1 arrived calleeWriters slotWriters
      (fun instruction member => frameUntouched _ (List.mem_map.mpr ⟨instruction, member, rfl⟩))
      (fun register lower upper unused instruction member => unusedUntouched register lower upper unused _ (List.mem_map.mpr ⟨instruction, member, rfl⟩))
      (by intro index small; change NativeCells.cpuBytes after.memory reader ((after.contexts reader).2.pc.toNat + index) = _
          rw [completedPC]; exact restoreAfter index small)
      (by rw [completedPC]; exact restoreFits) (by rw [completedPC]; exact restoreSeparate)
      (by intro index small; change NativeCells.cpuBytes after.memory reader (((after.contexts reader).2.pc + _) + BitVec.ofNat 64 index).toNat = _
          rw [completedPC]; exact epilogueAfter index small)
      bodySafe finalCoverage callerCode (by intro index small; exact callerAfter index small) callerFits callerSeparate
  have decodedExit : TypedCalls.exitTick
      (Scalar.instructionAt sourceMemory (sourceBase + 8 * (address provider entry + calleeProgram.length)))
      (Replacement.InterleavedCalls.native (ThreadScheduling.view bodyState.resource) reader) =
      some (Replacement.InterleavedCalls.native (ThreadScheduling.view final.resource) reader) := by
    have fetchedEnd : Scalar.Fetched sourceMemory
        (sourceBase + 8 * (bodyState.resource.threads (bodyState.resource.running reader)).control.pc) Scalar.exit := by
      rw [owner, sourceExitPC]
      exact sourceExitImage
    rcases ScheduledSelection.scheduler_step exitLive with idle | action
    · cases idle.1
    · have effect := InterleavedCalls.fetched_thread_exit action sourceMemory sourceBase fetchedEnd
      rw [owner, sourceExitPC] at effect
      exact effect
  have updatedContinuations : put (put continuations (selector.resource.running cpu) [.exit])
      (bodyState.resource.running reader) callerContinuation = put continuations (selector.resource.running cpu) callerContinuation := by
    rw [owner]
    funext thread
    by_cases same : thread = selector.resource.running cpu <;> simp [put, same]
  rw [updatedContinuations] at finalRelated
  let finalTrace := prologueDispatchTrace address selector cpu task entry provider (prologueTrace before cpu offset saved ret slots cells) ++
    bodySourceTrace.map ScheduledSelection.Observation.machine ++
    [.machine (.program (selector.resource.running cpu) (.exit reader frame.native.returnPC))]
  refine ⟨final, finalTrace, ?_, ?_, nativePrefix, ?_, ?_, finalWF, finalTyped, finalRelated, finalReady, finalSafe,
    ?_, rbp, rsp, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · exact bodyLive.append (Execution.cons (by simpa only [owner] using exitLive) (Execution.nil _))
  · exact bodyFixed.append (Execution.cons (by simpa only [owner] using exitFixed) (Execution.nil _))
  · simpa [prologueTrace, X86Program.scheduledMemoryTrace, X86Program.memoryLabel, List.append_assoc] using physicalRun
  · simpa only [restoredReturnState, X86Program.replace_context] using nativeSuffix
  · rw [framePC] at pc
    exact pc.trans returnSite
  · rw [owner] at popped
    exact popped
  · rw [owner] at code
    exact code.trans frameCode
  · exact finalActive.trans bodyActive
  · exact finalQueued.trans bodyQueued
  · exact finalOrigins.trans bodyOrigins
  · exact finalResident.trans bodyResident
  · rw [owner, framePC] at sourcePC
    exact sourcePC
  · exact (congrFun finalRunning reader).trans owner
  · refine ⟨entryState, bodyState, bodySourceTrace, ?_, bodyMatches, bodyPositions,
      FieldJIT.image_window_execution sourceBase sourceProgram.length fullByteBody initialWindow, ?_, ?_,
      entryLive, entryFixed, bodySegmentLive, bodySegmentFixed, ?_, ?_, ?_, decodedCall, decodedExit⟩
    · simp only [finalTrace, framePC, slots]
    · intro current prefixEvents other prefixRun remaining
      exact FieldJIT.image_window_instruction sourceMemory sourceBase sourceProgram sourceImage sourceValid current
        (FieldJIT.image_window_execution sourceBase sourceProgram.length prefixRun initialWindow) other remaining
    · have positioned := bodyPositions reader
      change afterCursors reader = sourceBase + 8 * (bodyState.resource.threads (bodyState.resource.running reader)).control.pc at positioned
      rw [owner, sourceExitPC] at positioned
      exact positioned
    · simpa only [owner, framePC] using exitLive
    · simpa only [owner, framePC] using exitFixed
    · change (bodyState.resource.threads (bodyState.resource.running reader)).control.pc = _
      rw [owner]
      exact sourceExitPC

end Replacement.EBPFOS.FrameRoundTrip

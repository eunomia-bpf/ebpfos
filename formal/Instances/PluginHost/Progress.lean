import Instances.PluginHost.Evolution

namespace Replacement.Plugin.Progress

open Replacement.Plugin.Objects

def base : Evolution.Machine := Evolving.bothLoaded
def invariants : RepresentationInvariants := Evolving.invariants
def request : SwitchRequest := Evolution.invocation (.process 0) factoryPatch checkpoint.scopeOk
def preparedRequest : SwitchRequest := { request with remaining := [] }
def invoked := Evolution.requestOnly base (put base.requests 7 (some request))
def prepared := Evolution.requestOnly invoked (put invoked.requests 7 (some preparedRequest))
def read : Evolution.Machine := { prepared with system := Evolving.afterRead.system }
def aborted := Evolution.requestOnly read (put read.requests 7 (some { preparedRequest with outcome := some false }))
def responded := Evolution.requestOnly aborted (put aborted.requests 7 none)
def reused := Evolution.requestOnly responded (put responded.requests 7 (some request))

theorem base_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout base :=
  Evolving.new_code_during_old_call.2.2.2.2.2.2

private theorem invoke : Evolution.PrivateStep scopeCertificate invariants expectedLayout [] base
    (some (.switching (.invoke 7 (.process 0)))) invoked :=
  Evolution.invoke_available scopeCertificate invariants expectedLayout [] base base_wellFormed 7
    (.process 0) factoryPatch rfl checkpoint.scopeOk

private theorem preparePrivate : Evolution.PrivateStep scopeCertificate invariants expectedLayout [] invoked none prepared :=
  Evolution.private_protocol scopeCertificate invariants expectedLayout [] invoked
    (Evolution.preservation base_wellFormed invoke.actual.actual) (put invoked.requests 7 (some preparedRequest)) none
    (SwitchStep.prepare (Evolution.switches invoked) 7 request ⟨factoryKey, some ⟨0, 2⟩⟩ []
      (by simp [invoked, Evolution.requestOnly, Evolution.switches, put]) rfl rfl)

theorem prepare_work : Evolution.WorkStep scopeCertificate invariants expectedLayout [] 7 invoked none prepared :=
  .prepare invoked prepared request ⟨factoryKey, some ⟨0, 2⟩⟩ []
    (by simp [invoked, Evolution.requestOnly, put]) rfl rfl
    (by simp [prepared, preparedRequest, Evolution.requestOnly, put]) preparePrivate.actual

private theorem prepared_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout prepared :=
  Evolution.preservation (Evolution.preservation base_wellFormed invoke.actual.actual) preparePrivate.actual.actual

/-- This foreign step is the old object's real direct read, not an idle
placeholder. It leaves the controller request unchanged. -/
theorem foreign_read : Evolution.RetainedStep scopeCertificate invariants expectedLayout [] prepared
    (some (.operation (.action 0 (.object 10) 0 ⟨10, 1⟩ (.read 40) 11))) read := by
  have afterWF := Evolution.preservation base_wellFormed Evolving.old_read_after_admission
  refine ⟨Evolution.Step.operate (invariants := invariants) (layout := expectedLayout) prepared read
    (some (.action 0 (.object 10) 0 ⟨10, 1⟩ (.read 40) 11)) ?_ rfl rfl []
    (by simp [Evolution.ObjectPatch]) rfl ?_ afterWF.scope afterWF.published, .keep _⟩
  · exact Evolution.system_step Evolving.old_read_after_admission
  · intro id descriptor present absent
    change Evolving.bothLoaded.system.world.objects id = some descriptor at present
    change Evolving.bothLoaded.system.world.objects id = none at absent
    rw [absent] at present
    contradiction

private theorem read_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout read :=
  Evolution.preservation prepared_wellFormed foreign_read.actual

private theorem abortPrivate : Evolution.PrivateStep scopeCertificate invariants expectedLayout [] read none aborted :=
  Evolution.private_protocol scopeCertificate invariants expectedLayout [] read read_wellFormed
    (put read.requests 7 (some { preparedRequest with outcome := some false })) none
    (SwitchStep.abort (Evolution.switches read) 7 preparedRequest
      (by simp [read, prepared, Evolution.requestOnly, Evolution.switches, put]) rfl)

theorem abort_work : Evolution.WorkStep scopeCertificate invariants expectedLayout [] 7 read none aborted :=
  .abort read aborted preparedRequest (by simp [read, prepared, Evolution.requestOnly, put]) rfl
    (by simp [aborted, Evolution.requestOnly, put]) abortPrivate.actual

private theorem aborted_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout aborted :=
  Evolution.preservation read_wellFormed abortPrivate.actual.actual

private theorem respondPrivate : Evolution.PrivateStep scopeCertificate invariants expectedLayout [] aborted
    (some (.switching (.response 7 false))) responded :=
  Evolution.respond_available scopeCertificate invariants expectedLayout [] aborted aborted_wellFormed 7
    { preparedRequest with outcome := some false } false (by simp [aborted, Evolution.requestOnly, put]) rfl

theorem respond_work : Evolution.WorkStep scopeCertificate invariants expectedLayout [] 7 aborted
    (some (.switching (.response 7 false))) responded :=
  .respond aborted responded { preparedRequest with outcome := some false } false
    (by simp [aborted, Evolution.requestOnly, put]) rfl
    (by simp [responded, Evolution.requestOnly, put]) respondPrivate.actual

private theorem responded_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout responded :=
  Evolution.preservation aborted_wellFormed respondPrivate.actual.actual

private theorem reinvoke : Evolution.PrivateStep scopeCertificate invariants expectedLayout [] responded
    (some (.switching (.invoke 7 (.process 0)))) reused :=
  Evolution.invoke_available scopeCertificate invariants expectedLayout [] responded responded_wellFormed 7
    (.process 0) factoryPatch (by simp [responded, Evolution.requestOnly, put]) checkpoint.scopeOk

private theorem reused_wellFormed : Evolution.WellFormed scopeCertificate invariants expectedLayout reused :=
  Evolution.preservation responded_wellFormed reinvoke.actual.actual

def states : Nat → Evolution.Response.Watch
  | 0 => ⟨invoked, false⟩
  | 1 => ⟨prepared, false⟩
  | 2 => ⟨read, false⟩
  | 3 => ⟨aborted, false⟩
  | 4 => ⟨responded, true⟩
  | _ + 5 => ⟨reused, true⟩

def labels : Nat → Option RunningObservation
  | 1 => some (.operation (.action 0 (.object 10) 0 ⟨10, 1⟩ (.read 40) 11))
  | 3 => some (.switching (.response 7 false))
  | 4 => some (.switching (.invoke 7 (.process 0)))
  | _ => none

theorem interleaved_run : Run (Evolution.Response.Step scopeCertificate invariants expectedLayout [] 7) states labels := by
  intro n
  cases n with
  | zero => exact .work ⟨invoked, false⟩ prepared none rfl prepare_work
  | succ n => cases n with
    | zero => exact .foreign ⟨prepared, false⟩ read _ rfl foreign_read rfl
    | succ n => cases n with
      | zero => exact .work ⟨read, false⟩ aborted none rfl abort_work
      | succ n => cases n with
        | zero => exact .work ⟨aborted, false⟩ responded _ rfl respond_work
        | succ n => cases n with
          | zero => exact .later ⟨responded, true⟩ reused _ rfl reinvoke.actual
          | succ n => exact .later ⟨reused, true⟩ reused none rfl (EvolutionTrust.idle reused_wellFormed)

theorem bounded_turns : FairProgress.BoundedTurns (fun n => Evolution.Response.fuel (states n) 7)
    (Evolution.Response.Productive scopeCertificate invariants expectedLayout [] 7 states labels) 2 := by
  intro n pending
  cases n with
  | zero => exact ⟨0, by omega, by omega, rfl, prepare_work⟩
  | succ n => cases n with
    | zero => exact ⟨2, by omega, by omega, rfl, abort_work⟩
    | succ n => cases n with
      | zero => exact ⟨2, by omega, by omega, rfl, abort_work⟩
      | succ n => cases n with
        | zero => exact ⟨3, by omega, by omega, rfl, respond_work⟩
        | succ n => cases n with
          | zero => simp [states, Evolution.Response.fuel] at pending
          | succ n => simp [states, Evolution.Response.fuel] at pending

theorem observed_abort_with_reuse :
    (∃ turn decision, turn < 6 ∧ labels turn = some (.switching (.response 7 decision))) ∧
    (states 5).completed = true ∧ (states 5).running.requests 7 = some request ∧
    (states 4).running.system.world.machine.threads 0 =
      some ⟨.object 10, .objectCall, [0], first.machine.bindings, 11⟩ ∧
    (states 4).running.system.world.machine.heap 40 = 11 := by
  have response := Evolution.Response.bounded_response states labels 2 rfl
    (by simp [states, invoked, Evolution.requestOnly, put]) interleaved_run bounded_turns
  refine ⟨?_, rfl, ?_, rfl, rfl⟩
  · simpa [states, invoked, request, Evolution.invocation, factoryPatch, Evolution.workFuel, Evolution.requestOnly, put] using response
  · simp [states, reused, Evolution.requestOnly, put]

end Replacement.Plugin.Progress

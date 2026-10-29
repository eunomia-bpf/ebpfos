import Core.EvolvingByteReturn
import Instances.RollingUpgrade.Words

namespace Replacement.Rolling.ByteEpoch

/-- Local decoded payloads survive a stopped format transfer. Remote storage,
delivery and request-version semantics remain the separate rolling model. -/
theorem retained_payload (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (cell : Nat) :
    format.decode (WordMemory.view (EvolvingBytes.migrate s format).bytes) cell =
      s.format.decode (WordMemory.view s.bytes) cell :=
  congrArg (fun world => world.running.system.world.machine.heap cell) (EvolvingBytes.migration_preserves_state s format defaults)

theorem current_payload_return (s : EvolvingBytes.World) (format : EvolutionMemory.Format)
    (defaults : EvolvingBytes.DefaultsFit format) (original : EvolvingBytes.DefaultsFit s.format) :
    EvolvingBytes.project (EvolvingBytes.migrate (EvolvingBytes.migrate s format) s.format) = EvolvingBytes.project s :=
  EvolvingBytes.representation_return s format defaults original

end Replacement.Rolling.ByteEpoch

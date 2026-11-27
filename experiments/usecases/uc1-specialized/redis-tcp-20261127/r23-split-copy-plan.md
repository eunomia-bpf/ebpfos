# Redis value copy r23

The complete2066 trace rejects the source byte load atPC620/state.h127 after the constant modulo544 becomes multiply/shift/subtract;the emitted subtraction has lost its index range. This is a specific lowering failure,not evidence that key copy or framing failed.

Copy exactly the existing n bytes as a body of min(n,512) and a tail of max(n-512,0). Existing rc_fill guard already establishes1<=n<=544. The body callback indices0..body-1 use &511;the tail callback indices0..n-513 use &31 relative to pointers+512. Those masks are identities for actual iterations. Each span copies its actual first byte directly,then helper loops its remaining count;no dummy calls. n=1,512,513,544 copy respectively1+0,512+0,512+1,512+32 bytes. No added refusal,guard,capacity change,map/layout change,Native helper,contract,grant or fallback. The branch selects the nonempty tail;it rejects no input. Same bytes/order/epoch/cache policy.

Use existing producer for the one TCP component. Framing unchanged;reuse host2045 rather than repeat that unrelated diagnostic. First ordinary/site report only changed send+original;retain2066 recv/close results. No performance run until whole admission and entry/cache-hit/integrity witnesses;the existing five-pair median rule remains unconsumed. Frozen kernel/image/compiler/verifier/CPU/memory and benchmark unchanged.

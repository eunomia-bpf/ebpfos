# The two rung runners that stood alone, kept as a pointer

`wait-and-build.py` and `live-in-window.py` lived in
`experiments/measure/rungs/` and each shelled out to `make -f tools/aot/tree.mk`.
Both steps now exist once, as targets over **`tools/aot/tree.py`**:

| step | target | implementation |
|---|---|---|
| build only once a measuring workstream's marker exists | `rung-build` (`RUNG`, `OUT`, `WAIT_FOR`) | `tree.wait_and_build` (`tools/aot/tree.py:266`) |
| a boot already made, its live transaction | `live-in-window` (`RUNG`) | `tree.live_in_window` (`tools/aot/tree.py:311`) |

Both need `wait_for_marker` (`:253`), which is where the marker discipline
lives: a rung switch waits for a marker the measuring workstream writes, so it cannot
take the image another workstream is still reading. The discipline was **moved, not
lost**.

**The one live implementation is `tools/aot/tree.py`.** These two files are kept
only so a command line in an older record can be read for what it did. They are
archive material: nothing imports them, and the copies in
`experiments/measure/rungs/` are gone.

```
make -f tools/aot/tree.mk T=<tree> OUT=<records> WAIT_FOR=<marker> rung-build
make -f tools/aot/tree.mk T=<tree> RUNG=<rung> live-in-window
```

`wait-and-build.py` here is the version restored at `8f4032e060`, byte-identical
to the one `9418d4bf66` removed. `live-in-window.py` is the version that commit
removed. Both were retired before the maintainer's 2026-11-19 08:28 order, which
stops image builds; nothing here is run to prove the pointer, and under that
order nothing here should be run at all.
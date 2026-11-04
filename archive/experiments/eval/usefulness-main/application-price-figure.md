# Application prices and deployment decisions

[Figure](application-prices.svg), [all 14 source rows](application-price-figure.csv), [row readback](application-price-readback.csv), [plot source](application_prices.py). The figure retains every completed priced copy of five application populations. The interrupted first scan-heavy SQLite copy is unpriced and supplies no bar. It starts no compiler, KVM, workload or switch.

| Application population | Native-baseline benefit | Qualifying wins /32 | Charged seconds | Projected savings seconds | Actual keeps |
|---|---:|---:|---:|---:|---:|
| Provided CPython credential client | 12.592–15.779% | 29–31 | 66.109–69.728 | 8.066–10.390 | 0/3 |
| Packaged SQLite, 8 scans /100 lookups | 6.754–9.213% | 18–22 | 248.446–251.041 | 21.673–28.905 | 0/3 |
| Packaged GNU id CLI | −57.978–−6.883% | 0–8 | 146.642–150.471 | 0 | 0/3 |
| Packaged Git CLI | −1.379–+0.005% | 0–1 | 623.215–628.006 | 0–0.038 | 0/3 |
| Packaged SQLite, 32 scans /100 lookups | 8.142–9.049% | 24–26 | 2434.292–2434.520 | 119.271–151.436 | 0/2 |

All decisions retain their original 5% gain,24/32-win and fixed-horizon payback gates. CPython and both scan-heavy SQLite prices pass quality but fail payback. The older SQLite cohort also fails consistency. GNU id and Git retain all negative copies. Each study executes its native future population after rollback;the scan-heavy copies run20,000 actual native future pairs. The fixed horizons are1,024 jobs/copy for CPython andGNU id,256 jobs for Git,and10,000 two-CLI pairs for SQLite. No horizon changes or new keeps follow from this figure.

SQLite gains compare mixed policies with native-policy cells inside the replacement-enabled guest. [All five separate native-only sham baselines per scan-heavy copy](../sqlite-scan-heavy-agent-20261019/separate-native-baselines.csv) remain descriptive cross-boot comparisons,not paired causal gains oragent gates. Conservative wins use the faster paired native/unchanged/eager reference,not the displayed gain alone. Scan-heavy worst paired mixed/native ratios are2.652× and2.683×;medians do not remove those tails. [All application contrasts andcost scopes](../sqlite-scan-heavy-agent-20261019/decision-cost-context.csv).

Complete application windows,ordinary syscall loops andcomplete worker APIs remain separate scopes. CPython/GNU id/Git use CLOCK_MONOTONIC andSQLite uses CLOCK_MONOTONIC_results/wk-open-image-20261019T194106Z/application-price-figure consistently within each study;no clock populations are pooled. Charges retain each source study’s exclusions andbounds:GNU id’s first54s is a labeled filesystem lower bound,andthe scan-heavy fee includes its lost-attempt/recovery prefix. The scan-heavy observed study wall through packed replay is9507.383s andoverlaps per-copy charges;it isnot added asanother fee. Future savings are projections,not measured net research profit. No isolated binding cost,global switch pause orprivate inner-helper process selection isestablished.

The bounded global memory agent’s35.817% result and5000-job current-step keep remain separate in[the main analysis](RESULTS.md). Its14.697s incremental charge isbelow32.008s credit,but61.844s cumulative round charges remain unrepaid. This figure doesnot turn the14 rejected application deployments into profitable keeps orindependent source-function targets.

Raw host-render evidence:`results/wk-open-image-20261019T194106Z/application-price-figure/`:compressed dependency/render logs andrender readback. [Render summary](application-price-render.csv) records14 row checks,Matplotlib version andvisual inspection. Rebuild with Python andMatplotlib. The temporary plotting dependencies areinside the active SQLite build andwill retire with that build after pushed extract checks. The [earlier plotting-tree retirement](application-plot-build-retirement.csv) is historical. Original studies’ raw-retirement notices remain authoritative;this figure relies on retained key CSVs andadds0 execution orlinked-name credit.

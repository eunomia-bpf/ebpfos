# Live combinations

## nginx2177 continuous switch

One retained wrk4threads/32connections process ran91s, with90per-second observations; service/client stayed running through publication and withdrawal. Nominal before/middle/after request rates are27437.886/216307.230/31922.590req/s; median per-window p99 values6.371/0.1775/6.2515ms. seconds.csv holds every window; these p99 summaries are not pooled phase percentiles. Boundary windows include the transition. Full wrk reports8301201completed requests,0socket/status errors and overallp998.21ms over91.1s.

Existing loader's publication transaction38.692830ms; detach3.923440ms. Actual requested publication at30.000759s, eligibility ready30.509458s; eligibility disable starts60.009428s, completes60.027518s, callbacks drained60.048415s, entry restored60.302759s (relative to client start). These control-plane durations are not a claim the entire service paused for that duration.

Actual trusted2/verified0 publication/restoration2/2/errors0. Before/during/after full response bytes equal the native nginx oracle; final service shutdown0. Middle kernel replies6463449. The field during_oracle_kernel_hits=236 is a concurrent interval delta containing live-client traffic, not236oracle-only replies; do not subtract it as a known oracle count. Existing connections initially stay stock; normal nginx keepalive connection renewal permits new accepted sockets to use the published callback. No forced client reconnect.

Live histogram reads are not atomic and consume observer CPU; worst capture552.482ms and maximum header/bin count skew1050. All windows retained, no smoothing or rerun. Raw histogram deltas, native client output, events, control timings, publication and host-contention data are in nginx-2177/raw.tar.gz. Per-second latency uses the original uncorrected recorded samples; final wrk applies its own correction separately.

## Remaining authorized work

Redis continuous switch and two simultaneous Redis processes/cgroups remain to execute with the unchanged kept Redis package. Copier only after research and coordinator selection. Earlier five-pair results are separate and unchanged.

## Redis2179 continuous switch

One retained4thread/32connection/seed42 GET client ran91s with requestcap2147483647 and intentionalSIGINT(-2),rather than a million-request exit/restart.90HDR/counter windows retained. Nominal before/middle/after rates28535.866/19956.482/28854.650GET/s;median windowp993.847/4.395/3.731ms. Actualentrypublish24.115259ms,detach0.278576ms. Eligibility ready at38.337956s afterstart (includesexistingtablefill);disable begins60.005167s,callbacksdrained61.030572s,entryrestored61.470211s. Keep boundary windows.

Allthree100001-key PING-first native snapshots identical,0mismatches. Actualtrusted2/verified0,pubrest2/2/errors0,service shutdown0/finalprocess0/socket0. Sampledmain callbackentries/hits0 throughout:existingclientconnectionsremainstock underaccept-onlyinstallation. Middlecachefill and integritysnapshotconsume resources and nativeGETs;do notinterpretmiddle slowdown asfastpath cost/gain. ActualnativeGET/clientcounterdeltas andknown200002snapshotrequests betweenwindows1and90 are saved forattribution. SnapshotintervalnativeGET delta139605 includes100001oracleGETsandconcurrentclientGETs;it isnotalloracletraffic.

HDRreadworst54.914ms;livecounter/histogramreadsnon-atomic,fullskewandrawbinsretained. seconds.csv containsallwindows;median windowp99isnotpooledphasep99. IntentionalclientSIGINT isnot a requestfailure;preserveactualstdout/stderr andsnapshotintegrity separately. Rawcompleteguest/host/control/resources arein redis-midrun-2179/raw.tar.gz. No rerun.

## Redis2180 simultaneous two cgroups

Two separate Redis processes,ports6379/6380 in redis/redis-stockcgroups,on the same2GiB/four-vCPUguest. Two retained4thread/32connectionGETclients wait on one startfile,then run91s simultaneously with seed42/random100000/value256;intentionalSIGINT(-2) stopsboth. Only6379 receives the unchanged component beforeclientsstart. Neitherclient/service is restarted. Per-second readings frombothclientsarein seconds.csv(180rows).

Published6379:24035.345GET/s,medianwindowp9912.755ms. Unpublished6380:5378.495GET/s,medianwindowp9913.639ms. These are simultaneous observations with sharedguestCPU,notpairedindependent speedupestimates. All6before/during/afternative100001-key snapshots identical/0mismatch;bothclientstderrempty/noearlyexitobserved. Actualtrusted2/verified0 publication/restoration2/2/errors0;bothshutdown0/finalprocess0/socket0.

Publishedinstance has32actual livecallbackentries initially,peakcurrentlytrackedhitssum1010278;laterentriesdeclinewhileitsnativeGETcountincreases. Thisfinitefixedsnapshot/permanent-delegationcomponentisnotcontinuouslyfullyoffloadedfor91s. Exactdelegationreasonwasnotlogged;do notattributeitsolelytoamiss,memorypressureorownershiprace. Fullsamples showthetransition,no rerun.

Atwindow90 publishedclientcompleted2161553;nativeGETcalls776132. Knownwarmup+before+cachefillbaseline300002,andduringPING-firstoracle100001,leave376129nativeclientGETs;residual1785424isapproximatekernelengagement,notanexactpacketcount. Unpublishedclientcompleted483833;nativeGETcalls783896,baseline200001,duringoracle100001,leave483894nativeGETs. Signedresidual-61isretainedasread-endpointskew;theconfiguredscopeandnativeGETaccounting supportstockpathattribution. Thecontrol'srawlive_callback fields0areinferredfromitsunselectedscope,notanindependentlyinstrumentedkernelcounter. Publishedlivecallbacksumisnotaglobaltotalsinceclosed/delegatedsocketsremoveentries. Recordallrawcountsandreadtimesratherthanclampnegativeorover100percentratios.

Copierfollow-upisresearchonlyin docs/gain-candidates-20261127.md(8e004fecda):theauthors'GETapplicationselectssendWithCopier/customsyscall606andqueue/workerAPIs;anunchanged-appkernel-onlyclosureisnotyetidentifiedasrunnable. NoCopiercompileormeasurementbeforecoordinatorselection.

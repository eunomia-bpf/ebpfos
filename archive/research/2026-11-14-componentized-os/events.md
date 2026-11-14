# Events and collaboration candidates (coordinator's searches, 2026-11-14)

Operator: "有什么新的活动可以参加吗? 你觉得是不是可以讨论一下合作啥的? 最新的可以报名?"

## Open or upcoming
- FOSDEM 2027 (Brussels, 30-31 January 2027): the "Microkernel and Component-based OS" developer room is accepted (https://fosdem.org/2027/news/accepted-developer-rooms/); room calls for participation were due by 27 October and schedules by 7 December, so its talk deadline falls around late November (check the room's Pretalx call). The Embedded & Resource-Constrained OS room closes 23 November 2026 (https://www.zephyrproject.org/fosdem-2027-call-for-proposals-for-the-embedded-resource-constrained-os-devroom/). FOSDEM 2026 had an eBPF track (https://archive.fosdem.org/2026/schedule/track/ebpf/).
- eBPF Summit 2027: Security Edition, virtual, 27 January 2027, registration open (https://ebpf.io/fr-fr/events/).
- LSF/MM/BPF 2027, Porto, 27-29 April 2027, invitation only; the call for topics usually goes to the kernel lists in January (2026 call: https://mail.openwall.com/linux-kernel/2026/01/10/345; event: https://events.linuxfoundation.org/).
## Closed or past
- KubeCon + CloudNativeCon Europe 2027 call closed 11 October 2026 (https://sessionize.com/kubecon-cloudnativecon-europe-2027/); Linux Plumbers 2026 and the SOSP eBPF workshop 2026 have passed.
- China Linux Kernel Developers Conference: the 20th edition's call ran 1-22 September 2025 (https://segmentfault.com/a/1190000047262177); no 2026 call found yet (http://ckernel.org/).
## Collaboration candidates (from the survey in this folder)
- Tsinghua, Chen Yu's group (ArceOS, StarryOS, AxVisor, the OS training camp and contests): Rust component kernels assembled at build time.
- Asterinas (PKU, Ant Group, SUSTech): Linux-ABI framekernel with Verus-verified core.
- Meta sched_ext (cgroup sub-schedulers): per-scope versions inside one subsystem.
- Eduard Zingerman (inlinable kfuncs RFC): kernel C compiled to BPF bytecode.
- Hao Sun (BCF, already reviewing kinsn): verifier soundness.
- openEuler kernel (sched_ext in OLK-6.6) and OpenAnolis/Alibaba (Plugsched).
- eBPF Foundation academic grants ($250K in 2024, $100K in 2025 and 2026).

## FOSDEM 2027 Microkernel and Component-Based OS devroom (checked 2026-11-14)
Call for papers: https://lists.fosdem.org/hyperkitty/list/fosdem@lists.fosdem.org/thread/VNGJSJW63M3AR4EKJZOBZSO3KSFOORDL/
- Devroom: Sunday 31 January 2027, first half of the day, ULB Campus Solbosch, Brussels, in person.
- Submission deadline: 23 November 2026, 23:55 CET. Schedule and speaker emails by 7 December 2026.
- Submit at https://fosdem.org/submit, track "Microkernel and Component-Based OS": title, one- or two-paragraph abstract, duration, name, short bio. Sessions are 20-30 minutes including demo and questions.
- Topics include OS and subsystem architecture, toolchains, safety and robustness, research and open questions, live demos. English; content must concern free and open-source software; recordings and slides published under CC-BY.
- Organisers: Eduard Drusa and Martin Decky; contact microkernel-devroom-manager at fosdem.org; list https://lists.fosdem.org/postorius/lists/microkernel-devroom.lists.fosdem.org/

## Tsinghua, Yu Chen's group, more detail (checked 2026-11-14)
- Homepage https://chyyuu.github.io/ : interests include flexible kernel components across hardware privilege interfaces and automatic OS updating. Projects: componentized kernel-level virtualization (Quan Cheng Laboratory, 2025.9-2027.9), a domestic power IoT OS (national major project, 2024.12-2028.11), an industrial-robot technology base (national major project, 2025.11-2028.10).
- Papers: Flux, turning Linux into a high-performance library OS while keeping its subsystems largely intact (SOSP'26, https://pchaigno.github.io/academic/2026/08/03/sosp-2026-papers.html); SKernel, split-kernel secure containers (EuroSys'26); Skyloft, user-space scheduling (SOSP'24); verified Rust page tables in an enclave hypervisor (ASPLOS'24).
- Teaching and community: the open-source OS training camp run with Quan Cheng Laboratory and the "101" OS course group, with ArceOS macrokernel, hypervisor and async-kernel tracks (https://rustcc.cn/article?id=e360b9e0-063e-4abf-8a50-71327cb092c0); the ChenLong OS training camp of spring 2026 builds on ArceOS (https://opencamp.cn/ChenLongOS/camp/2026S); a 2023 slide deck by Jia Yuekai and Yu Chen, "ArceOS: 组件化操作系统的初步探索", states "kernel components + a componentized OS framework = OS kernels of different shapes".

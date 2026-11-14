# Reference papers for case-study design (downloaded 2026-11-14)

Operator: "这些论文都下载下来 commit 进去, 这方便参考". Read for how OSDI/SOSP papers build case studies on live evolution and kernel extensibility.
- theseus-osdi20.pdf: Theseus (OSDI'20); section 7.1, live evolution case studies with per-stage timing; section 7.2, fault recovery. https://www.usenix.org/system/files/osdi20-boos.pdf
- cache_ext-sosp25-arxiv2502.02750.pdf: cache_ext (SOSP'25), eBPF page-cache policies; section 5, Q1 custom policies on real applications, Q2 co-located cgroups with tailored policies, Q3 overhead. https://arxiv.org/abs/2502.02750
- enoki-ekiben-eurosys24-arxiv2306.15076.pdf: Enoki (EuroSys'24; arXiv title Ekiben), live-updatable Linux schedulers with a 10 us pause. https://arxiv.org/abs/2306.15076
- asterinas-framekernel-atc25-arxiv2506.03876.pdf: Asterinas framekernel (USENIX ATC'25). https://arxiv.org/abs/2506.03876
- bpf_fault-ebpf24-slides.pdf: early slides of bpf_fault, custom page-fault handling with eBPF (the SOSP'26 best paper, "It's the Kernel's Fault!"); the SOSP'26 paper itself had no open copy found on 2026-11-14. https://pchaigno.github.io/assets/ebpf24-slides/ebpf24_slides-zussman.pdf
Also checked, no open copy found: Flux (SOSP'26, Tsinghua), Plugsched (ASPLOS'23).

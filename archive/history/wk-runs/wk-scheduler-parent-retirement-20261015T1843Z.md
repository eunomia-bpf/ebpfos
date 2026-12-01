# Retire the completed scheduler parent

The completed `172810Z` scheduler build's remaining parent directory is removed after its final completion analysis and CSV match `origin/main` byte-for-byte. Its four large generated paths had already retired after the preceding publication; this step removes only the residual47-byte controller log and borrowed-image symlink, releasing **4,096 allocated file bytes**. [Exact path and receipt](wk-scheduler-parent-retirement-20261015T1843Z.csv).

Both members are retained in a434-byte compressed archive, read back by content hash or symbolic-link target before removal. The image link is archived as a link: no canonical IR, BTF or image bytes are copied. Archive SHA256 is `ccd9a2ccf0320e34708cc9d75ab3524d63ce5694638d38d482c41aab33ea6758`. Source, member hashes, pushed-primary comparisons and process-reference checks remain under the existing `results/wk-20261015T143402Z/scheduler-parent-retirement-1843Z/`.

The full-image, BusyBox and current scheduler builds remain active, as do their canonical/shared source readers, borrowed image providers and the persistent collector's output directory. No WK typed-store image build remains. This removes the last completed scheduler build parent; its small allocation does not account for other workstreams' shared-volume disk use. No compiler, verifier or guest starts in this cleanup.

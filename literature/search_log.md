# Targeted literature search

Search date: 2026-09-14, Asia/Kolkata. Search service: web search tool, with primary papers, author/institutional repositories, publisher pages, arXiv and official technical documentation used as evidence. DOI metadata additionally checked against Crossref REST records using notes/verify_dois.py and notes/find_armeta.py. The full supplied document was read before searches. This is not a systematic review; no exhaustive database screening count is claimed.

## Queries executed

- "Metamorphic Testing of RESTful Web APIs" Segura pagination dynamic
- "metamorphic" "pagination" consistency snapshot retry
- "Multi-Agent LLM-based Metamorphic Testing for REST APIs"
- "Test Adequacy for Metamorphic Testing"
- site.research.abo.fi "Multi-Agent LLM-based Metamorphic Testing"
- "Testing RESTful APIs: A Survey" 3617175
- RESTest 3469082 RESTler 00083 Microsoft
- site.microsoft.com research "Differential regression testing for REST APIs"
- site.us.es RESTest Automated Black Box 2021 pdf
- site.microsoft.com research RESTler Stateful REST API Fuzzing
- "metamorphic" "REST" "preconditions" consistency
- "metamorphic testing" "pagination" snapshot -site:researchgate.net
- "metamorphic testing" "REST" "consistency" guard -site:researchgate.net
- site.kubernetes.io docs consistent list snapshot continue resourceVersion
- "Test Adequacy for Metamorphic Testing" Fu journal 2025 2026
- "Multi-Agent LLM-based Metamorphic Testing" COMPSAC DOI
- Crossref query.bibliographic: Multi-Agent LLM-based Metamorphic Testing for REST APIs (3 results)

Backward checking: Segura Section 5.2.3 points to Zhou et al. for repeatability filtering; its source and DOI metadata were checked. Forward/topic expansion found ARMeta, differential regression testing, and WFC/WFD. These searches do not constitute a complete forward citation census. Search results with irrelevant medical, unrelated generative-AI, or SEO aggregator content were not used as technical evidence.

## Consulted evidence and status

- Segura full author-deposited 17-page paper: source PDF/text retained locally. Sections 3, 5.2.3, 5.2.5, 5.3 and 6 explicitly checked. Section 5.2.3 already handles changing data using repeatability, excludes unsettled video processing, ignores volatile fields, and logs outputs. Section 5.2.5 Issue 10 is page-size-dependent missing results. It also removes duplicate items in a different relation evaluation; this study instead retains a duplicate obligation when applicable.
- ARMeta full arXiv v1 PDF (10 pages) and HTML; introduction, method, metrics, results, limitations checked. COMPSAC official final programme and university publication record establish conference status. Crossref returned DOI 10.1109/COMPSAC69091.2026.00043, pp. 251-260. Cite one study, not separate preprint and conference studies. Numerical interpretation uses consulted preprint and does not assume the final publisher text is identical.
- Godefroid et al. full author PDF (12 pages): Sections 3.3-3.4 explicitly handle generated IDs, dynamic headers, global service state and asynchronous resource deletion. Output abstraction and stateless diffing are prior solutions to noisy comparisons; not pagination applicability guarantees.
- RESTest author-hosted paper and institutional metadata verify 4-page ISSTA tool paper, pp. 682-685.
- RESTler Microsoft-hosted original paper verifies stateful dependency-guided generation, evaluation on GitLab and Microsoft services. No claim that this benchmark reproduces its study.
- Survey author preprint and institutional publisher-PDF repository plus Crossref verify the same TOSEM article and its 92-article scope. Online publication 24 November 2023; volume 33 issue 1 appears in 2024 issue indexing. Do not count both years as separate papers.
- Fu et al. full arXiv v1 (20 pages); title-specific update search and abstract page found no verified journal reference. Retain as preprint in comparison, not as a verified peer-reviewed paper. Seven programs/five criteria are described in its abstract.
- WFC/WFD arXiv abstract and source record: 36 APIs, benchmark scaffolding and comparison pitfalls. Record as consulted preprint; no external-system experiment was performed here.
- Zhou et al. institutional record and Crossref metadata disagree on page range (repository 260-280, publisher-deposited Crossref 264-284). Use DOI and Crossref range, flag discrepancy here; no experimental numbers taken from that paper.
- PostgreSQL 18 LIMIT/OFFSET; Elastic pagination/PIT; RFC 9110 preconditions; Kubernetes API concepts and paginated-list design proposal were consulted directly. They establish existing engineering mechanisms, not research novelty.

## Access and search limitations

No authenticated IEEE Xplore, ACM DL or subscription-index session was used. ACM DOI page returned 403; IEEE DOI opening was rejected by the web fetcher. Primary author/repository copies and Crossref publisher-deposited metadata were used instead. Initial Python TLS download from Sevilla failed; PowerShell's trusted HTTPS download succeeded. Some results have recent crawl/deposit dates for older papers; publication years were taken from bibliographic records, not crawl dates. Full-text comparison of every result was not performed. No claim that all relevant work was found, or that the selected combination is first. Sources and policies must be checked again at actual submission.

## Contribution decision

Proceed as a controlled conceptual replication with an explicit abstention baseline, audited applicability denominators, and snapshot-masking counterexamples. The naming of consistency guards is not a contribution. The result can support a reusable research benchmark and restricted empirical findings. It cannot support production effectiveness, real bug discovery, or cross-system transfer. Published prior work already covers pagination relations, retries, readiness conditions, stateful sequences, noisy differential comparisons, and snapshots.

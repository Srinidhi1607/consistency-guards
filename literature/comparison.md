# Literature comparison

All links checked 2026-09-14. Limitations below distinguish study scope from this project's unmet needs; they are not claims that the prior studies are defective.

| Study and status | Method | Evaluation | Limitation for the present question | Overlap and distinction |
|---|---|---|---|---|
| Segura et al., TSE 2018, DOI 10.1109/TSE.2017.2764464 | Six output-relation patterns; page-size equality; rerun failures; readiness and volatile-field handling | Four academic APIs with seeded faults and Spotify/YouTube; 317 mutants; 4,720 retained real-API tests | Does not isolate the five present verdict/environment treatments with audited shared-view denominators | Closest work. Pagination, retry and applicability practices already exist. This is a controlled extension, not a new relation |
| Zhou et al., TSE 2016, DOI 10.1109/TSE.2015.2478001 | User-oriented metamorphic search-engine testing | Four major search engines, per institutional abstract | Not a REST pagination/snapshot benchmark; full evaluation not independently reproduced here | Earlier repeatability context cited by Segura; counters any claim that repeatability filtering is new |
| Godefroid et al., ISSTA 2020, DOI 10.1145/3395363.3397374 | Differential regression tests; response abstractions and stateless diffing | 17 Azure networking API versions; 14 reported regressions | Cross-version regression task, not page-size relation applicability under a promised snapshot | Explicitly discusses global changing state and false positives; avoids the strawman that prior API testing ignores change |
| Khan et al., COMPSAC 2026, DOI 10.1109/COMPSAC69091.2026.00043; arXiv v1 consulted | ARMeta derives and executes metamorphic scenarios through LLM agents | PetStore and UserManagement; 10 sessions each; manual failing-test classifications | Generated scenarios and specification quality introduce different sources of false alarms; no isolated pagination-guard comparison identified in consulted version | Shared concern about meaningful verdicts. Its named TPR is a proportion of true failures among failures, closer to precision than recall |
| Martin-Lopez et al., ISSTA 2021, DOI 10.1145/3460319.3469082 | RESTest specification-driven black-box test generation, fuzzing and constraints | Offline and online tool demonstrations | Generation framework rather than controlled shared-view verdict study | Relevant automation infrastructure; generation is fixed here to isolate policies |
| Atlidakis et al., ICSE 2019, DOI 10.1109/ICSE.2019.00083 | RESTler infers producer-consumer dependencies and uses response feedback | GitLab and Microsoft cloud services; 28 GitLab bugs reported | Stateful sequence exploration and crash/security detection do not establish equality applicability | State awareness is established; our benchmark has a deliberately narrow read traversal |
| Golmohammadi et al., TOSEM, online 2023, DOI 10.1145/3617175 | Survey and taxonomy | 92 articles; replication package | Its search period and coverage do not certify a 2026 novelty claim | Context and source discovery only; preprint and final article treated as one study |
| Fu et al., arXiv:2412.20692v1, preprint | Adequacy jointly involving relations and source inputs | Seven programs, five coverage criteria | Not an empirical REST snapshot study; no peer-reviewed version verified | Supports attention to exercised opportunities; not credited with the specific metrics introduced here |
| Sahin et al., arXiv:2509.01612v1, consulted preprint | WFC/WFD common authentication, fault schemas and benchmark scaffolding | 36 APIs; fuzzer comparisons | Does not by itself supply controlled pagination histories or snapshot fault oracles | Fair comparisons and reusable infrastructure already have substantial prior work; future transfer should reuse public subjects |

## Official mechanisms

| Source | Existing guarantee or mechanism | Consequence for this study |
|---|---|---|
| [PostgreSQL 18 LIMIT/OFFSET](https://www.postgresql.org/docs/18/queries-limit.html) | Predictable subsets need explicit ordering | Unique tie-breaker is an assumption, not a novel guard |
| [Elastic pagination](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) | Refreshes can alter search_after results; PIT preserves a view | Keyset/cursor alone is not a snapshot; PIT is an environmental mechanism |
| [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) | Conditional requests validate selected representations | An individual-resource ETag is not automatically a collection-wide transaction version |
| [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/) | Continued list chunks preserve the initial resource version | A promised snapshot must remain an obligation; expiry must be explicit |
| [Kubernetes paginated-list design](https://www.kubernetes.dev/resources/keps/365/) | Consistent list/chunking preserves list semantics | Shared-view pagination is established engineering, not a newly invented technique |

The synthetic faults in this project are not bugs found in any of these tools or services.

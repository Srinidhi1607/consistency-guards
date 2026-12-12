# Subject selection and limitations

The completed evaluation targets one new purpose-built Python/SQLite REST service. SQLite supplies the database, not an independently developed REST pagination system. Offset and keyset code paths are two configurations of that service; the list specification is an oracle, not a second experimental subject.

Kubernetes and Elasticsearch were considered because their official documentation explicitly specifies consistent pagination. Neither was deployed. The available Windows 10 laptop has two CPU cores, approximately 8 GiB RAM and no Docker command on PATH. Installing and validating cluster/search-server infrastructure and controllable pagination adapters would materially expand the implementation and resource requirements. This establishes the scope chosen for this execution, not that independent subjects are impossible or unavailable in general.

WFC/WFD was identified as future public-subject infrastructure. No claim is made that an external system was evaluated, that a library wrapped by newly written code is independent, or that the selected service represents all paginated APIs. The manuscript narrows its contribution to a controlled benchmark and leaves transfer unanswered. No third-party project is accused of a seeded defect in this artifact.

Runtime software used: Python (PSF license), SQLite (public domain), standard-library HTTP/JSON/unittest, NumPy (BSD), Matplotlib (Matplotlib license). Newly written benchmark code is locally designated MIT for reuse; actual author attribution should be confirmed before public release. No employer data, private credentials, paid services or human-subject data were used.

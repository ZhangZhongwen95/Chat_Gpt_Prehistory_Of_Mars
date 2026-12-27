# Source-dependence audit: synthetic research example

This minimal, dependency-free learning example uses eight invented entities and five evidence cards for one hypothetical claim. It contains no observational data, actual locations, personal details, credentials, or research documents. The fixture is not a scientific result.

## Run

Use a recent Python 3 interpreter, from this directory:

```sh
python -X utf8 -B audit.py fixture.json
python -X utf8 -B -m unittest -v
```

To save a new report, use `--output new_report.json`. The CLI will not overwrite an existing output.

## Why source lineage matters

Two evidence cards that reuse the same observation or a substantive model should not be counted as independent support for a claim simply because they have different file identifiers, authors, or versions. Our example distinguishes observation families from substantive analysis model families, follows explicit claim-relevant dependencies, and marks incomplete lineage as pending.

- D uses observation A and model M.
- E revises D, retaining A and M.
- F uses observation B and M.
- G uses B directly.
- H uses A and an unresolved input.

Eight entities yield five cards (four complete, one pending). The expected ten pairs contain four known overlaps with complete lineage, two known overlaps with incomplete lineage, two with no documented overlap and complete lineage, and two unresolved pairs. The maximum pairwise non-overlapping documented subset is two cards: D/G or E/G. This is not a count of proven independent studies, an effective sample size, or an evidence weight. Unknown provenance cannot be counted as independent.

## Standards and limits

- [W3C PROV-DM (2013), sections 5.2.1–5.2.4](https://www.w3.org/TR/2013/REC-prov-dm-20130430/) describes derivation, revision, quotation, and primary-source relationships.
- [W3C PROV-O (2013), sections 3.1–3.2 and 4.1–4.2](https://www.w3.org/TR/2013/REC-prov-o-20130430/) supplies the corresponding ontology terms, including `prov:wasDerivedFrom` and its subproperties `prov:wasRevisionOf`, `prov:wasQuotedFrom`, and `prov:hadPrimarySource`.
- [Process Run Crate 0.6](https://www.researchobject.org/workflow-run-crate/profiles/0.6/process_run_crate/) records executed processes and their input/output provenance. Such records may help establish lineage, but successful execution and file-integrity checks do not themselves show independent evidence.

The graph is a deliberately narrow, normalized PROV-inspired fixture with custom `mr:` fields and fictional `example.invalid` identifiers. The script is a local application-specific audit, not a full JSON-LD/RDF/OWL parser, PROV/SHACL validator, or statistical test. Curators must verify claim-specific family identifiers and completeness against the original materials. Generic software reuse and ordinary citations alone do not establish a shared substantive dependency, and documented disjointness cannot rule out hidden shared inputs, calibrations, or errors. The small exact subset enumeration is limited to sixteen cards. Do not apply this demonstration automatically to real research collections without further validation.

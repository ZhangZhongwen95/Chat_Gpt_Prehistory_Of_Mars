# Mars Prehistory | Research workspace

This private repository is a starter workspace for organizing a reproducible research workflow. It contains no source corpus, personal documents, or research findings.

## Planned structure                  

- `docs/` — methods, documentation, and review notes cleared for repository use.
- `src/` — reproducible analysis scripts.
- `tests/` — validation and regression checks.
- `data/metadata/` — approved source identifiers, citations, units, licenses, and checksums.
- `results/` — small, reviewed derived outputs and manifests.

Raw datasets, restricted source documents, personal records, credentials, and large downloads stay outside Git. The directories above are planned; they are not yet populated.

## Working procedure          

1. Create a separate branch for each research task.
2. Record provenance, version, retrieval date, license, and uncertainty.
3. Run tests and independently check calculations and citations.
4. Review the staged diff and commit small, verified changes with descriptive messages.
5. Push or merge only after a human review of privacy, licensing, and research quality.

## Privacy          

Keep this repository private unless an explicit release review is approved. Never commit secrets or personal documents. `.gitignore` is a convenience, not a security boundary; it does not remove previously tracked files or erase history.

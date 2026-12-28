# Scientific workflow upgrade 2026-12-28
## Design references
- Sakana AI Scientist v3: https://github.com/SakanaAI/AI-Scientist-v3 ; Apache-2.0, iterative investigation, baselines/ablations, sealed evaluation, post-hoc analysis. The official README warns that coding agents may have broad tool access and inherit API keys; evaluate only in an isolated environment.
- PaperQA2: https://github.com/Future-House/paper-qa ; source retrieval, page anchoring, metadata and re-ranking. Version, rights, external providers and evaluation must be checked before running.
- LangGraph: https://github.com/langchain-ai/langgraph ; durable task state and human review.
- OpenLineage: https://github.com/OpenLineage/OpenLineage ; distinct job and run identifiers, real event provenance.
- NASA-STD-7009B: https://standards.nasa.gov/standard/nasa/nasa-std-7009 ; validation domains, intended-use and limits. Method reference, not certification.
## Proposed incremental protocol
Keep the existing dashboard and scholarly outline. For each bounded, falsifiable research question use a frozen contract: question, source families, versioned inputs, baseline, evidence rubric, metric/denominator, uncertainty, validation domain, and stop rule. Separate the raw return from independent scientific review. Each send has a unique attempt identifier and actual receipt, with input manifest and result hash. On interrupted send, reconcile prior state before retrying. A different model reading the same source is not independent empirical evidence.
Workflow: prepared -> submitted -> running -> returned -> archived -> verified -> integrated. Unknown and blocked remain explicit. Track measured retrieval and verification yield, not number of windows or generated text.
## Minimal original shadow test
The gate below is a deterministic conceptual test, not a deployment of third-party software or an empirical model-quality claim.
```js
const gate = x => !x.sealed ? "unfrozen"
: !x.source ? "missing_primary"
: !x.eligible ? "outside_domain"
: !x.baseline ? "no_comparator"
: !x.metric ? "undefined_metric"
: !x.independent ? "not_independent"
: !x.result ? "not_reproduced"
: "candidate_for_author_review";
```
Eight synthetic cases passed: success, unfrozen task, missing original, out-of-domain extrapolation, no comparator, undefined denominator, duplicated evidence, and no independent reproduction. Neither a successful execution nor a citation is a scientific finding without review.
## Migration sequence
1. Reuse the existing attachment and dedup ledger; no credentials or private records in this reference file.
2. Implement shadow checks and compare to current receipts, without dispatching or modifying old results.
3. Verify current panel reads actual records and marks stale observations.
4. Add bounded retrieval and reproducibility tests, then review the result with the researcher before adopting it.

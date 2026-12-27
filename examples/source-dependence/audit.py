"""Claim-specific closed-world audit over a tiny normalized PROV-inspired subset.
Not a JSON-LD parser, OWL reasoner, PROV validator, or statistical test.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

DEPENDENCY = {"prov:wasDerivedFrom", "prov:wasRevisionOf",
              "prov:wasQuotedFrom", "prov:hadPrimarySource"}
CONTEXT = {"prov":"http://www.w3.org/ns/prov#",
           "mr":"https://example.invalid/mars-lineage#",
           "@base":"https://example.invalid/mars-lineage/example/"}
PROFILE = "mars-lineage-audit-demo/1"
ROOT_KINDS = {"observation", "model"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def audit(doc):
    if doc.get("mr:profile") != PROFILE or doc.get("@context") != CONTEXT:
        raise ValueError("unsupported profile/context; normalize and review first")
    if not isinstance(doc.get("mr:claim"), str) or not doc["mr:claim"].strip():
        raise ValueError("claim-specific graph required")
    nodes = {}
    for row in doc["@graph"]:
        i = row["@id"]
        if not isinstance(i,str) or not i or i in nodes:
            raise ValueError(f"invalid/duplicate id: {i!r}")
        nodes[i] = row

    def trace(i, stack=()):
        """Paths through explicit claim-relevant generation edges, not PROV entailment."""
        if i in stack:
            return set(), {"cycle:"+"->".join(stack+(i,))}
        row = nodes.get(i)
        if row is None:
            return set(), {"unresolved-reference:"+i}
        roots, issues, parents = set(), set(), set()
        if row.get("mr:complete") is not True:
            issues.add("incomplete:"+i)
        if row.get("@type") != "prov:Entity":
            issues.add("unrecognized-type:"+i)
        # This tiny profile refuses unsupported relations, including alternates/specializations.
        for key,value in row.items():
            if key.startswith("prov:") and key not in DEPENDENCY:
                issues.add("unsupported-relation:"+i+":"+key)
            if key not in DEPENDENCY:
                continue
            refs = value if isinstance(value,list) else [value]
            if not refs:
                issues.add("empty-dependency:"+i+":"+key)
            for ref in refs:
                if not isinstance(ref,dict) or set(ref)!={"@id"} or not isinstance(ref["@id"],str) or not ref["@id"]:
                    issues.add("malformed-reference:"+i+":"+key)
                else:
                    parents.add(ref["@id"])
        role = row.get("mr:role")
        if role == "root":
            family = row.get("mr:family")
            if not isinstance(family,str) or family.split(":",1)[0] not in ROOT_KINDS or ":" not in family or not family.split(":",1)[1].strip():
                issues.add("missing-root-family:"+i)
            elif not parents:
                roots.add(family)
            else:
                # A purported root with known dependencies must not hide inherited origins.
                issues.add("root-has-parent:"+i)
        elif role == "card":
            if not parents:
                issues.add("no-source:"+i)
        else:
            issues.add("unknown-role:"+i)
        for parent in sorted(parents):
            upstream, errors = trace(parent, stack+(i,))
            roots |= upstream
            issues |= errors
        if not roots:
            issues.add("no-known-root:"+i)
        return roots, issues

    cards = {}
    for i,row in sorted(nodes.items()):
        if row.get("mr:role") == "card":
            roots, issues = trace(i)
            cards[i] = {"families":sorted(roots), "issues":sorted(issues),
                        "complete":bool(roots) and not issues}
    if len(cards)>16:
        raise ValueError("demo supports at most 16 cards in one claim")
    pairs = []
    for a,b in combinations(cards,2):
        ra,rb = cards[a],cards[b]
        overlap = set(ra["families"]) & set(rb["families"])
        complete = ra["complete"] and rb["complete"]
        if overlap:
            state = "shared_source" if complete else "shared_source_incomplete"
        else:
            state = "disjoint_documented_lineage" if complete else "unresolved"
        pairs.append({"a":a,"b":b,"state":state,"shared_families":sorted(overlap)})
    eligible = sorted(i for i,row in cards.items() if row["complete"])
    disjoint = {(p["a"],p["b"]) for p in pairs if p["state"]=="disjoint_documented_lineage"}
    # Non-overlap is not transitive; do not merge all cards via connected components.
    best = [()]
    for n in range(len(eligible),0,-1):
        candidate = [c for c in combinations(eligible,n)
                     if all(d in disjoint for d in combinations(c,2))]
        if candidate:
            best = candidate
            break
    return {
        "claim":doc["mr:claim"],
        "entity_count":len(nodes),
        "card_count":len(cards),
        "complete_cards":eligible,
        "pending_cards":sorted(set(cards)-set(eligible)),
        "families_documented_on_complete_cards":sorted(set().union(*(set(cards[i]["families"]) for i in eligible))),
        "pair_state_counts":dict(sorted(Counter(p["state"] for p in pairs).items())),
        "maximum_pairwise_nonoverlap_size":len(best[0]),
        "maximum_pairwise_nonoverlap_sets":[list(c) for c in best],
        "cards":cards,
        "pairs":pairs,
        "interpretation":"Recorded lineage non-overlap is NOT proof of independent evidence or errors. Missing relations are not inferred. Counts are for this synthetic claim only."
    }


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fixture",type=Path)
    cli.add_argument("--output",type=Path)
    a=cli.parse_args()
    doc=audit(load(a.fixture))
    payload=json.dumps(doc,ensure_ascii=False,indent=2)+"\n"
    if a.output:
        with a.output.open("x",encoding="utf-8",newline="\n") as f:
            f.write(payload)
    print(payload,end="")


if __name__=="__main__":
    main()
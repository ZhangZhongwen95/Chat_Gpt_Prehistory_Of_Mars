"""Private, read-only, offline candidate receipt projection. No provider I/O.

OpenLineage-inspired identifiers, not an OpenLineage-compliant emitter.
Legacy registry records never fabricate run IDs or research acceptance.
"""
from pathlib import Path
from datetime import datetime, timezone
from uuid import UUID
import hashlib,json,os,re

SCHEMA="research-conversation-registry.v1"
REGISTRY_CAP=1_000_000
FILE_CAP=2_000_000
MAX_ROWS=200
MAX_ARTIFACTS=20
SHA=re.compile(r"^[0-9a-fA-F]{64}$")
CANDIDATE={"raw","user-provided-original","provider-rendered-full-text","provider-export-plain-text"}
SUPPORT={"index","candidate-draft-not-provider-full","isolated-test-package"}
REVIEW_KIND="scientific-review-report"
RETURNED={"returned_pending_review","completed","archived_verified","verified"}
KNOWN={"browser_answer_running","returned_pending_review","quota_blocked","provider_enabled","provider_window_unverified","provider_state_unobserved","provider_login_required","provider_permission_pending","blocked","provider_unavailable","blocked_quota","submitted","completed","failed","archived_verified","verified"}

def utcstamp(s):
    if not isinstance(s,str): return None
    try:
        t=datetime.fromisoformat(s)
        return t.astimezone(timezone.utc) if t.tzinfo else None
    except ValueError: return None

def valid_uuid(s):
    try:
        return str(UUID(s)) if isinstance(s,str) else None
    except ValueError: return None

def stable_bytes(p,cap):
    with p.open("rb") as f:
        x=os.fstat(f.fileno())
        if x.st_size>cap: raise OverflowError("deferred_large")
        raw=f.read(cap+1); y=os.fstat(f.fileno()); z=p.stat()
        key=lambda a:(a.st_size,a.st_mtime_ns,a.st_ino,a.st_dev)
        if len(raw)>cap or len(raw)!=x.st_size or key(x)!=key(y) or key(x)!=key(z):
            raise ValueError("changed_during_read")
        return raw

def archive_check(a, base):
    """Return metadata only; no local path or payload leaks."""
    if not isinstance(a,dict): return {"verification":"invalid_record"}
    typ=a.get("type"); digest=a.get("sha256"); size=a.get("bytes")
    r=dict(type=typ if isinstance(typ,str) else None,
           sha256=digest.lower() if isinstance(digest,str) and SHA.fullmatch(digest) else None,
           bytes=size if type(size) is int else None,verification="invalid_record")
    if not isinstance(typ,str) or typ not in CANDIDATE|SUPPORT|{REVIEW_KIND}:
        r["verification"]="unknown_type";return r
    if r["sha256"] is None or type(size) is not int or size<=0: return r
    rel=a.get("relative_path")
    if not isinstance(rel,str) or not rel:
        r["verification"]="relative_path_unavailable";return r
    # Reject absolute/drive-qualified/traversal paths even if resolution lands inside root.
    rel=rel.replace("\\","/")
    q=Path(rel)
    if q.is_absolute() or q.drive or ":" in rel or any(part==".." for part in q.parts):
        r["verification"]="outside";return r
    try:
        root=Path(base).resolve(); p=(root/q).resolve()
        if not p.is_relative_to(root):
            r["verification"]="outside";return r
        if not p.is_file():
            r["verification"]="missing";return r
        if p.stat().st_size!=size:
            r["verification"]="size_mismatch";return r
        raw=stable_bytes(p,FILE_CAP)
        r["verification"]="verified" if hashlib.sha256(raw).hexdigest()==r["sha256"] else "hash_mismatch"
    except OverflowError: r["verification"]="deferred_large"
    except (OSError, ValueError): r["verification"]="unavailable_or_changed"
    return r

def receipt_id(task_id,a):
    """Deterministic local archival identity, not a provider execution ID."""
    if a.get("verification")!="verified": return None
    keys=[task_id,a["type"],a["bytes"],a["sha256"]]
    return hashlib.sha256(json.dumps(keys,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def current_review(row,candidates,reviews,base,now,authorized_reviewers):
    """Never use registry 'verified' to imply academic acceptance.

    Reviews are supplied only by the existing trusted review process/operator.
    This checks provenance, not truth of the reviewer claim. No reviews by default.
    """
    run=valid_uuid(row.get("run_id"))
    if not run or row.get("state") not in RETURNED: return "not_established"
    outputs={a["sha256"] for a in candidates if a["verification"]=="verified"}
    accepted=set();rejected=set()
    for rev in reviews:
        if not isinstance(rev,dict) or rev.get("schema")!="research-scientific-review.v1": continue
        if rev.get("task_id")!=row["task_id"] or valid_uuid(rev.get("run_id"))!=run or not valid_uuid(rev.get("review_id")):continue
        reviewer=rev.get("reviewer_id"); d=rev.get("artifact_sha256")
        if not isinstance(reviewer,str) or reviewer not in authorized_reviewers or not isinstance(d,str) or d.lower() not in outputs:continue
        t=utcstamp(rev.get("reviewed_at")); returned=utcstamp(row.get("receipt_at"))
        if not t or not returned or t<returned or t>now:continue
        locs=rev.get("evidence_locators")
        if not isinstance(locs,list) or not locs or len(locs)>100 or any(not isinstance(x,str) or not x.strip() or len(x)>500 for x in locs):continue
        report=archive_check(rev.get("review_report"),base)
        if report["verification"]!="verified" or report["type"]!=REVIEW_KIND or report["sha256"] in outputs:continue
        if rev.get("decision")=="accepted": accepted.add(d.lower())
        elif rev.get("decision")=="rejected": rejected.add(d.lower())
    # Never overstate task acceptance when multiple unreviewed candidate variants exist.
    if accepted&rejected:return "review_conflict"
    if accepted and accepted==outputs:return "accepted_current_candidates"
    if rejected and rejected==outputs:return "rejected_current_candidates"
    if accepted or rejected:return "mixed_or_partial_review"
    return "not_established"

def project(registry,base,now=None,reviews=(),authorized_reviewers=()):
    now=now or datetime.now(timezone.utc)
    try:
        d=json.loads(stable_bytes(Path(registry),REGISTRY_CAP).decode("utf-8-sig"))
        if not isinstance(d,dict) or d.get("schema")!=SCHEMA or not utcstamp(d.get("observed_at")) or not isinstance(d.get("records"),list) or len(d["records"])>MAX_ROWS:raise ValueError("schema")
        rows=d["records"]; ids=set();out=[]
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get("task_id"),str) or not row["task_id"] or row["task_id"] in ids or not isinstance(row.get("archive"),list) or len(row["archive"])>MAX_ARTIFACTS or not utcstamp(row.get("receipt_at")):
                raise ValueError("row")
            ids.add(row["task_id"])
            ars=[archive_check(a,base) for a in row["archive"]]
            for a in ars:a["archive_receipt_id"]=receipt_id(row["task_id"],a)
            candidates=[a for a in ars if a.get("type") in CANDIDATE]
            supporting=[a for a in ars if a.get("type") in SUPPORT]
            verified=sum(a["verification"]=="verified" for a in candidates)
            status=row.get("state") if row.get("state") in KNOWN else "unknown"
            if verified: candidate="candidate_bytes_verified"
            elif candidates: candidate="candidate_bytes_unverified"
            elif supporting: candidate="supporting_only"
            else:candidate="none"
            # Archived bytes are historical artifacts; neither START nor full retrieval is inferred.
            out.append({"task_id":row["task_id"],"platform":row.get("platform"),"registry_state":status,
                "registry_receipt_at":row["receipt_at"],"actual_run_id":valid_uuid(row.get("run_id")),
                "run_link":"explicit_metadata" if valid_uuid(row.get("run_id")) else "unknown_legacy",
                "returned_workflow_record":status in RETURNED,
                "candidate_archive_state":candidate,
                "verified_candidate_artifacts":verified,
                "export_completeness":"not_established",
                "scientific_acceptance":current_review(row,candidates,reviews,base,now,set(authorized_reviewers)),
                "archives":ars})
        return {"source":"registry_readback","registry_observed_at":d["observed_at"],"read_at":now.isoformat(),
            "scope":"private archival metadata only; no provider execution claim", "records":out}
    except (OSError,ValueError,TypeError,KeyError,OverflowError):
        return {"source":"unavailable","read_at":now.isoformat(),"records":[],"error":"registry_missing_invalid_or_changed"}


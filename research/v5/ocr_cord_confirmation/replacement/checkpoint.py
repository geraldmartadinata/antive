"""Mechanical checkpoint validation; never aggregates/displays status categories."""
from __future__ import annotations
import hashlib,json,re,subprocess
from pathlib import Path
from ..common import CONDITIONS
from ..dataset import sample_order
BASE="176eb5332d204e23765d06d79ebf6f3573d43a84"
R3="a08c1d38a08af5d84e6036bf6669ba4a3ecb5a2f"
VERSIONS={"baseline":BASE,"candidate":R3}
ROOT=Path(__file__).resolve().parents[4]
REL="research/v5/ocr_cord_confirmation/replacement"
FIELDS={"sample_ordinal","condition","image_sha256","status","exclusion_reason","error_kind","code_version"}
STATUS={"correct","empty","wrong","excluded"}
EXCLUSIONS={None,"missing","multiple_or_nonscalar","invalid_type","ambiguous_or_noninteger_format","out_of_bounds","invalid_annotation"}
ERRORS={None,"transform_error","upload_limit","unsupported_type","unreadable_image"}
ORDER=tuple((role,group) for role in VERSIONS for group in range(1,13))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def relpath(role,group):
    if (role,group) not in ORDER:raise ValueError("Invalid group")
    return f"{REL}/groups/{role}/group-{group:02d}.jsonl"
def keys(role,group):
    relpath(role,group)
    o=sorted(sample_order())[(group-1)*25:group*25]
    return [(i,c) for i in o for c in CONDITIONS]
def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate key")
        d[k]=v
    return d
def validate(raw,role,group):
    if not raw.endswith(b"\n"):raise ValueError("Noncanonical incomplete journal")
    rows=[json.loads(line,object_pairs_hook=strict) for line in raw.splitlines()]
    if len(rows)!=125 or [(r.get("sample_ordinal"),r.get("condition")) for r in rows]!=keys(role,group):
        raise ValueError("Wrong group order/count/keys")
    for r in rows:
        if set(r)!=FIELDS or type(r["sample_ordinal"]) is not int or r["code_version"]!=VERSIONS[role]:raise ValueError("Unapproved schema/runtime")
        h=r["image_sha256"];err=r["error_kind"];excluded=r["exclusion_reason"];status=r["status"]
        if status not in STATUS or excluded not in EXCLUSIONS or err not in ERRORS:raise ValueError("Invalid status schema")
        if (h is None)!=(err=="transform_error") or (h is not None and (not isinstance(h,str) or not re.fullmatch("[a-f0-9]{64}",h))):raise ValueError("Invalid transformed image SHA")
        if (status=="excluded")!=(excluded is not None):raise ValueError("Invalid exclusion status")
        if err and status not in {"empty","excluded"}:raise ValueError("App error not empty/excluded")
    for start in range(0,125,5):
        if len({r['exclusion_reason'] for r in rows[start:start+5]})!=1:raise ValueError('Eligibility not receipt-wide')
    return rows
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],stderr=subprocess.DEVNULL)
def published_prefix(repo,remote_commit):
    if not re.fullmatch("[a-f0-9]{40}",remote_commit) or git(repo,"rev-parse","refs/remotes/origin/ml-v5").decode().strip()!=remote_commit:
        raise ValueError("Publisher remote-tracking commit mismatch")
    names=git(repo,"ls-tree","-r","--name-only",remote_commit,"--",f"{REL}/groups").decode().splitlines()
    known={relpath(*k):k for k in ORDER}
    if set(names)-set(known):raise ValueError("Unexpected group path")
    present=[k for k in ORDER if relpath(*k) in names]
    if present!=list(ORDER[:len(present)]):raise ValueError("Not a contiguous complete remote prefix")
    out=[]; baseline={}
    for role,group in present:
        path=relpath(role,group);raw=git(repo,"show",f"{remote_commit}:{path}")
        rows=validate(raw,role,group)
        identities=[(r['sample_ordinal'],r['condition'],r['image_sha256'],r['exclusion_reason']) for r in rows]
        if role=='baseline':baseline[group]=identities
        elif baseline[group]!=identities:raise ValueError('Paired transform/eligibility mismatch')
        out.append({"role":role,"group":group,"sha256":sha(raw),"path":path})
    return out

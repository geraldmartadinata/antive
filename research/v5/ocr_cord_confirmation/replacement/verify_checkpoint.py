"""Mechanical CLI; prints only count/path/hash, never outcome tallies."""
import argparse,json
from pathlib import Path
from .checkpoint import published_prefix,validate,sha
def main():
    p=argparse.ArgumentParser();p.add_argument("--repo",type=Path);p.add_argument("--remote-commit");p.add_argument("--journal",type=Path);p.add_argument("--role",choices=["baseline","candidate"]);p.add_argument("--group",type=int);a=p.parse_args()
    if a.journal:
        raw=a.journal.read_bytes();validate(raw,a.role,a.group)
        print(json.dumps({"role":a.role,"group":a.group,"rows":125,"sha256":sha(raw)}))
    else:
        prefix=published_prefix(a.repo,a.remote_commit)
        print(json.dumps({"verified_groups":len(prefix),"groups":prefix}))
if __name__=="__main__":main()

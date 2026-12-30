"""Verify exact original archived scientific sources and replacement public archive."""
from .checkpoint import git,ROOT,REL,sha
ORIGINAL="af0c24c66c186e9c5de6a72c817d5947bca6b418"
PROTOCOL="research/v5/ocr_cord_confirmation/"
ORIGINAL_FILES=("CONFIRMATION_PROTOCOL.md","common.py","dataset.py","dataset_manifest.json","download_train.py","evaluate.py","requirements.txt","run_confirmation.py","run_offline.sh","sample_order.json","summarize_confirmation.py","test_confirmation.py")
NEW_FILES=("checkpoint.py","verify_checkpoint.py","verify_source.py","run_group.py","score_complete.py","test_replacement.py","download_replacement.py")
AMENDMENT=PROTOCOL+"CONFIRMATION_AMENDMENT_1.md"
def verify_source(repo,archive,remote):
    if git(repo,"rev-parse","refs/remotes/origin/ml-v5").decode().strip()!=remote:raise ValueError("Unverified remote")
    import subprocess
    subprocess.check_call(["git","-C",str(repo),"merge-base","--is-ancestor",archive,remote],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for name in ORIGINAL_FILES:
        path=PROTOCOL+name
        if (ROOT/path).read_bytes()!=git(repo,"show",f"{ORIGINAL}:{path}"):raise ValueError("Original scientific source changed")
    if sha((ROOT/AMENDMENT).read_bytes())!='22ea4e2e31015b9e0692e626f1c10306de6165607708092f35cdd879cdc7a747':raise ValueError('Published amendment SHA mismatch')
    for path in [AMENDMENT]+[REL+"/"+name for name in NEW_FILES]:
        if (ROOT/path).read_bytes()!=git(repo,"show",f"{archive}:{path}") or (ROOT/path).read_bytes()!=git(repo,"show",f"{remote}:{path}"):raise ValueError("Replacement source archive mismatch")

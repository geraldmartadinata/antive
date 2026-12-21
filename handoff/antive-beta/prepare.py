"""Build a disposable localhost demo; never edit this Git working tree."""
from pathlib import Path
import argparse
from io import BytesIO
import shutil
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BASE = "b9eead9d5685933dc5a67d5f666a1a7171138bde"
BASE_TREE = "990dacf2e69ece6e5143a321e74044bc9cac1dba"
FRONTEND = Path("design/antive-v2")
FILES = (
    "antive-regret-ebm.js", "catalog/taxonomy.js", "cek.css", "cek.html", "cek.js",
    "hasil.html", "hasil.js", "receipt-ocr.css", "receipt-ocr.js", "regret-lab.js", "shell.js",
)


def stage(output: Path, repo: Path, ref: str = BASE) -> None:
    if output.exists() or output.is_relative_to(repo) or not output.parent.is_dir():
        raise SystemExit("Choose a new directory outside of the checkout with an existing parent.")
    prefix = ["git", "-C", str(repo)]
    tree = subprocess.check_output([*prefix, "rev-parse", ref + "^{tree}"], text=True).strip()
    if tree != BASE_TREE:
        raise SystemExit("The demo requires the exact published baseline tree.")
    snapshot = subprocess.check_output([*prefix, "archive", "--format=tar", ref])
    output.mkdir()
    with tarfile.open(fileobj=BytesIO(snapshot), mode="r:") as archived:
        archived.extractall(output,filter="data")
    for name in FILES:
        source = HERE / "overlay" / name
        target = output / FRONTEND / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source,target)
    assert (output / FRONTEND / "ocr/demo/checkout-sample.png").is_file()
    print(f"Prepared demo in {output}. Run uvicorn app:app there at 127.0.0.1.")


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--out", type=Path, required=True)
    arg.add_argument("--baseline-ref", default=BASE, help="Optional local ref with the same exact tree")
    args = arg.parse_args()
    stage(args.out.resolve(),REPO,args.baseline_ref)

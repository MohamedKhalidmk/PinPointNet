"""Download the private data folders (data/processed, data/interim, data/qc) from the Hugging Face dataset when missing.

The pump curves are digitized from Xylem brochures and are not part of this repository. They are kept in a private
Hugging Face dataset, available on request. Access needs a read token in the HF_TOKEN environment variable
(on Colab, the HF_TOKEN secret) or a saved `hf auth login`.
"""
import os

OWNER = "mohamedkhaledmk7"
DATASET = "pinpointnet-data"
FOLDERS = ("processed", "interim", "qc")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")


def missing():
    return [f for f in FOLDERS if not os.path.isdir(os.path.join(DATA, f)) or not os.listdir(os.path.join(DATA, f))]


def ensure(repo_id=None):
    """Fetch any missing folder into data/, keeping the dataset's layout. Does nothing when all three are present."""
    todo = missing()
    if not todo:
        return
    from huggingface_hub import snapshot_download
    token = os.environ.get("HF_TOKEN") or None
    if repo_id is None:
        repo_id = os.environ.get("PINPOINTNET_DATASET") or f"{OWNER}/{DATASET}"
    print(f"downloading data/{', data/'.join(todo)} from the private dataset {repo_id}")
    snapshot_download(repo_id=repo_id, repo_type="dataset", local_dir=DATA, token=token,
                      allow_patterns=[f"{f}/*" for f in todo])


if __name__ == "__main__":
    ensure()
    print("data folders present:", [f for f in FOLDERS if f not in missing()])

from directory_tree import DisplayTree
import zipfile
import io
from pathlib import Path
import requests
from tqdm import tqdm

DEST = Path(".")
DEST.mkdir(parents=True, exist_ok=True)
auth = ("srirama2k", "93740f79f874d54d9cd9940599bdab5b")

# Download with progress bar
print("⬇️  Downloading...")
r = requests.get(
    "https://www.kaggle.com/api/v1/kernels/output/download/srirama2k/act-pnp1",
    params={"version_number": 13},
    auth=auth,
    stream=True,
)

total = int(r.headers.get("content-length", 0))
buf = io.BytesIO()
with tqdm(total=total, unit="B", unit_scale=True, desc="Downloading") as pbar:
    for chunk in r.iter_content(chunk_size=8192):
        buf.write(chunk)
        pbar.update(len(chunk))

# Extract with progress bar
print("\n📂 Extracting...")
buf.seek(0)
with zipfile.ZipFile(buf) as z:
    names = z.namelist()
    for file in tqdm(names, desc="Extracting", unit="file"):
        z.extract(file, DEST)

print(f"\n📦 Extracted to {DEST}\n")
DisplayTree(DEST, show_hidden=True, show_size=True)

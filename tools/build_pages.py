"""Build the static, backend-free Aiden test edition using shared browser tools."""
import argparse,hashlib,base64,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def build(destination):
    target=Path(destination).resolve()
    if target.exists() and any(target.iterdir()):raise ValueError("Build into a new or empty folder.")
    if target in (ROOT,ROOT/"static",ROOT/"pages_source"):raise ValueError("Use a separate output directory.")
    target.mkdir(parents=True,exist_ok=True)
    source=(ROOT/"static/browser_workspace.js").read_text(encoding="utf-8")
    css=re.search(r'const SITE_CSS = `(.*?)`;',source,re.S)[1]
    css_hash="sha256-"+base64.b64encode(hashlib.sha256(css.encode()).digest()).decode()
    if css_hash not in source:raise ValueError("Browser website CSS hash mismatch.")
    page=(ROOT/"pages_source/index.html").read_text(encoding="utf-8").replace("__SITE_HASH__",css_hash)
    (target/"index.html").write_text(page,encoding="utf-8")
    for name in ("style.css","page.js"):shutil.copyfile(ROOT/"pages_source"/name,target/name)
    for name in ("browser_chat.js","browser_engine_worker.js","browser_images.js","browser_workspace.js","browser_code.js","vision-mini.js","vision-mini-v1.json",*(f"vision-mini-{x}-v1.i16" for x in ("tree","forest","mountains","sunset"))):shutil.copyfile(ROOT/"static"/name,target/name)
    (target/".nojekyll").touch()
    (target/"README.md").write_text("# Aiden Aether 4.24 — GitHub Pages browser edition\n\nUpload these files to your existing Pages repository root; set Pages source to that branch and / (root). Local illustrations, website templates, and opt-in device memory need no server or model. Vision Mini generates neural landscapes from bundled weights with no GPU or paid API. Ask: Generate a neural image of a tree at sunset. Optional browser chat and model-generated code drafts download public WebLLM/model assets and requires WebGPU. Browser notes are not encrypted and stay in that origin/browser profile. Do not commit private notes or credentials. This is a static test edition, not the Python backend or GPU image engine.\n",encoding="utf-8")
    return target
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("destination");a=p.parse_args();print(build(a.destination))

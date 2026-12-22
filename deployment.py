"""Bounded private export for moving cloud state to the portable installation."""
import shutil,tempfile,threading
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from portable_ops import create_backup
from . import config,store,gallery,image_studio,evolution,tuning,workflow
LOCK=threading.Lock()
MAX_BYTES=256*1024*1024
MAX_FILES=2048

def export_response():
    if not LOCK.acquire(blocking=False):
        raise HTTPException(409,"Another export is in progress.")
    root=None
    def cleanup():
        try:
            if root is not None:shutil.rmtree(root,ignore_errors=True)
        finally:LOCK.release()
    try:
        root=Path(tempfile.mkdtemp(prefix="aiden-export-"))
        stage=root/"data";stage.mkdir()
        with image_studio.LOCK, gallery.LOCK, evolution.LOCK, workflow.LOCK:
            if any(j["status"]=="running" for j in image_studio.JOBS.values()):
                raise HTTPException(409,"Wait for image generation to finish before exporting.")
            files=[p for image in gallery.files() for p in (image,image.with_suffix(".json")) if p.is_file() and not p.is_symlink()]
            if len(files)>MAX_FILES or sum(p.stat().st_size for p in files)+store.DB.stat().st_size>MAX_BYTES:
                raise HTTPException(413,"Export exceeds 256 MiB or 2048 image files; use database backup and download images individually.")
            if shutil.disk_usage(root).free<MAX_BYTES*3:
                raise HTTPException(507,"Not enough temporary disk space for a safe export.")
            store.backup(str(stage/"nexora.sqlite3"))
            # Preserve the exact active and previous ranking revisions with the database.
            for p in (tuning.ACTIVE,evolution.BACK):
                if p.is_file() and not p.is_symlink():
                    src=p.read_text(encoding="utf-8");tuning.validate(src)
                    (stage/p.name).write_text(src,encoding="utf-8")
            docs=[p for p in workflow.folder().glob("*") if workflow.FILE.fullmatch(p.name) and p.is_file() and not p.is_symlink()]
            if sum(p.stat().st_size for p in docs)+sum(p.stat().st_size for p in files)+store.DB.stat().st_size>MAX_BYTES:raise HTTPException(413,"Export exceeds size limit.")
            if docs:
                (stage/"artifacts").mkdir()
                for p in docs:shutil.copyfile(p,stage/"artifacts"/p.name)
            (stage/"images").mkdir()
            for p in files:shutil.copyfile(p,stage/"images"/p.name)
        if sum(p.stat().st_size for p in stage.rglob("*") if p.is_file())>MAX_BYTES:
            raise HTTPException(413,"Export exceeds the 256 MiB limit.")
        dest=root/"aiden-aether-data.zip"
        create_backup(stage,dest)
        return FileResponse(dest,filename=dest.name,media_type="application/zip",background=BackgroundTask(cleanup))
    except BaseException:
        cleanup()
        raise

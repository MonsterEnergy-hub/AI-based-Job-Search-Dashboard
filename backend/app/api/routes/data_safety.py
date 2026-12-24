import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app.services.data_safety import create_backup, create_export, delete_all_local_data, restore_backup
from app.services.ai_providers import delete_api_key

router = APIRouter(prefix="/data", tags=["Datenschutz und Datensicherheit"])


class DeleteConfirmation(BaseModel):
    confirmation: str = Field(min_length=1, max_length=80)


def _archive_response(builder, filename: str):
    temp = tempfile.NamedTemporaryFile(prefix="careeros-", suffix=".zip", delete=False)
    temp.close()
    path = Path(temp.name)
    try:
        builder(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return FileResponse(
        path,
        media_type="application/zip",
        filename=filename,
        background=BackgroundTask(path.unlink, missing_ok=True),
    )


@router.get("/backup")
def download_backup():
    return _archive_response(create_backup, "careeros-backup.zip")


@router.get("/export")
def download_export():
    return _archive_response(create_export, "careeros-export.zip")


@router.post("/restore")
async def upload_restore(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Bitte ein CareerOS-Backup im ZIP-Format auswählen.")
    path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="careeros-upload-", suffix=".zip", delete=False) as temp:
            path = Path(temp.name)
            size = 0
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 100 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Das Backup darf maximal 100 MB gross sein.")
                temp.write(chunk)
        try:
            restore_backup(path)
        except zipfile.BadZipFile as exc:
            raise HTTPException(status_code=400, detail="Die ZIP-Datei ist beschädigt oder ungültig.") from exc
    finally:
        await file.close()
        if path is not None:
            path.unlink(missing_ok=True)
    return {"success": True, "message": "Backup wiederhergestellt. Bitte CareerOS neu laden."}


@router.delete("/all")
def delete_all_data(payload: DeleteConfirmation):
    if payload.confirmation != "ALLE DATEN LÖSCHEN":
        raise HTTPException(status_code=400, detail='Bitte exakt "ALLE DATEN LÖSCHEN" zur Bestätigung eingeben.')
    delete_all_local_data()
    for provider in ("openai", "anthropic", "gemini"):
        delete_api_key(provider)
    return {"success": True, "message": "Lokale CareerOS-Daten, Dokumente und Schlüsselbund-Einträge wurden gelöscht. Schlüssel aus Umgebungsvariablen bleiben davon unberührt."}

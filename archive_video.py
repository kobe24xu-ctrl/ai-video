"""Archive a finished render using the destination account's Drive client."""
import hashlib
import os
from pathlib import Path


def archive(service, source):
    from googleapiclient.http import MediaFileUpload

    folder = os.environ["VIDEO_DRIVE_FOLDER"]
    path = Path(source)
    if path.suffix.lower() not in {".mp4", ".mov", ".webm", ".mkv"} or not path.stat().st_size:
        raise ValueError("Expected a nonempty video file")
    user = service.about().get(fields="user(emailAddress)").execute()["user"]
    if user["emailAddress"].lower() != os.environ["VIDEO_DRIVE_EMAIL"].lower():
        raise PermissionError("Wrong Drive account")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "md5").hexdigest()
    request = service.files().create(
        body={"name": path.name, "parents": [folder]},
        media_body=MediaFileUpload(str(path), chunksize=16*1024*1024, resumable=True),
        fields="id,webViewLink,md5Checksum,size,parents",
    )
    result = None
    while result is None:
        _, result = request.next_chunk(num_retries=4)
    if (result["md5Checksum"] != digest or int(result["size"]) != path.stat().st_size
            or folder not in result["parents"]):
        raise IOError(f"Check uploaded file {result['id']} before retrying")
    return result["webViewLink"]

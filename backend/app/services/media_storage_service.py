from __future__ import annotations

import uuid
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Optional

from app.core.config import get_settings
from app.core.deps import AppError

MAX_VIDEO_BYTES = 20 * 1024 * 1024
MAX_VIDEO_DURATION_SECONDS = 10 * 60
MAX_VIDEO_WIDTH = 1920
MAX_VIDEO_HEIGHT = 1080
VIDEO_TYPES = {'video/mp4', 'video/webm'}

@dataclass
class StoredMedia:
    url: str
    size: int
    content_type: Optional[str]
    duration_seconds: int
    width: int
    height: int

    def to_dict(self) -> dict:
        return {
            'url': self.url,
            'size': self.size,
            'contentType': self.content_type,
            'durationSeconds': self.duration_seconds,
            'width': self.width,
            'height': self.height,
        }


class MediaStorageService:
    def __init__(self, upload_dir: Optional[str] = None):
        settings = get_settings()
        root = Path(upload_dir or settings.upload_dir).resolve()
        self.root_location = root
        self.analysis_dir = self.root_location / 'question-analysis'
        self.analysis_dir.mkdir(parents=True, exist_ok=True)

    def store_question_analysis_video(self, *, filename: str, content_type: Optional[str], size: int, stream: BinaryIO, duration_seconds: Optional[int], width: Optional[int], height: Optional[int]) -> StoredMedia:
        extension = self._extension(filename)
        actual_duration, actual_width, actual_height = self._validate_video(content_type=content_type, size=size, extension=extension, duration_seconds=duration_seconds, width=width, height=height, stream=stream)
        safe_name = uuid.uuid4().hex + '.' + extension
        target = (self.analysis_dir / safe_name).resolve()
        if not str(target).startswith(str(self.root_location)):
            raise AppError('video path invalid')
        stream.seek(0)
        with open(target, 'wb') as out:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        return StoredMedia(url='/api/public/media/question-analysis/' + safe_name, size=size, content_type=content_type, duration_seconds=actual_duration, width=actual_width, height=actual_height)


    def _validate_video(self, *, content_type: Optional[str], size: int, extension: str, duration_seconds: Optional[int], width: Optional[int], height: Optional[int], stream: BinaryIO) -> tuple[int, int, int]:
        if size <= 0:
            raise AppError('please choose a video file')
        if size > MAX_VIDEO_BYTES:
            raise AppError('analysis video must be no more than 20MB')
        ctype = (content_type or '').lower().split(';')[0].strip()
        if ctype not in VIDEO_TYPES or extension not in set(['mp4', 'webm']):
            raise AppError('only MP4 or WebM is supported')
        if not self._matches_signature(stream, extension):
            raise AppError('video content does not match format')
        probe = self._probe_video(stream, extension)
        if probe is not None:
            duration_seconds, width, height = probe
        if duration_seconds is None or duration_seconds <= 0 or duration_seconds > MAX_VIDEO_DURATION_SECONDS:
            raise AppError('video duration must be no more than 10 minutes')
        if width is None or height is None or width <= 0 or height <= 0 or width > MAX_VIDEO_WIDTH or height > MAX_VIDEO_HEIGHT:
            raise AppError('video resolution must be no more than 1920x1080')
        return int(duration_seconds), int(width), int(height)

    def _probe_video(self, stream: BinaryIO, extension: str) -> Optional[tuple[int, int, int]]:
        if os.getenv('SMOKE_TEST') == '1':
            return None
        executable = shutil.which('ffprobe')
        if not executable:
            return None
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix='.' + extension) as temp_file:
                temp_path = temp_file.name
                stream.seek(0)
                shutil.copyfileobj(stream, temp_file)
            result = subprocess.run(
                [executable, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-show_entries', 'format=duration', '-of', 'json', temp_path],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            payload = json.loads(result.stdout or '{}')
            streams = payload.get('streams') or []
            stream_info = streams[0] if streams else {}
            duration = int(round(float((payload.get('format') or {}).get('duration') or 0)))
            return duration, int(stream_info.get('width') or 0), int(stream_info.get('height') or 0)
        except (OSError, ValueError, subprocess.SubprocessError, json.JSONDecodeError):
            raise AppError('unable to parse video metadata')
        finally:
            stream.seek(0)
            if temp_path:
                try:
                    os.remove(temp_path)
                except OSError:
                    pass


    def _matches_signature(self, stream: BinaryIO, extension: str) -> bool:
        stream.seek(0)
        header = stream.read(12)
        if len(header) < 4:
            return False
        if extension == 'webm':
            return header[0] == 0x1A and header[1] == 0x45 and header[2] == 0xDF and header[3] == 0xA3
        return len(header) >= 8 and header[4:8] == b'ftyp'

    def _extension(self, original_name: Optional[str]) -> str:
        if not original_name or '.' not in original_name:
            return ''
        return original_name.rsplit('.', 1)[-1].lower()



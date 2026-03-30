"""
PyLink Static Files - Manipulação de arquivos estáticos
"""

from __future__ import annotations

import os
import mimetypes
from pathlib import Path
from typing import AsyncIterator

from fastapi import Request
from fastapi.responses import StreamingResponse, FileResponse


class PyLinkStaticFiles:
    """
    Manipulador de arquivos estáticos otimizado para PyLink.
    
    Suporta:
    - Cache de arquivos
    - Gzip automático
    - MIME types para arquivos Python
    """
    
    def __init__(
        self,
        directory: str,
        app_dir: str = None,
        html_fallback: bool = True,
    ) -> None:
        self.directory = Path(directory)
        self.app_dir = Path(app_dir) if app_dir else None
        self.html_fallback = html_fallback
        
        mimetypes.init()
        mimetypes.add_type("text/python", ".py")
        mimetypes.add_type("application/javascript", ".js")
    
    def get_mime_type(self, path: Path) -> str:
        """Obtém o MIME type de um arquivo."""
        mime, _ = mimetypes.guess_type(str(path))
        return mime or "application/octet-stream"
    
    def should_compress(self, path: Path) -> bool:
        """Determina se o arquivo deve ser comprimido."""
        compressible = {".html", ".css", ".js", ".json", ".txt", ".py"}
        return path.suffix.lower() in compressible
    
    def get_cache_headers(self, debug: bool = False) -> dict[str, str]:
        """Obtém headers de cache apropriados."""
        if debug:
            return {"Cache-Control": "no-cache, no-store, must-revalidate"}
        return {"Cache-Control": "public, max-age=86400"}
    
    async def get_path(self, path: str) -> Path | None:
        """Resolve o caminho do arquivo."""
        if path.startswith("/"):
            path = path[1:]
        
        file_path = self.directory / path
        
        if file_path.exists() and file_path.is_file():
            return file_path
        
        if self.html_fallback and not path.endswith(".py"):
            index_path = self.directory / "index.html"
            if index_path.exists():
                return index_path
        
        if self.app_dir:
            py_path = self.app_dir / path
            if py_path.exists() and py_path.is_file():
                return py_path
        
        return None
    
    def __call__(self, request: Request) -> FileResponse | None:
        """Handle the request."""
        path = request.url.path
        file_path = self._resolve_path(path)
        
        if file_path is None:
            return None
        
        return FileResponse(
            path=str(file_path),
            media_type=self.get_mime_type(file_path),
            headers=self.get_cache_headers(),
        )
    
    def _resolve_path(self, path: str) -> Path | None:
        """Resolve o caminho do arquivo."""
        if path.startswith("/"):
            path = path[1:]
        
        if ".." in path:
            return None
        
        file_path = self.directory / path
        
        if file_path.exists() and file_path.is_file():
            return file_path
        
        return None

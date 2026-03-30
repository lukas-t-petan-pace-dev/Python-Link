"""
PyLink Server - Servidor FastAPI para aplicações PyLink

Fornece:
- Servir arquivos estáticos
- Renderização SSR de componentes
- Hot reload para desenvolvimento
- API de componentes
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable, Type

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.gzip import GZipMiddleware

__all__ = ["create_app", "PyLinkServer"]


class PyLinkServer:
    """
    Servidor PyLink baseado em FastAPI.
    
    Gerencia:
    - Arquivos estáticos
    - Templates HTML
    - Componentes Python
    - Hot reload em desenvolvimento
    """
    
    def __init__(
        self,
        static_dir: str = "static",
        templates_dir: str = "templates",
        app_dir: str = "app",
        port: int = 8000,
        host: str = "127.0.0.1",
        debug: bool = False,
    ) -> None:
        self.static_dir = Path(static_dir)
        self.templates_dir = Path(templates_dir)
        self.app_dir = Path(app_dir)
        self.port = port
        self.host = host
        self.debug = debug
        
        self.app: FastAPI | None = None
        self._component_cache: dict[str, Any] = {}
    
    def create_app(self) -> FastAPI:
        """Cria e configura a aplicação FastAPI."""
        
        self.app = FastAPI(
            title="PyLink Application",
            debug=self.debug,
            docs_url="/docs" if self.debug else None,
            redoc_url="/redoc" if self.debug else None,
        )
        
        self.app.add_middleware(GZipMiddleware, minimum_size=500)
        
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        if self.static_dir.exists():
            self.app.mount(
                "/static",
                StaticFiles(directory=str(self.static_dir)),
                name="static"
            )
        
        self.app.add_route("/pylink-runtime.js", self.serve_runtime)
        self.app.add_route("/pylink-components.js", self.serve_components_js)
        
        self.app.add_api_route("/", self.serve_index)
        self.app.add_api_route("/{path:path}", self.serve_path)
        
        self.app.add_api_route("/api/components", self.list_components)
        self.app.add_api_route("/api/components/{name}", self.get_component)
        self.app.add_api_route("/api/components/{name}/render", self.render_component)
        
        return self.app
    
    async def serve_runtime(self, request: Request) -> Response:
        """Serve o arquivo runtime.js."""
        runtime_path = Path(__file__).parent.parent / "runtime" / "pylink-runtime.js"
        
        if runtime_path.exists():
            content = runtime_path.read_text(encoding="utf-8")
            return Response(
                content=content,
                media_type="application/javascript",
                headers={"Cache-Control": "no-cache" if self.debug else "public, max-age=86400"}
            )
        
        return Response(status_code=404, content="Runtime not found")
    
    async def serve_components_js(self, request: Request) -> Response:
        """Serve arquivos JavaScript gerados para componentes."""
        return Response(
            content="// PyLink Components JS",
            media_type="application/javascript",
        )
    
    async def serve_index(self, request: Request) -> HTMLResponse:
        """Serve a página inicial."""
        index_file = self.templates_dir / "index.html"
        
        if index_file.exists():
            content = index_file.read_text(encoding="utf-8")
            return HTMLResponse(content=content)
        
        return HTMLResponse(content=self._default_html())
    
    async def serve_path(self, request: Request, path: str) -> Response:
        """Serve arquivos baseado no caminho."""
        
        if path.startswith("app/"):
            py_file = Path(path)
            if py_file.exists() and py_file.suffix == ".py":
                content = py_file.read_text(encoding="utf-8")
                return Response(
                    content=content,
                    media_type="text/plain",
                    headers={
                        "Cache-Control": "no-cache" if self.debug else "public, max-age=3600",
                        "Access-Control-Allow-Origin": "*"
                    }
                )
        
        static_file = self.static_dir / path
        if static_file.exists() and static_file.is_file():
            return FileResponse(str(static_file))
        
        return HTMLResponse(content=self._default_html())
    
    async def list_components(self) -> JSONResponse:
        """Lista todos os componentes disponíveis."""
        components = []
        
        if self.app_dir.exists():
            components_dir = self.app_dir / "components"
            if components_dir.exists():
                for py_file in components_dir.glob("*.py"):
                    if py_file.stem != "__init__":
                        components.append({
                            "name": py_file.stem,
                            "path": f"/app/components/{py_file.name}"
                        })
        
        return JSONResponse(content={"components": components})
    
    async def get_component(self, request: Request, name: str) -> JSONResponse:
        """Obtém informações de um componente específico."""
        
        component_file = self.app_dir / "components" / f"{name}.py"
        
        if component_file.exists():
            content = component_file.read_text(encoding="utf-8")
            return JSONResponse(content={
                "name": name,
                "source": content,
                "path": f"/app/components/{name}.py"
            })
        
        return JSONResponse(
            content={"error": "Component not found"},
            status_code=404
        )
    
    async def render_component(
        self,
        request: Request,
        name: str
    ) -> JSONResponse:
        """Renderiza um componente com as props fornecidas."""
        
        try:
            props = await request.json()
        except Exception:
            props = {}
        
        html = await self._render_python_component(name, props)
        
        return JSONResponse(content={"html": html})
    
    async def _render_python_component(
        self,
        name: str,
        props: dict[str, Any]
    ) -> str:
        """Renderiza um componente Python no servidor (SSR)."""
        
        try:
            import importlib.util
            
            component_file = self.app_dir / "components" / f"{name}.py"
            
            if not component_file.exists():
                return f"<div>Component {name} not found</div>"
            
            spec = importlib.util.spec_from_file_location(
                f"pylink.components.{name}",
                str(component_file)
            )
            
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if isinstance(attr, type) and hasattr(attr, "render"):
                        from pylink.core.component import PyComponent
                        if issubclass(attr, PyComponent) and attr != PyComponent:
                            component = attr(**props)
                            return component.render()
            
            return f"<div>No component class found in {name}.py</div>"
            
        except Exception as e:
            return f"<div class='pylink-error'>Error rendering {name}: {str(e)}</div>"
    
    def _default_html(self) -> str:
        """Retorna HTML padrão quando não há template."""
        return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PyLink</title>
    <script src="/pylink-runtime.js"></script>
</head>
<body>
    <div id="app">
        <h1>PyLink Running!</h1>
        <p>Create templates/index.html to customize this page.</p>
    </div>
</body>
</html>"""
    
    def run(self) -> None:
        """Executa o servidor."""
        import uvicorn
        
        if not self.app:
            self.create_app()
        
        uvicorn.run(
            self.app,
            host=self.host,
            port=self.port,
            reload=self.debug,
            log_level="info",
        )


def create_app(
    static_dir: str = "static",
    templates_dir: str = "templates",
    app_dir: str = "app",
    debug: bool = False,
) -> FastAPI:
    """
    Factory function para criar uma aplicação PyLink.
    
    Args:
        static_dir: Diretório de arquivos estáticos
        templates_dir: Diretório de templates HTML
        app_dir: Diretório de componentes Python
        debug: Modo debug
    
    Returns:
        FastAPI application
    """
    server = PyLinkServer(
        static_dir=static_dir,
        templates_dir=templates_dir,
        app_dir=app_dir,
        debug=debug,
    )
    return server.create_app()

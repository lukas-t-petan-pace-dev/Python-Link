"""
PyLink CLI - Interface de linha de comando para PyLink

Comandos disponíveis:
- pylink new <nome>     : Cria um novo projeto
- pylink dev            : Inicia servidor de desenvolvimento com hot reload
- pylink build          : Gera versão estática para produção
- pylink run            : Executa em modo servidor
- pylink --version      : Mostra versão
"""

from __future__ import annotations

import sys
import os
import shutil
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

__version__ = "0.1.0"

app = typer.Typer(
    name="pylink",
    help="PyLink - Python no frontend usando só a tag <link>",
    add_completion=False,
)
console = Console()


def version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold blue]PyLink[/bold blue] version [green]{__version__}[/green]")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    )
) -> None:
    """PyLink - Framework web que permite integrar arquivos Python no frontend."""
    pass


@app.command("new")
def new_command(
    name: str = typer.Argument(..., help="Nome do projeto a ser criado"),
    template: str = typer.Option(
        "default",
        "--template",
        "-t",
        help="Template do projeto (default, minimal, full)",
    ),
) -> None:
    """
    Cria um novo projeto PyLink.
    
    Exemplo:
        pylink new meu-projeto
    """
    project_path = Path.cwd() / name
    
    if project_path.exists():
        console.print(f"[red]Erro:[/red] O diretório '{name}' já existe")
        raise typer.Exit(1)
    
    console.print(f"[bold green]Criando projeto:[/bold green] {name}")
    
    project_path.mkdir(parents=True)
    
    create_project_structure(project_path, name, template)
    
    console.print(f"""
[bold green]✓[/bold green] Projeto '{name}' criado com sucesso!

Para começar:
    cd {name}
    pylink dev
""")


def create_project_structure(project_path: Path, name: str, template: str) -> None:
    """Cria a estrutura de pastas e arquivos do projeto."""
    
    dirs = [
        "app/components",
        "app/services",
        "app/pages",
        "static",
        "templates",
    ]
    
    for dir_path in dirs:
        (project_path / dir_path).mkdir(parents=True, exist_ok=True)
    
    files = {
        "pylink.json": create_pylink_json(name),
        "main.html": create_main_html(),
        "pyproject.toml": create_pyproject_toml(name),
        "app/__init__.py": '"""App package"""',
        "app/components/__init__.py": '"""Components package"""',
        "app/services/__init__.py": '"""Services package"""',
        "app/pages/__init__.py": '"""Pages package"""',
        "app/main.py": create_main_app(),
        "static/style.css": create_style_css(),
    }
    
    for file_path, content in files.items():
        full_path = project_path / file_path
        full_path.write_text(content, encoding="utf-8")
    
    create_sample_components(project_path)


def create_pylink_json(name: str) -> str:
    return f'''{{
  "name": "{name}",
  "version": "0.1.0",
  "description": "PyLink Project",
  "port": 8000,
  "host": "127.0.0.1",
  "static_dir": "static",
  "templates_dir": "templates",
  "app_dir": "app",
  "index": "main.html",
  "python": {{
    "entry": "app/main.py"
  }},
  "build": {{
    "output": "dist",
    "minify": true,
    "source_maps": false
  }}
}}
'''


def create_main_html() -> str:
    return '''<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PyLink App</title>
    <link rel="stylesheet" href="/static/style.css">
    <!-- Load PyLink Runtime -->
    <script src="/pylink-runtime.js"></script>
    <!-- Load Python Components -->
    <link rel="pylink" href="/app/components/counter.py" type="text/python">
</head>
<body>
    <div id="app">
        <h1>Bem-vindo ao PyLink!</h1>
        
        <!-- Exemplo de componente -->
        <py-counter titulo="Contador" inicial="0"></py-counter>
    </div>
    
    <script>
        // Initialize PyLink when DOM is ready
        document.addEventListener('DOMContentLoaded', async () => {
            await PyLink.init({ debug: true });
        });
    </script>
</body>
</html>
'''


def create_pyproject_toml(name: str) -> str:
    return f'''[project]
name = "{name}"
version = "0.1.0"
description = "PyLink Project"
requires-python = ">=3.10"

[project.optional-dependencies]
dev = [
    "pylink>=0.1.0",
]

[tool.pylink]
app = "app.main:app"
'''


def create_main_app() -> str:
    return '''"""
PyLink Application Main Module
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pathlib import Path
import os

app = FastAPI(title="PyLink App")

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR.parent / "templates"

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main HTML file."""
    index_file = TEMPLATES_DIR / "index.html"
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    
    return """<!DOCTYPE html>
<html>
<head><title>PyLink</title></head>
<body>
    <h1>PyLink App Running!</h1>
    <p>Create templates/index.html to customize this page.</p>
</body>
</html>"""


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
'''


def create_style_css() -> str:
    return '''/* PyLink Default Styles */

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
    line-height: 1.6;
    color: #333;
    background: #f5f5f5;
    min-height: 100vh;
}

#app {
    max-width: 1200px;
    margin: 0 auto;
    padding: 2rem;
}

h1, h2, h3 {
    color: #2c3e50;
    margin-bottom: 1rem;
}

.pylink-error {
    background: #fee;
    border: 1px solid #fcc;
    color: #c33;
    padding: 1rem;
    border-radius: 4px;
    margin: 1rem 0;
}

/* Component Styles */
.counter {
    background: white;
    padding: 2rem;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    text-align: center;
    max-width: 300px;
    margin: 2rem auto;
}

.counter-value {
    font-size: 3rem;
    font-weight: bold;
    color: #3498db;
    margin: 1rem 0;
}

.counter button {
    background: #3498db;
    color: white;
    border: none;
    padding: 0.5rem 1.5rem;
    font-size: 1rem;
    border-radius: 4px;
    cursor: pointer;
    margin: 0.25rem;
    transition: background 0.2s;
}

.counter button:hover {
    background: #2980b9;
}

.counter button:active {
    transform: scale(0.98);
}
'''


def create_sample_components(project_path: Path) -> None:
    counter_py = '''"""
PyLink Counter Component
Exemplo de componente reativo com estado
"""

from pylink import PyComponent, State, state


class Counter(PyComponent):
    """
    Componente de contador reativo.
    
    Uso no HTML:
        <py-counter titulo="Meu Contador" inicial="0"></py-counter>
    """
    
    def __init__(self, titulo: str = "Contador", inicial: int = 0, **props):
        super().__init__(**props)
        self.props.titulo = titulo
        self.count = state(int(inicial))
    
    def render(self) -> str:
        return f"""
            <div class="counter" data-pylink-id="{self._get_id()}">
                <h3>{self.props.titulo}</h3>
                <div class="counter-value">{self.count.value}</div>
                <div class="counter-buttons">
                    <button @click="decrementar">-</button>
                    <button @click="incrementar">+</button>
                </div>
            </div>
        """
    
    def incrementar(self) -> None:
        """Incrementa o contador."""
        self.count.value += 1
    
    def decrementar(self) -> None:
        """Decrementa o contador."""
        self.count.value -= 1
'''
    
    card_py = '''"""
PyLink Card Component
Exemplo de componente com props
"""

from pylink import PyComponent, Props


class Card(PyComponent):
    """
    Componente de card simples.
    
    Uso no HTML:
        <py-card titulo="Título" cor="azul">Conteúdo aqui</py-card>
    """
    
    def __init__(
        self, 
        titulo: str = "Card", 
        cor: str = "#3498db",
        **props
    ):
        super().__init__(**props)
        self.props.titulo = titulo
        self.props.cor = cor
    
    def render(self) -> str:
        return f"""
            <div class="card" style="border-left: 4px solid {self.props.cor}">
                <h3 class="card-title">{self.props.titulo}</h3>
                <div class="card-content">
                    {{children}}
                </div>
            </div>
        """
'''
    
    (project_path / "app/components/__init__.py").write_text(
        '"""Components - PyLink Components\\n\\n'
        'Available:\\n'
        '    - Counter: Simple counter component\\n'
        '    - Card: Simple card component\\n'
        '"""\\n'
        'from pylink.components.counter import Counter\\n'
        'from pylink.components.card import Card\\n',
        encoding="utf-8"
    )
    
    components_dir = project_path / "pylink" / "components"
    components_dir.mkdir(parents=True, exist_ok=True)
    
    (components_dir / "__init__.py").write_text('"""PyLink Built-in Components"""', encoding="utf-8")
    (components_dir / "counter.py").write_text(counter_py, encoding="utf-8")
    (components_dir / "card.py").write_text(card_py, encoding="utf-8")


@app.command("dev")
def dev_command(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host do servidor"),
    port: int = typer.Option(8000, "--port", "-p", help="Porta do servidor"),
    reload: bool = typer.Option(True, "--reload/--no-reload", help="Hot reload"),
) -> None:
    """
    Inicia servidor de desenvolvimento com hot reload.
    
    Exemplo:
        pylink dev
        pylink dev --host 0.0.0.0 --port 3000
    """
    import uvicorn
    from watchfiles import run_filter
    
    console.print(f"""
[bold blue]PyLink Development Server[/bold blue]
    
Host: [green]{host}[/green]
Port: [green]{port}[/green]
Hot Reload: [green]{'Ativado' if reload else 'Desativado'}[/green]

Acesse: http://{host}:{port}
    """)
    
    config = load_pylink_config()
    if config:
        app_path = config.get("python", {}).get("entry", "app.main:app")
    else:
        app_path = "app.main:app"
    
    uvicorn.run(
        app_path,
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )


@app.command("run")
def run_command(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host do servidor"),
    port: int = typer.Option(8000, "--port", "-p", help="Porta do servidor"),
) -> None:
    """
    Executa o servidor em modo produção.
    
    Exemplo:
        pylink run
        pylink run --port 8080
    """
    import uvicorn
    
    config = load_pylink_config()
    if config:
        app_path = config.get("python", {}).get("entry", "app.main:app")
        host = config.get("host", host)
        port = config.get("port", port)
    else:
        app_path = "app.main:app"
    
    console.print(f"""
[bold blue]PyLink Server[/bold blue]
    
Host: [green]{host}[/green]
Port: [green]{port}[/green]

Acesse: http://{host}:{port}
    """)
    
    uvicorn.run(
        app_path,
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )


@app.command("build")
def build_command(
    output: str = typer.Option("dist", "--output", "-o", help="Diretório de saída"),
    minify: bool = typer.Option(True, "--minify/--no-minify", help="Minificar arquivos"),
) -> None:
    """
    Gera versão estática otimizada para produção.
    
    Exemplo:
        pylink build
        pylink build --output ./build
    """
    from pathlib import Path
    
    config = load_pylink_config()
    output_dir = Path.cwd() / output
    
    console.print(f"""
[bold blue]PyLink Build[/bold blue]

Output: [green]{output_dir}[/green]
Minify: [green]{'Sim' if minify else 'Não'}[/green]
    """)
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    static_dir = Path.cwd() / config.get("static_dir", "static")
    templates_dir = Path.cwd() / config.get("templates_dir", "templates")
    
    if static_dir.exists():
        shutil.copytree(static_dir, output_dir / "static", dirs_exist_ok=True)
        console.print(f"[green]✓[/green] Copiados arquivos estáticos")
    
    for html_file in templates_dir.glob("*.html"):
        shutil.copy2(html_file, output_dir / html_file.name)
        console.print(f"[green]✓[/green] Copiado {html_file.name}")
    
    console.print(f"""
[bold green]Build concluído![/bold green]

Arquivos em: {output_dir}

Para servir:
    cd {output}
    python -m http.server 8000
    """)


def load_pylink_config() -> dict | None:
    """Carrega configuração do pylink.json."""
    config_path = Path.cwd() / "pylink.json"
    if config_path.exists():
        import json
        return json.loads(config_path.read_text(encoding="utf-8"))
    return None


if __name__ == "__main__":
    app()

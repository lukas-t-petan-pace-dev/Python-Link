"""
PyComponent - Classe base para componentes PyLink

Permite criar componentes reutilizáveis em Python que podem ser
renderizados no frontend via Pyodide ou no servidor via FastAPI.
"""

from __future__ import annotations

import json
from typing import Any, Callable, TypeVar, Generic
from dataclasses import dataclass, field
from functools import wraps
import re


T = TypeVar("T")


@dataclass
class State(Generic[T]):
    """
    Classe para gerenciar estado reativo.
    
    Uso:
        count = State(0)
        count.value += 1  # Isso acionará re-render
    """
    _value: T
    _listeners: list[Callable[[T], None]] = field(default_factory=list)
    _component: PyComponent | None = None
    
    @property
    def value(self) -> T:
        return self._value
    
    @value.setter
    def value(self, new_value: T) -> None:
        old_value = self._value
        self._value = new_value
        self._notify(old_value, new_value)
    
    def _notify(self, old_value: T, new_value: T) -> None:
        for listener in self._listeners:
            listener(new_value)
        if self._component:
            self._component._trigger_update()
    
    def subscribe(self, callback: Callable[[T], None]) -> None:
        self._listeners.append(callback)
    
    def __repr__(self) -> str:
        return f"State({self._value!r})"
    
    def __int__(self) -> int:
        return int(self._value)  # type: ignore
    
    def __float__(self) -> float:
        return float(self._value)  # type: ignore
    
    def __str__(self) -> str:
        return str(self._value)
    
    def __bool__(self) -> bool:
        return bool(self._value)
    
    def __add__(self, other: Any) -> Any:
        return self._value + other
    
    def __radd__(self, other: Any) -> Any:
        return other + self._value
    
    def __sub__(self, other: Any) -> Any:
        return self._value - other
    
    def __rsub__(self, other: Any) -> Any:
        return other - self._value
    
    def __mul__(self, other: Any) -> Any:
        return self._value * other
    
    def __rmul__(self, other: Any) -> Any:
        return other * self._value
    
    def __eq__(self, other: Any) -> bool:
        return self._value == other
    
    def __ne__(self, other: Any) -> bool:
        return self._value != other
    
    def __lt__(self, other: Any) -> bool:
        return self._value < other
    
    def __le__(self, other: Any) -> bool:
        return self._value <= other
    
    def __gt__(self, other: Any) -> bool:
        return self._value > other
    
    def __ge__(self, other: Any) -> bool:
        return self._value >= other


def state(initial_value: T) -> State[T]:
    """
    Decorator/função para criar estado reativo.
    
    Uso em classe:
        class MyComponent(PyComponent):
            count = state(0)
    """
    return State(initial_value)


class Props:
    """
    Classe para representar as propriedades (props) de um componente.
    
    Uso:
        props = Props(titulo="Olá", cor="azul")
        print(props.titulo)  # "Olá"
    """
    
    def __init__(self, **kwargs: Any) -> None:
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    def __repr__(self) -> str:
        attrs = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"Props({attrs})"
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Props:
        """Cria Props a partir de um dicionário."""
        return cls(**data)
    
    def to_dict(self) -> dict[str, Any]:
        """Converte Props para dicionário."""
        return self.__dict__.copy()
    
    def get(self, key: str, default: Any = None) -> Any:
        """Obtém um valor com valor padrão."""
        return getattr(self, key, default)


class PyComponent:
    """
    Classe base para componentes PyLink.
    
    Herde dessa classe para criar componentes reutilizáveis.
    
    Exemplo:
        class Card(PyComponent):
            def __init__(self, titulo: str = "", cor: str = "azul"):
                super().__init__()
                self.titulo = titulo
                self.cor = cor
            
            def render(self) -> str:
                return f"""
                    <div class="card" style="border-color: {self.cor}">
                        <h2>{self.titulo}</h2>
                    </div>
                """
    """
    
    tag_name: str = "py-component"
    props: Props = Props()
    _state: dict[str, Any] = field(default_factory=dict)
    _event_handlers: dict[str, Callable[..., Any]] = field(default_factory=dict)
    _children: list[str] = field(default_factory=list)
    _is_mounted: bool = False
    
    def __init__(self, **props: Any) -> None:
        self.props = Props(**props)
        self._state = {}
        self._event_handlers = {}
        self._children = []
        self._is_mounted = False
        self._setup_state()
    
    def _setup_state(self) -> None:
        for attr_name in dir(self.__class__):
            attr = getattr(self.__class__, attr_name, None)
            if isinstance(attr, State):
                state_instance = State(attr._value)
                state_instance._component = self
                state_instance._listeners = list(attr._listeners)
                self._state[attr_name] = state_instance
                setattr(self, attr_name, state_instance)
    
    def _trigger_update(self) -> None:
        """Aciona re-render do componente."""
        if self._is_mounted:
            self._update()
    
    def _update(self) -> None:
        """Atualiza o DOM com o novo HTML."""
        import js
        element = js.document.querySelector(f"[data-pylink-id='{self._get_id()}']")
        if element:
            new_html = self.render()
            element.innerHTML = new_html
            self._attach_events()
    
    def _get_id(self) -> str:
        """Obtém o ID único do componente."""
        if not hasattr(self, "_id"):
            import uuid
            self._id = str(uuid.uuid4())[:8]
        return self._id
    
    def _attach_events(self) -> None:
        """Anexa manipuladores de eventos aos elementos."""
        import js
        
        for attr_name in dir(self):
            if attr_name.startswith("on_"):
                event_type = attr_name[3:]
                elements = js.document.querySelectorAll(
                    f"[data-pylink-id='{self._get_id()}'] [{event_type}]"
                )
                
                def make_handler(method_name: str):
                    def handler(event):
                        method = getattr(self, method_name)
                        method(event)
                    return handler
                
                for element in elements:
                    event_attr = element.getAttribute(event_type)
                    if event_attr:
                        method_name = event_attr
                        element.addEventListener(
                            event_type, 
                            make_handler(method_name)
                        )
    
    def on_click(self, handler: Callable[..., Any]) -> Callable[..., Any]:
        """
        Decorador para registrar manipuladores de eventos.
        
        Uso:
            @component.on_click
            def incrementar(self):
                self.count.value += 1
        """
        @wraps(handler)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return handler(*args, **kwargs)
        
        handler_name = handler.__name__
        self._event_handlers[handler_name] = wrapper
        return wrapper
    
    def mount(self) -> None:
        """Called when component is mounted to DOM."""
        self._is_mounted = True
        self._attach_events()
    
    def unmount(self) -> None:
        """Called when component is unmounted from DOM."""
        self._is_mounted = False
    
    def render(self) -> str:
        """
        Renderiza o componente como HTML.
        
        Subclasses devem sobrescrever este método.
        
        Returns:
            str: HTML do componente
        """
        return ""
    
    def _render_with_children(self) -> str:
        """Renderiza o componente com seus filhos."""
        html = self.render()
        if self._children:
            children_html = "".join(self._children)
            html = html.replace("{{children}}", children_html)
        return html
    
    @classmethod
    def get_tag_name(cls) -> str:
        """Retorna o nome da tag HTML do componente."""
        if cls.tag_name == "py-component":
            return cls.__name__.lower().replace("Component", "-").replace("_", "-")
        return cls.tag_name
    
    @classmethod
    def to_html(cls, **props: Any) -> str:
        """
        Renderiza o componente como HTML estático (para SSR).
        
        Returns:
            str: HTML do componente
        """
        component = cls(**props)
        return component.render()
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} props={self.props!r}>"


def component(cls: type[PyComponent]) -> type[PyComponent]:
    """
    Decorador para registrar uma classe como componente PyLink.
    
    Uso:
        @component
        class Card(PyComponent):
            def render(self):
                return f"<div>{self.props.titulo}</div>"
    """
    return cls


def render(component: PyComponent) -> str:
    """
    Função helper para renderizar um componente.
    
    Args:
        component: Instância do componente
    
    Returns:
        HTML renderizado
    """
    return component.render()

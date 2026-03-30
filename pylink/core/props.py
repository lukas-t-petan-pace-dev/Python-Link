"""
Props - Sistema de propriedades para componentes PyLink
"""

from __future__ import annotations

from typing import Any


class Props:
    """
    Classe para representar as propriedades (props) de um componente.
    
    Props são passadas como atributos HTML e permitem a comunicação
    entre componentes pais e filhos.
    
    Exemplo:
        # HTML: <py-card titulo="Olá" cor="azul"></py-card>
        
        # Python:
        class Card(PyComponent):
            def render(self):
                return f"<div class='{self.props.cor}'>{self.props.titulo}</div>"
    """
    
    def __init__(self, **kwargs: Any) -> None:
        object.__setattr__(self, "_data", {})
        for key, value in kwargs.items():
            self._data[key] = value
    
    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            return object.__getattribute__(self, name)
        return self._data.get(name)
    
    def __setattr__(self, name: str, value: Any) -> None:
        if name.startswith("_"):
            object.__setattr__(self, name, value)
        else:
            self._data[name] = value
    
    def __repr__(self) -> str:
        return f"Props({self._data!r})"
    
    def __iter__(self):
        return iter(self._data.items())
    
    @property
    def data(self) -> dict[str, Any]:
        return self._data.copy()
    
    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
    
    def has(self, key: str) -> bool:
        return key in self._data
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Props:
        return cls(**data)
    
    def to_dict(self) -> dict[str, Any]:
        return self._data.copy()


class Children:
    """
    Classe para representar filhos de um componente.
    
    Exemplo:
        # HTML: <py-layout><div>Conteúdo</div></py-layout>
    """
    
    def __init__(self, *items: Any) -> None:
        self._items = list(items)
    
    def __repr__(self) -> str:
        return f"Children({self._items!r})"
    
    def __iter__(self):
        return iter(self._items)
    
    def __len__(self) -> int:
        return len(self._items)
    
    def __str__(self) -> str:
        return "".join(str(item) for item in self._items)
    
    @property
    def data(self) -> list[Any]:
        return self._items.copy()

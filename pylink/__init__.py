"""
PyLink - Framework web que permite integrar arquivos Python no frontend
usando a tag <link rel="pylink">

Slogan: "Python no frontend usando só a tag <link>"
"""

__version__ = "0.1.0"
__author__ = "PyLink Team"

from pylink.core.component import PyComponent, State, state
from pylink.core.props import Props

__all__ = [
    "__version__",
    "PyComponent", 
    "State",
    "state",
    "Props",
]

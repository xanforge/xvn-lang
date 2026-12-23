"""Xvn — a programming language by Blxkhearted Xvn."""
__version__ = "2.0.0"
from .interpreter import Interpreter
from .parser import parse
from .errors import XvnError
from .limits import Limits
__all__ = ["Interpreter", "parse", "XvnError", "Limits", "__version__"]

"""Gerador de Números da Mega-Sena.

Pacote com o núcleo de geração/análise, estatísticas sobre o histórico real de
sorteios, atualizador de dados e interface gráfica (Tkinter).
"""

from mega_sena.core import METHODS, SorteadorMegaSena

__version__ = "3.0.0"
__all__ = ["SorteadorMegaSena", "METHODS", "__version__"]

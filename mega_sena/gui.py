"""Interface gráfica (Tkinter) do Gerador de Números da Mega-Sena."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List

from mega_sena import stats
from mega_sena.core import SorteadorMegaSena
from mega_sena.data import load_draws

METHOD_LABELS = [
    ("Números Mais Frequentes", "most_frequent"),
    ("Números Menos Frequentes", "least_frequent"),
    ("Números Atrasados", "overdue"),
    ("Sorteio Ponderado", "weighted"),
    ("Método Misto", "mixed"),
    ("Aleatório", "random"),
]


class MegaSenaGeneratorApp:
    """Aplicação gráfica para gerar combinações da Mega-Sena."""

    def __init__(self, master: tk.Tk):
        """Monta a janela principal e carrega o histórico.

        Args:
            master: Janela raiz do Tkinter.
        """
        self.master = master
        self._setup_window()

        self.draws = load_draws()
        self.generator = SorteadorMegaSena()

        self.method_var = tk.StringVar(value="mixed")
        self.num_combinations_var = tk.IntVar(value=5)
        self.results_text: tk.Text
        self.stats_text: tk.Text

        self._create_widgets()
        self._populate_stats()

    def _setup_window(self) -> None:
        """Configura a janela e os estilos."""
        self.master.title("Gerador de Números da Mega-Sena")
        self.master.geometry("640x760")
        self.master.minsize(560, 640)

        style = ttk.Style()
        style.configure("TLabel", font=("Arial", 12))
        style.configure("TButton", font=("Arial", 12))
        style.configure("TRadiobutton", font=("Arial", 10))
        style.configure("Header.TLabel", font=("Arial", 16, "bold"))

    def _create_widgets(self) -> None:
        """Cria o notebook com as abas Gerador e Estatísticas."""
        notebook = ttk.Notebook(self.master)
        notebook.pack(expand=True, fill=tk.BOTH, padx=8, pady=8)

        gerador = ttk.Frame(notebook)
        estatisticas = ttk.Frame(notebook)
        notebook.add(gerador, text="Gerador")
        notebook.add(estatisticas, text="Estatísticas")

        self._build_generator_tab(gerador)
        self._build_stats_tab(estatisticas)

    def _build_generator_tab(self, parent: ttk.Frame) -> None:
        """Monta a aba de geração de combinações."""
        ttk.Label(parent, text="Escolha o Método de Geração:", style="TLabel").pack(
            pady=(12, 4)
        )
        for label, method in METHOD_LABELS:
            ttk.Radiobutton(
                parent,
                text=label,
                variable=self.method_var,
                value=method,
                style="TRadiobutton",
            ).pack(anchor=tk.W, padx=40)

        ttk.Label(parent, text="Número de Combinações:", style="TLabel").pack(
            pady=(12, 4)
        )
        ttk.Spinbox(
            parent,
            from_=1,
            to=20,
            textvariable=self.num_combinations_var,
            width=5,
        ).pack()

        ttk.Button(
            parent, text="Gerar Combinações", command=self._generate_and_display
        ).pack(pady=16)

        frame = ttk.Frame(parent)
        frame.pack(pady=8, expand=True, fill=tk.BOTH, padx=8)
        self.results_text = tk.Text(frame, height=14, font=("Courier", 12), wrap=tk.WORD)
        self.results_text.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.results_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.results_text.configure(yscrollcommand=scrollbar.set)

    def _build_stats_tab(self, parent: ttk.Frame) -> None:
        """Monta a aba de estatísticas do histórico."""
        frame = ttk.Frame(parent)
        frame.pack(expand=True, fill=tk.BOTH, padx=8, pady=8)
        self.stats_text = tk.Text(frame, font=("Courier", 11), wrap=tk.WORD)
        self.stats_text.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.stats_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.stats_text.configure(yscrollcommand=scrollbar.set)

    def _populate_stats(self) -> None:
        """Preenche a aba de estatísticas com dados do histórico."""
        resumo = stats.summary(self.draws)
        linhas = [
            "ESTATÍSTICAS DO HISTÓRICO DA MEGA-SENA",
            "=" * 44,
            f"Total de concursos: {resumo['total_concursos']}",
            f"Faixa: {resumo['primeiro_concurso']} a {resumo['ultimo_concurso']}",
            f"Concursos acumulados: {resumo['acumulados']} "
            f"({resumo['taxa_acumulo'] * 100:.1f}%)",
            f"Sorteios de virada: {resumo['total_viradas']}",
            "",
            "DEZENAS MAIS SORTEADAS:",
        ]
        linhas += [f"  {num:2d}  ->  {freq} vezes" for num, freq in resumo["mais_frequentes"]]
        linhas += ["", "DEZENAS MENOS SORTEADAS:"]
        linhas += [f"  {num:2d}  ->  {freq} vezes" for num, freq in resumo["menos_frequentes"]]
        linhas += ["", "DEZENAS MAIS ATRASADAS:"]
        linhas += [
            f"  {num:2d}  ->  {atraso} sorteios sem sair"
            for num, atraso in resumo["mais_atrasadas"]
        ]
        pares = resumo["pares_impares"]
        soma = resumo["soma"]
        linhas += [
            "",
            f"Pares x Ímpares: {pares['pares'] * 100:.1f}% / {pares['impares'] * 100:.1f}%",
            f"Soma das dezenas: mín {soma['min']}, máx {soma['max']}, média {soma['media']}",
        ]

        self.stats_text.configure(state=tk.NORMAL)
        self.stats_text.delete("1.0", tk.END)
        self.stats_text.insert(tk.END, "\n".join(linhas))
        self.stats_text.configure(state=tk.DISABLED)

    def _generate_and_display(self) -> None:
        """Gera as combinações e exibe o resultado na tela."""
        self.results_text.delete("1.0", tk.END)
        method = self.method_var.get()
        num_combinations = self.num_combinations_var.get()

        try:
            combinations = self.generator.generate_combinations(
                method=method, num_combinations=num_combinations
            )
        except (ValueError, TypeError) as error:
            messagebox.showerror("Erro", str(error))
            return

        analysis = self.generator.analyze_combinations(combinations)
        self._display_results(method, combinations, analysis)

    def _display_results(
        self,
        method: str,
        combinations: List[List[int]],
        analysis: Dict[str, object],
    ) -> None:
        """Formata e exibe combinações e análise na área de resultados."""
        label = dict((value, name) for name, value in METHOD_LABELS).get(method, method)
        self.results_text.insert(tk.END, f"Método: {label}\n")
        self.results_text.insert(
            tk.END, f"Combinações geradas: {len(combinations)}\n\n"
        )
        for idx, combo in enumerate(combinations, 1):
            dezenas = "  ".join(f"{num:02d}" for num in combo)
            self.results_text.insert(tk.END, f"{idx:2d}.  {dezenas}\n")

        self.results_text.insert(
            tk.END,
            f"\nCombinações únicas: {analysis['unique_combinations']}\n",
        )


def main() -> None:
    """Ponto de entrada da aplicação gráfica."""
    root = tk.Tk()
    MegaSenaGeneratorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

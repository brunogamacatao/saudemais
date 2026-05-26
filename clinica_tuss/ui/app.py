"""
Janela principal da aplicação.
Compõe as três abas e gerencia o ciclo de vida (geometria, banco, shutdown).
"""

import tkinter as tk
from tkinter import ttk

from .. import config
from ..database import DB
from ..ui import styles
from ..ui.tab_exames import TabExames
from ..ui.tab_declaracao import TabDeclaracao
from ..ui.tab_config import TabConfig


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TUSS")
        self.configure(bg="#0f1117")

        self._db = DB(config.db_path())

        # ── Geometria ─────────────────────────────────────────────────────────
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w  = max(420, sw // 3)
        default = {"x": sw - w, "y": 0, "width": w, "height": sh}

        cfg    = config.carregar()
        x      = max(0, min(cfg.get("x",      default["x"]),      sw - 100))
        y      = max(0, min(cfg.get("y",      default["y"]),      sh - 100))
        width  = cfg.get("width",  default["width"])
        height = cfg.get("height", default["height"])
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.resizable(True, True)

        self._salvar_after = None
        self.bind("<Configure>", self._on_configure)
        self.protocol("WM_DELETE_WINDOW", self._ao_fechar)

        # ── Estilos e UI ──────────────────────────────────────────────────────
        styles.aplicar(self)
        self._build_ui()

    # ── Ciclo de vida ─────────────────────────────────────────────────────────

    def _ao_fechar(self) -> None:
        self._db.close()
        self.destroy()

    def _on_configure(self, event: tk.Event) -> None:
        if event.widget is not self:
            return
        if self._salvar_after:
            self.after_cancel(self._salvar_after)
        self._salvar_after = self.after(500, self._salvar_geometria)

    def _salvar_geometria(self) -> None:
        self._salvar_after = None
        config.salvar({
            "x":      self.winfo_x(),
            "y":      self.winfo_y(),
            "width":  self.winfo_width(),
            "height": self.winfo_height(),
        })

    # ── Construção da UI ──────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        nb = ttk.Notebook(self, style="App.TNotebook")
        nb.pack(fill="both", expand=True)

        self._tab_exames = TabExames(nb, self._db)
        self._tab_decl   = TabDeclaracao(nb, self._db)
        self._tab_config = TabConfig(
            nb,
            self._db,
            on_exames_alterados=self._tab_exames.aplicar_filtro,
            on_declaracoes_alteradas=self._tab_decl.atualizar_combo,
        )

        nb.add(self._tab_exames, text=" ⚕ Exames ")
        nb.add(self._tab_decl,   text=" 📄 Declaração ")
        nb.add(self._tab_config, text=" ⚙ Configurações ")

"""
Aba de declaração: seleção de modelo, preenchimento de dados e cópia para clipboard.
"""

import datetime
import tkinter as tk
from tkinter import ttk

from ..constants import (
    BG, BG3, ACCENT, ACCENT2, SUCCESS, DANGER, TEXT, TEXT_DIM, BORDER,
    FONT_TITLE, FONT_SMALL, FONT_BODY, FONT_BTN,
)
from .. import clipboard


class TabDeclaracao(tk.Frame):
    """Frame completo da aba de declarações."""

    def __init__(self, parent: tk.Widget, db, **kwargs):
        super().__init__(parent, bg=BG, **kwargs)
        self._db    = db
        self._agora = datetime.datetime.now()
        self._build()

    # ── Construção ────────────────────────────────────────────────────────────

    def _build(self) -> None:
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=16, pady=14)

        tk.Label(outer, text="Declaração", font=FONT_TITLE,
                 bg=BG, fg=ACCENT).pack(anchor="w", pady=(0, 10))

        # Seletor de modelo
        tk.Label(outer, text="Modelo", font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(anchor="w", pady=(0, 2))
        self._combo = ttk.Combobox(outer, font=FONT_BODY, state="readonly")
        self._combo.pack(fill="x", ipady=3)
        self._combo.bind("<<ComboboxSelected>>", lambda e: self._preview())

        # Campos do paciente
        self._entry_nome = self._campo(outer, "Nome completo")
        self._entry_cpf  = self._campo(outer, "CPF")

        # Data / hora
        dh = tk.Frame(outer, bg=BG, pady=4)
        dh.pack(fill="x")
        self._lbl_dt = tk.Label(dh, font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
                                text=self._fmt_dt())
        self._lbl_dt.pack(side="left")
        tk.Button(
            dh, text="↻", font=FONT_SMALL, bg=BG3, fg=TEXT_DIM,
            relief="flat", cursor="hand2", activebackground=BORDER,
            padx=6, command=self._atualizar_dt,
        ).pack(side="left", padx=6)

        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=8)
        tk.Label(outer, text="Preview", font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(anchor="w")

        self._preview_txt = tk.Text(
            outer, font=("Georgia", 9), bg=BG3, fg=TEXT,
            relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER,
            wrap="word", padx=10, pady=8, height=8, state="disabled",
        )
        self._preview_txt.pack(fill="x", pady=(4, 0))

        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=8)
        tk.Button(
            outer, text="📋  Copiar declaração", font=FONT_BTN,
            bg=ACCENT, fg="#0a1628", relief="flat", cursor="hand2", pady=8,
            activebackground=ACCENT2, activeforeground="#0a1628",
            command=self._gerar,
        ).pack(fill="x")

        self._lbl_status = tk.Label(outer, text="", font=FONT_SMALL,
                                    bg=BG, fg=SUCCESS)
        self._lbl_status.pack(pady=(6, 0))

        self._entry_nome.bind("<KeyRelease>", lambda e: self._preview())
        self._entry_cpf.bind("<KeyRelease>",  lambda e: self._preview())

        self.atualizar_combo()

    # ── Widgets utilitários ───────────────────────────────────────────────────

    def _campo(self, parent: tk.Widget, label: str) -> tk.Entry:
        tk.Label(parent, text=label, font=FONT_SMALL,
                 bg=BG, fg=TEXT_DIM).pack(anchor="w", pady=(0, 2))
        e = tk.Entry(
            parent, font=FONT_BODY, bg=BG3, fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
        )
        e.pack(fill="x", ipady=6, ipadx=6, pady=(0, 8))
        return e

    # ── Data / hora ───────────────────────────────────────────────────────────

    def _fmt_dt(self) -> str:
        return f"Data/hora:  {self._agora.strftime('%d/%m/%Y  %H:%M')}"

    def _atualizar_dt(self) -> None:
        self._agora = datetime.datetime.now()
        self._lbl_dt.configure(text=self._fmt_dt())
        self._preview()

    # ── Combo de modelos ──────────────────────────────────────────────────────

    def atualizar_combo(self, manter_titulo: str | None = None) -> None:
        """Recarrega a lista de declarações do banco. Chamado externamente após CRUD."""
        self._declaracoes = self._db.declaracoes()
        titulos = [d["titulo"] for d in self._declaracoes]
        self._combo["values"] = titulos
        if titulos:
            idx = 0
            if manter_titulo:
                for i, t in enumerate(titulos):
                    if t == manter_titulo:
                        idx = i
                        break
            self._combo.current(idx)
        self._preview()

    def _template_atual(self) -> str:
        idx = self._combo.current()
        if idx < 0 or not self._declaracoes:
            return ""
        return self._declaracoes[idx]["template"]

    # ── Preview e geração ─────────────────────────────────────────────────────

    def _montar(self) -> str:
        txt = self._template_atual()
        txt = txt.replace("$HORA", self._agora.strftime("%H:%M"))
        txt = txt.replace("$DIA",  self._agora.strftime("%d/%m/%Y"))
        txt = txt.replace("$NOME", self._entry_nome.get().strip() or "[NOME]")
        txt = txt.replace("$CPF",  self._entry_cpf.get().strip()  or "[CPF]")
        return txt

    def _preview(self) -> None:
        txt = self._montar()
        self._preview_txt.configure(state="normal")
        self._preview_txt.delete("1.0", "end")
        self._preview_txt.insert("1.0", txt)
        self._preview_txt.configure(state="disabled")

    def _gerar(self) -> None:
        nome = self._entry_nome.get().strip()
        cpf  = self._entry_cpf.get().strip()
        if not nome or not cpf:
            self._lbl_status.configure(text="⚠  Preencha nome e CPF.", fg=DANGER)
            return
        ok = clipboard.copiar(self._montar())
        if ok:
            self._lbl_status.configure(text="✓  Copiado!", fg=SUCCESS)
            self.after(2500, lambda: self._lbl_status.configure(text=""))
        else:
            self._lbl_status.configure(text="✗  Erro ao copiar.", fg=DANGER)

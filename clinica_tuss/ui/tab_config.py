"""
Aba de configurações: gerenciamento de exames (grupos + itens) e declarações.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from ..constants import (
    BG, BG2, BG3, ACCENT, ACCENT2, DANGER, TEXT, TEXT_DIM, BORDER,
    FONT_TITLE, FONT_SMALL, FONT_BTN,
)
from .dialogs import DialogoExame, DialogoDeclaracao


class TabConfig(tk.Frame):
    """Frame completo da aba de configurações."""

    def __init__(
        self,
        parent: tk.Widget,
        db,
        on_exames_alterados=None,
        on_declaracoes_alteradas=None,
        **kwargs,
    ):
        super().__init__(parent, bg=BG, **kwargs)
        self._db                      = db
        self._on_exames_alterados     = on_exames_alterados      # callback → TabExames
        self._on_declaracoes_alteradas = on_declaracoes_alteradas  # callback → TabDeclaracao
        self._build()

    # ── Construção ────────────────────────────────────────────────────────────

    def _build(self) -> None:
        nb = ttk.Notebook(self, style="App.TNotebook")
        nb.pack(fill="both", expand=True)

        self._tab_exames = tk.Frame(nb, bg=BG)
        self._tab_decl   = tk.Frame(nb, bg=BG)
        nb.add(self._tab_exames, text="  Exames  ")
        nb.add(self._tab_decl,   text="  Declarações  ")

        self._build_exames()
        self._build_declaracoes()

    # ── Sub-aba: exames ───────────────────────────────────────────────────────

    def _build_exames(self) -> None:
        tab = self._tab_exames

        # Toolbar
        tb = tk.Frame(tab, bg=BG2, pady=6, padx=10)
        tb.pack(fill="x")
        tk.Label(tb, text="Gerenciar exames", font=FONT_TITLE,
                 bg=BG2, fg=ACCENT).pack(side="left")
        tk.Button(
            tb, text="+ Exame", font=FONT_SMALL, bg=ACCENT, fg="#0a1628",
            relief="flat", cursor="hand2", padx=10, pady=4,
            activebackground=ACCENT2, command=self._novo_exame,
        ).pack(side="right", padx=(4, 0))
        tk.Button(
            tb, text="+ Grupo", font=FONT_SMALL, bg=BG3, fg=TEXT_DIM,
            relief="flat", cursor="hand2", padx=10, pady=4,
            activebackground=BORDER, command=self._novo_grupo,
        ).pack(side="right", padx=(4, 0))

        tk.Frame(tab, bg=BORDER, height=1).pack(fill="x")

        # Treeview
        frame_tree = tk.Frame(tab, bg=BG)
        frame_tree.pack(fill="both", expand=True, padx=8, pady=8)

        cols = ("codigo", "nome", "grupo")
        self._tree_exames = ttk.Treeview(
            frame_tree, columns=cols, show="headings", style="Config.Treeview"
        )
        self._tree_exames.heading("codigo", text="Código TUSS")
        self._tree_exames.heading("nome",   text="Nome")
        self._tree_exames.heading("grupo",  text="Grupo")
        self._tree_exames.column("codigo", width=110, anchor="center")
        self._tree_exames.column("nome",   width=200)
        self._tree_exames.column("grupo",  width=130)

        vsb = ttk.Scrollbar(frame_tree, orient="vertical",
                            command=self._tree_exames.yview)
        self._tree_exames.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._tree_exames.pack(side="left", fill="both", expand=True)
        self._tree_exames.bind("<Double-Button-1>", lambda e: self._editar_exame())

        # Botões de ação
        act = tk.Frame(tab, bg=BG, pady=6, padx=8)
        act.pack(fill="x")
        tk.Button(
            act, text="✏  Editar", font=FONT_SMALL, bg=BG3, fg=TEXT_DIM,
            relief="flat", cursor="hand2", padx=10, pady=5,
            activebackground=BORDER, command=self._editar_exame,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            act, text="🗑  Remover", font=FONT_SMALL, bg=BG3, fg=DANGER,
            relief="flat", cursor="hand2", padx=10, pady=5,
            activebackground=BORDER, command=self._remover_exame,
        ).pack(side="left")

        self._recarregar_tree_exames()

    def _recarregar_tree_exames(self) -> None:
        tree = self._tree_exames
        tree.delete(*tree.get_children())
        for g in self._db.grupos():
            for e in self._db.exames_do_grupo(g["id"]):
                tree.insert("", "end", iid=str(e["id"]),
                            values=(e["codigo"], e["nome"], g["nome"]))

    def _novo_exame(self) -> None:
        d = DialogoExame(self, self._db)
        if d.resultado:
            self._recarregar_tree_exames()
            if self._on_exames_alterados:
                self._on_exames_alterados()

    def _novo_grupo(self) -> None:
        nome = simpledialog.askstring("Novo grupo", "Nome do grupo:", parent=self)
        if nome and nome.strip():
            self._db.adicionar_grupo(nome.strip())
            self._recarregar_tree_exames()

    def _editar_exame(self) -> None:
        sel = self._tree_exames.selection()
        if not sel:
            return
        exame_id = int(sel[0])
        codigo, nome, grupo_nome = self._tree_exames.item(sel[0])["values"]
        grupo_id = next(
            (g["id"] for g in self._db.grupos() if g["nome"] == grupo_nome), None
        )
        d = DialogoExame(
            self, self._db,
            exame_id=exame_id, codigo=codigo, nome=nome, grupo_id=grupo_id,
        )
        if d.resultado:
            self._recarregar_tree_exames()
            if self._on_exames_alterados:
                self._on_exames_alterados()

    def _remover_exame(self) -> None:
        sel = self._tree_exames.selection()
        if not sel:
            return
        nome = self._tree_exames.item(sel[0])["values"][1]
        if not messagebox.askyesno("Confirmar", f"Remover {nome!r}?", parent=self):
            return
        self._db.remover_exame(int(sel[0]))
        self._recarregar_tree_exames()
        if self._on_exames_alterados:
            self._on_exames_alterados()

    # ── Sub-aba: declarações ──────────────────────────────────────────────────

    def _build_declaracoes(self) -> None:
        tab = self._tab_decl

        tb = tk.Frame(tab, bg=BG2, pady=6, padx=10)
        tb.pack(fill="x")
        tk.Label(tb, text="Gerenciar declarações", font=FONT_TITLE,
                 bg=BG2, fg=ACCENT).pack(side="left")
        tk.Button(
            tb, text="+ Nova", font=FONT_SMALL, bg=ACCENT, fg="#0a1628",
            relief="flat", cursor="hand2", padx=10, pady=4,
            activebackground=ACCENT2, command=self._nova_declaracao,
        ).pack(side="right")

        tk.Frame(tab, bg=BORDER, height=1).pack(fill="x")

        frame_tree = tk.Frame(tab, bg=BG)
        frame_tree.pack(fill="both", expand=True, padx=8, pady=8)

        self._tree_decl = ttk.Treeview(
            frame_tree, columns=("titulo",), show="headings", style="Config.Treeview"
        )
        self._tree_decl.heading("titulo", text="Título")
        self._tree_decl.column("titulo", width=350)

        vsb = ttk.Scrollbar(frame_tree, orient="vertical",
                            command=self._tree_decl.yview)
        self._tree_decl.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._tree_decl.pack(side="left", fill="both", expand=True)
        self._tree_decl.bind("<Double-Button-1>", lambda e: self._editar_declaracao())

        act = tk.Frame(tab, bg=BG, pady=6, padx=8)
        act.pack(fill="x")
        tk.Button(
            act, text="✏  Editar", font=FONT_SMALL, bg=BG3, fg=TEXT_DIM,
            relief="flat", cursor="hand2", padx=10, pady=5,
            activebackground=BORDER, command=self._editar_declaracao,
        ).pack(side="left", padx=(0, 6))
        tk.Button(
            act, text="🗑  Remover", font=FONT_SMALL, bg=BG3, fg=DANGER,
            relief="flat", cursor="hand2", padx=10, pady=5,
            activebackground=BORDER, command=self._remover_declaracao,
        ).pack(side="left")

        self._recarregar_tree_decl()

    def _recarregar_tree_decl(self) -> None:
        tree = self._tree_decl
        tree.delete(*tree.get_children())
        for d in self._db.declaracoes():
            tree.insert("", "end", iid=str(d["id"]), values=(d["titulo"],))

    def _nova_declaracao(self) -> None:
        d = DialogoDeclaracao(self, self._db)
        if d.resultado:
            self._recarregar_tree_decl()
            if self._on_declaracoes_alteradas:
                self._on_declaracoes_alteradas()

    def _editar_declaracao(self) -> None:
        sel = self._tree_decl.selection()
        if not sel:
            return
        decl_id     = int(sel[0])
        decl        = next((d for d in self._db.declaracoes() if d["id"] == decl_id), None)
        if not decl:
            return
        titulo_atual = decl["titulo"]
        d = DialogoDeclaracao(
            self, self._db,
            decl_id=decl_id, titulo=decl["titulo"], template=decl["template"],
        )
        if d.resultado:
            self._recarregar_tree_decl()
            if self._on_declaracoes_alteradas:
                self._on_declaracoes_alteradas(manter_titulo=titulo_atual)

    def _remover_declaracao(self) -> None:
        sel = self._tree_decl.selection()
        if not sel:
            return
        titulo = self._tree_decl.item(sel[0])["values"][0]
        if not messagebox.askyesno("Confirmar", f"Remover {titulo!r}?", parent=self):
            return
        self._db.remover_declaracao(int(sel[0]))
        self._recarregar_tree_decl()
        if self._on_declaracoes_alteradas:
            self._on_declaracoes_alteradas()

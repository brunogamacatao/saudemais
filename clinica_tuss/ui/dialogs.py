"""
Diálogos modais reutilizáveis:
- DialogoBase  : janela modal com visual padrão
- DialogoExame : adicionar / editar exame
- DialogoDeclaracao : adicionar / editar declaração
"""

import tkinter as tk
from tkinter import ttk, messagebox

from ..constants import (
    BG, BG3, ACCENT, ACCENT2, TEXT, TEXT_DIM, BORDER,
    FONT_TITLE, FONT_SMALL, FONT_BODY, FONT_BTN,
)


class DialogoBase(tk.Toplevel):
    """Janela modal com estilo visual consistente."""

    def __init__(self, parent: tk.Misc, titulo: str, largura: int = 420, altura: int | None = None):
        super().__init__(parent)
        self._parent  = parent
        self._largura = largura
        self._altura  = altura
        self.title(titulo)
        self.configure(bg=BG)
        self.transient(parent)
        self.resultado = None

    def _finalizar(self) -> None:
        """Dimensiona, centraliza sobre a janela principal e ativa o modal.

        Deve ser chamado pelas subclasses DEPOIS de montar todo o conteúdo e
        antes de wait_window(): só então o tamanho requisitado é conhecido
        (antes, o WM fixava o tamanho da janela vazia e cortava os botões).
        """
        self.update_idletasks()
        w = max(self._largura, self.winfo_reqwidth())
        h = max(self._altura or 0, self.winfo_reqheight())

        top = self._parent.winfo_toplevel()
        px = top.winfo_rootx() + top.winfo_width()  // 2
        py = top.winfo_rooty() + top.winfo_height() // 2
        x = max(0, min(px - w // 2, self.winfo_screenwidth()  - w))
        y = max(0, min(py - h // 2, self.winfo_screenheight() - h))

        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(w, h)
        self.resizable(True, True)
        self.grab_set()

    # ── Widgets utilitários ───────────────────────────────────────────────────

    def _entry(self, parent: tk.Widget, label: str, valor: str = "") -> tk.Entry:
        tk.Label(parent, text=label, font=FONT_SMALL, bg=BG, fg=TEXT_DIM).pack(
            anchor="w", pady=(8, 1)
        )
        e = tk.Entry(
            parent, font=FONT_BODY, bg=BG3, fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT,
        )
        e.pack(fill="x", ipady=5, ipadx=5)
        e.insert(0, valor)
        return e

    def _btn_row(
        self,
        parent: tk.Widget,
        ok_text: str = "Salvar",
        ok_cmd=None,
        cancel_cmd=None,
    ) -> None:
        row = tk.Frame(parent, bg=BG)
        row.pack(side="bottom", fill="x", pady=(16, 0))
        tk.Button(
            row, text="Cancelar", font=FONT_SMALL, bg=BG3, fg=TEXT_DIM,
            relief="flat", cursor="hand2", activebackground=BORDER,
            padx=14, pady=6,
            command=cancel_cmd or self.destroy,
        ).pack(side="right", padx=(6, 0))
        tk.Button(
            row, text=ok_text, font=FONT_BTN, bg=ACCENT, fg="#0a1628",
            relief="flat", cursor="hand2", activebackground=ACCENT2,
            padx=14, pady=6,
            command=ok_cmd,
        ).pack(side="right")


# ── Diálogo de exame ──────────────────────────────────────────────────────────

class DialogoExame(DialogoBase):
    """Modal para adicionar ou editar um exame."""

    def __init__(
        self,
        parent: tk.Misc,
        db,
        exame_id: int | None = None,
        codigo: str = "",
        nome: str = "",
        grupo_id: int | None = None,
    ):
        modo = "Editar exame" if exame_id else "Novo exame"
        super().__init__(parent, modo, largura=400)

        self._db       = db
        self._exame_id = exame_id

        outer = tk.Frame(self, bg=BG, padx=20, pady=16)
        outer.pack(fill="both", expand=True)

        tk.Label(outer, text=modo, font=FONT_TITLE, bg=BG, fg=ACCENT).pack(
            anchor="w", pady=(0, 6)
        )

        self._e_codigo = self._entry(outer, "Código TUSS", codigo)
        self._e_nome   = self._entry(outer, "Nome do exame", nome)

        # Combobox de grupo
        tk.Label(outer, text="Grupo", font=FONT_SMALL, bg=BG, fg=TEXT_DIM).pack(
            anchor="w", pady=(8, 1)
        )
        self._grupos = db.grupos()
        self._combo_grupo = ttk.Combobox(
            outer,
            values=[g["nome"] for g in self._grupos],
            font=FONT_BODY,
            state="readonly",
        )
        self._combo_grupo.pack(fill="x", ipady=3)

        if grupo_id:
            for i, g in enumerate(self._grupos):
                if g["id"] == grupo_id:
                    self._combo_grupo.current(i)
                    break
        elif self._grupos:
            self._combo_grupo.current(0)

        self._btn_row(outer, ok_cmd=self._salvar)
        self._e_codigo.focus_set()
        self._finalizar()
        self.wait_window()

    def _salvar(self) -> None:
        codigo = self._e_codigo.get().strip()
        nome   = self._e_nome.get().strip()
        idx    = self._combo_grupo.current()

        if not codigo or not nome or idx < 0:
            messagebox.showwarning("Atenção", "Preencha todos os campos.", parent=self)
            return

        grupo_id = self._grupos[idx]["id"]
        if self._exame_id:
            self._db.alterar_exame(self._exame_id, codigo, nome, grupo_id)
        else:
            self._db.adicionar_exame(grupo_id, codigo, nome)

        self.resultado = True
        self.destroy()


# ── Diálogo de resultados da busca online ─────────────────────────────────────

class DialogoResultadosTuss(DialogoBase):
    """Lista procedimentos TUSS encontrados online; `escolhido` = (codigo, nome)."""

    def __init__(self, parent: tk.Misc, itens: list[tuple[str, str]], termo: str = ""):
        super().__init__(parent, "Resultados da ANS", largura=560, altura=420)
        self.escolhido: tuple[str, str] | None = None

        outer = tk.Frame(self, bg=BG, padx=20, pady=16)
        outer.pack(fill="both", expand=True)

        tk.Label(outer, text="Resultados na TUSS (ANS)", font=FONT_TITLE,
                 bg=BG, fg=ACCENT).pack(anchor="w")
        tk.Label(
            outer, text=f"{len(itens)} procedimento(s) para “{termo}” — "
                        "selecione o que deseja adicionar",
            font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
        ).pack(anchor="w", pady=(2, 8))

        # Botões primeiro (side=bottom) para nunca serem cortados ao redimensionar
        self._btn_row(outer, ok_text="Selecionar", ok_cmd=self._selecionar)

        frame = tk.Frame(outer, bg=BG)
        frame.pack(fill="both", expand=True)
        self._tree = ttk.Treeview(
            frame, columns=("codigo", "nome"), show="headings",
            style="Config.Treeview", selectmode="browse",
        )
        self._tree.heading("codigo", text="Código")
        self._tree.heading("nome",   text="Procedimento")
        self._tree.column("codigo", width=90, stretch=False)
        self._tree.column("nome",   width=400)
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._tree.pack(side="left", fill="both", expand=True)

        for i, (codigo, nome) in enumerate(itens):
            self._tree.insert("", "end", iid=str(i), values=(codigo, nome))
        self._itens = itens
        if itens:
            self._tree.selection_set("0")
            self._tree.focus("0")

        self._tree.bind("<Double-Button-1>", lambda e: self._selecionar())
        self._tree.bind("<Return>",          lambda e: self._selecionar())
        self.bind("<Escape>", lambda e: self.destroy())
        self._finalizar()
        self._tree.focus_set()
        self.wait_window()

    def _selecionar(self) -> None:
        sel = self._tree.selection()
        if not sel:
            return
        self.escolhido = self._itens[int(sel[0])]
        self.resultado = True
        self.destroy()


# ── Diálogo de declaração ─────────────────────────────────────────────────────

class DialogoDeclaracao(DialogoBase):
    """Modal para adicionar ou editar uma declaração."""

    def __init__(
        self,
        parent: tk.Misc,
        db,
        decl_id: int | None = None,
        titulo: str = "",
        template: str = "",
    ):
        modo = "Editar declaração" if decl_id else "Nova declaração"
        super().__init__(parent, modo, largura=520)

        self._db      = db
        self._decl_id = decl_id

        outer = tk.Frame(self, bg=BG, padx=20, pady=16)
        outer.pack(fill="both", expand=True)

        tk.Label(outer, text=modo, font=FONT_TITLE, bg=BG, fg=ACCENT).pack(
            anchor="w", pady=(0, 6)
        )

        self._e_titulo = self._entry(outer, "Título", titulo)

        tk.Label(
            outer,
            text="Template  ($NOME  $CPF  $DIA  $HORA)",
            font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
        ).pack(anchor="w", pady=(8, 1))

        self._txt = tk.Text(
            outer, font=("Georgia", 9), bg=BG3, fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT, wrap="word", padx=8, pady=6, height=10,
        )
        self._txt.pack(fill="both", expand=True)
        self._txt.insert("1.0", template)

        self._btn_row(outer, ok_cmd=self._salvar)
        self._e_titulo.focus_set()
        self._finalizar()
        self.wait_window()

    def _salvar(self) -> None:
        titulo   = self._e_titulo.get().strip()
        template = self._txt.get("1.0", "end").strip()

        if not titulo or not template:
            messagebox.showwarning("Atenção", "Preencha título e template.", parent=self)
            return

        if self._decl_id:
            self._db.alterar_declaracao(self._decl_id, titulo, template)
        else:
            self._db.adicionar_declaracao(titulo, template)

        self.resultado = True
        self.destroy()

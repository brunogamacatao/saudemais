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
        self.title(titulo)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        if largura and altura:
            self.geometry(f"{largura}x{altura}")

        # Centraliza sobre o parent
        self.update_idletasks()
        px = parent.winfo_x() + parent.winfo_width()  // 2
        py = parent.winfo_y() + parent.winfo_height() // 2
        self.geometry(f"+{px - largura // 2}+{py - 200}")

        self.resultado = None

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
        row.pack(fill="x", pady=(16, 0))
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
        self._txt.pack(fill="x")
        self._txt.insert("1.0", template)

        self._btn_row(outer, ok_cmd=self._salvar)
        self._e_titulo.focus_set()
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

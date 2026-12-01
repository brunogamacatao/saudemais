"""
Aba de exames: busca em tempo real e cópia de código TUSS com um clique.
"""

import tkinter as tk
from tkinter import ttk

from ..constants import (
    BG, BG2, BG3, ACCENT, ACCENT2, SUCCESS, TEXT, TEXT_DIM, BORDER,
    HOVER, FLASH, FONT_HEAD, FONT_BODY, FONT_CODE, FONT_SMALL,
)
from .. import clipboard


class TabExames(tk.Frame):
    """Frame completo da aba de exames, incluindo busca e lista scrollável."""

    def __init__(self, parent: tk.Widget, db, **kwargs):
        super().__init__(parent, bg=BG, **kwargs)
        self._db             = db
        self._ultimo_after   = None
        self._debounce_after = None
        self.busca_var       = tk.StringVar()
        self.busca_var.trace_add("write", self._filtrar)

        self._build()
        self._renderizar(self._db.todos_exames_agrupados())

    # ── Construção ────────────────────────────────────────────────────────────

    def _build(self) -> None:
        # Toast de feedback
        self._toast = tk.Label(
            self, text="", font=FONT_SMALL, bg=SUCCESS, fg="#0f2218", pady=4
        )

        # Barra de busca
        bar = tk.Frame(self, bg=BG2, pady=6, padx=8)
        bar.pack(fill="x")
        tk.Label(bar, text="🔍", font=("", 11), bg=BG2, fg=TEXT_DIM).pack(side="left")
        entry = tk.Entry(
            bar, textvariable=self.busca_var, font=FONT_BODY,
            bg=BG3, fg=TEXT, insertbackground=ACCENT,
            relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
        )
        entry.pack(side="left", fill="x", expand=True, padx=(5, 0), ipady=5, ipadx=5)
        entry.bind("<Escape>", lambda e: self.busca_var.set(""))

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        tk.Label(
            self, text="  clique para copiar o código TUSS",
            font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
        ).pack(anchor="w", pady=(4, 2))

        # Canvas scrollável
        frame_outer = tk.Frame(self, bg=BG)
        frame_outer.pack(fill="both", expand=True)

        self._canvas = tk.Canvas(frame_outer, bg=BG, bd=0, highlightthickness=0)
        vsb = ttk.Scrollbar(frame_outer, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._frame_lista = tk.Frame(self._canvas, bg=BG)
        self._win_id = self._canvas.create_window(
            (0, 0), window=self._frame_lista, anchor="nw"
        )

        self._frame_lista.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._win_id, width=e.width),
        )

        self._bind_scroll(self._canvas, self._frame_lista)

    # ── Renderização (com pool de widgets reaproveitados) ────────────────────
    # Criar/destruir centenas de widgets a cada tecla é muito lento no Tk/X11
    # e bloqueia o loop de eventos (causando o cursor "pulando" no campo de
    # busca). Aqui os widgets são reutilizados: só mudam texto e visibilidade.

    def _renderizar(self, grupos: dict[str, list[tuple[str, str]]]) -> None:
        self._pool_headers = getattr(self, "_pool_headers", [])
        self._pool_rows    = getattr(self, "_pool_rows", [])
        self._vazio        = getattr(self, "_vazio", None)

        for w in self._pool_headers:
            w["frame"].pack_forget()
        for r in self._pool_rows:
            r["frame"].pack_forget()
        if self._vazio is not None:
            self._vazio.pack_forget()
        if getattr(self, "_rodape", None) is not None:
            self._rodape.pack_forget()

        if not grupos:
            if self._vazio is None:
                self._vazio = tk.Label(
                    self._frame_lista, text="Nenhum exame encontrado.",
                    font=FONT_BODY, bg=BG, fg=TEXT_DIM,
                )
            self._vazio.pack(pady=30)
            self._canvas.yview_moveto(0)
            return

        ih = ir = 0
        for grupo, exames in grupos.items():
            if ih == len(self._pool_headers):
                self._pool_headers.append(self._novo_header())
            h = self._pool_headers[ih]; ih += 1
            h["lbl"].configure(text=grupo.upper())
            h["frame"].pack(fill="x", padx=8, pady=(10, 2))
            for codigo, nome in exames:
                if ir == len(self._pool_rows):
                    self._pool_rows.append(self._nova_row())
                r = self._pool_rows[ir]; ir += 1
                r["codigo"], r["nome"] = codigo, nome
                r["lbl_cod"].configure(text=codigo)
                r["lbl_nome"].configure(text=nome)
                r["frame"].pack(fill="x", padx=4, pady=1)

        if getattr(self, "_rodape", None) is None:
            self._rodape = tk.Frame(self._frame_lista, bg=BG, height=20)
        self._rodape.pack()
        self._canvas.yview_moveto(0)

    def _novo_header(self) -> dict:
        gh = tk.Frame(self._frame_lista, bg=BG)
        lbl = tk.Label(gh, text="", font=FONT_HEAD, bg=BG, fg=ACCENT2)
        lbl.pack(side="left")
        tk.Frame(gh, bg=BORDER, height=1).pack(
            side="left", fill="x", expand=True, padx=(6, 0), pady=5
        )
        self._bind_scroll(gh, lbl)
        return {"frame": gh, "lbl": lbl}

    def _nova_row(self) -> dict:
        frame = tk.Frame(self._frame_lista, bg=BG, cursor="hand2")
        lbl_cod = tk.Label(
            frame, text="", font=FONT_CODE,
            bg=BG3, fg=ACCENT, padx=6, pady=3, width=10,
        )
        lbl_cod.pack(side="left", padx=(4, 6))
        lbl_nome = tk.Label(frame, text="", font=FONT_BODY, bg=BG, fg=TEXT, anchor="w")
        lbl_nome.pack(side="left", fill="x", expand=True, pady=3)

        r = {"frame": frame, "lbl_cod": lbl_cod, "lbl_nome": lbl_nome,
             "codigo": "", "nome": "", "after": None}

        def on_enter(e):
            frame.configure(bg=HOVER); lbl_nome.configure(bg=HOVER)

        def on_leave(e):
            frame.configure(bg=BG); lbl_nome.configure(bg=BG)

        def restaurar():
            r["after"] = None
            frame.configure(bg=BG); lbl_nome.configure(bg=BG)

        def on_click(e=None):
            clipboard.copiar(r["codigo"])
            frame.configure(bg=FLASH); lbl_nome.configure(bg=FLASH)
            if r["after"]:
                self.after_cancel(r["after"])
            r["after"] = self.after(500, restaurar)
            self._show_toast(f"✓  {r['codigo']}  —  {r['nome']}")

        for w in (frame, lbl_cod, lbl_nome):
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
            w.bind("<Button-1>", on_click)
        self._bind_scroll(frame, lbl_cod, lbl_nome)
        return r

    def _bind_scroll(self, *widgets: tk.Widget) -> None:
        """Roda do mouse: <MouseWheel> no Windows/macOS, Button-4/5 no Linux."""
        for w in widgets:
            w.bind("<MouseWheel>", self._on_wheel)
            w.bind("<Button-4>", lambda e: self._canvas.yview_scroll(-1, "units"))
            w.bind("<Button-5>", lambda e: self._canvas.yview_scroll(1, "units"))

    def _on_wheel(self, e) -> None:
        passo = int(-1 * (e.delta / 120)) or (-1 if e.delta > 0 else 1)
        self._canvas.yview_scroll(passo, "units")

    # ── Toast ─────────────────────────────────────────────────────────────────

    def _show_toast(self, msg: str) -> None:
        self._toast.configure(text=f"  {msg}  ")
        children = self.winfo_children()
        if self._toast not in children:
            self._toast.pack(fill="x", before=children[0])
        if self._ultimo_after:
            self.after_cancel(self._ultimo_after)
        self._ultimo_after = self.after(1600, lambda: self._toast.pack_forget())

    # ── Busca com debounce ────────────────────────────────────────────────────

    def _filtrar(self, *_) -> None:
        if self._debounce_after:
            self.after_cancel(self._debounce_after)
        self._debounce_after = self.after(150, self.aplicar_filtro)

    def aplicar_filtro(self) -> None:
        """Pode ser chamado externamente após alterações no banco."""
        self._debounce_after = None
        termo = self.busca_var.get().strip()
        if not termo:
            self._renderizar(self._db.todos_exames_agrupados())
        else:
            self._renderizar(self._db.buscar_exames(termo))

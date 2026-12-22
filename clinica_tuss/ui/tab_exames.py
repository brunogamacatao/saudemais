"""
Aba de exames: busca em tempo real e cópia de código TUSS com um clique.
"""

import threading
import tkinter as tk
from tkinter import ttk

from ..constants import (
    BG, BG2, BG3, ACCENT, ACCENT2, SUCCESS, DANGER, TEXT, TEXT_DIM, BORDER,
    HOVER, FLASH, MATCH, FONT_HEAD, FONT_BODY, FONT_CODE, FONT_SMALL,
)
from .. import clipboard, tuss_online
from ..database import normalizar
from .dialogs import DialogoExame, DialogoResultadosTuss


class TabExames(tk.Frame):
    """Frame completo da aba de exames, incluindo busca e lista scrollável."""

    def __init__(self, parent: tk.Widget, db, **kwargs):
        super().__init__(parent, bg=BG, **kwargs)
        self._db             = db
        self._ultimo_after   = None
        self._debounce_after = None
        self.busca_var       = tk.StringVar()
        self.busca_var.trace_add("write", self._filtrar)
        self._alvos          = []     # itens-alvo da busca atual (grupos ou linhas)
        self._idx            = 0
        self._destacados     = []     # itens atualmente destacados
        self._grupos_ui      = []     # [{frame, lbl, norm, rows}] em uso

        self._build()
        self.recarregar()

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
        entry.bind("<Return>", lambda e: self._navegar(1))
        entry.bind("<Shift-Return>", lambda e: self._navegar(-1))
        self._lbl_contador = tk.Label(
            bar, text="", font=FONT_SMALL, bg=BG2, fg=TEXT_DIM, width=6,
        )
        self._lbl_contador.pack(side="left", padx=(6, 0))

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        tk.Label(
            self, text="  clique para copiar o código TUSS",
            font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
        ).pack(anchor="w", pady=(4, 2))

        # Canvas scrollável
        frame_outer = self._frame_outer = tk.Frame(self, bg=BG)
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
    # A lista completa é montada só ao carregar/alterar o banco. A busca não
    # re-renderiza: apenas destaca e rola (rápido no Tk/X11).

    def recarregar(self) -> None:
        """Re-renderiza a lista a partir do banco e reaplica a busca atual."""
        self._renderizar(self._db.todos_exames_agrupados())
        self.aplicar_filtro()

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
        self._destacados = []
        self._alvos      = []
        self._grupos_ui  = []

        if not grupos:
            if self._vazio is None:
                self._vazio = tk.Label(
                    self._frame_lista, text="Nenhum exame cadastrado.",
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
            h["lbl"].configure(text=grupo.upper(), bg=BG)
            h["frame"].configure(bg=BG)
            h["frame"].pack(fill="x", padx=8, pady=(10, 2))
            h["norm"] = normalizar(grupo)
            h["rows"] = []
            self._grupos_ui.append(h)
            for codigo, nome in exames:
                if ir == len(self._pool_rows):
                    self._pool_rows.append(self._nova_row())
                r = self._pool_rows[ir]; ir += 1
                r["codigo"], r["nome"] = codigo, nome
                r["norm"] = normalizar(f"{codigo} {nome}")
                self._set_row_bg(r, BG)
                r["lbl_cod"].configure(text=codigo)
                r["lbl_nome"].configure(text=nome)
                r["frame"].pack(fill="x", padx=4, pady=1)
                h["rows"].append(r)

        if getattr(self, "_rodape", None) is None:
            self._rodape = tk.Frame(self._frame_lista, bg=BG, height=20)
        self._rodape.pack()
        self._canvas.yview_moveto(0)

    @staticmethod
    def _set_row_bg(r: dict, cor: str) -> None:
        r["bg"] = cor
        r["frame"].configure(bg=cor)
        r["lbl_nome"].configure(bg=cor)

    # ── Destaque e navegação ──────────────────────────────────────────────────

    def _limpar_destaques(self) -> None:
        for item in self._destacados:
            if "lbl_nome" in item:
                self._set_row_bg(item, BG)
            else:
                item["frame"].configure(bg=BG)
                item["lbl"].configure(bg=BG)
        self._destacados = []

    def _destacar(self, item: dict) -> None:
        if "lbl_nome" in item:
            self._set_row_bg(item, MATCH)
        else:
            item["frame"].configure(bg=MATCH)
            item["lbl"].configure(bg=MATCH)
        self._destacados.append(item)

    def _rolar_para(self, item: dict) -> None:
        self.update_idletasks()
        total = self._frame_lista.winfo_reqheight() or 1
        frac  = (item["frame"].winfo_y() - 6) / total
        self._canvas.yview_moveto(max(0.0, frac))

    def _atualizar_contador(self) -> None:
        if self._alvos:
            self._lbl_contador.configure(text=f"{self._idx + 1}/{len(self._alvos)}")
        else:
            self._lbl_contador.configure(text="")

    def _navegar(self, passo: int) -> None:
        if not self._alvos:
            return
        self._idx = (self._idx + passo) % len(self._alvos)
        self._atualizar_contador()
        self._rolar_para(self._alvos[self._idx])

    # ── Busca online (API pública da ANS) ─────────────────────────────────────

    def _mostrar_busca_online(self) -> None:
        if getattr(self, "_online", None) is None:
            self._online = tk.Frame(self, bg=BG, pady=6)
            tk.Label(
                self._online, text="Nada encontrado na lista.",
                font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
            ).pack()
            self._btn_online = tk.Button(
                self._online, text="🌐  Buscar na internet (TUSS/ANS)",
                font=FONT_SMALL, bg=ACCENT, fg="#0a1628", relief="flat",
                cursor="hand2", activebackground=ACCENT2, padx=14, pady=6,
                command=self._buscar_online,
            )
            self._btn_online.pack(pady=(4, 0))
            self._lbl_online = tk.Label(
                self._online, text="", font=FONT_SMALL, bg=BG, fg=TEXT_DIM,
            )
            self._lbl_online.pack(pady=(4, 0))
        if not self._online.winfo_manager():
            self._btn_online.configure(state="normal")
            self._lbl_online.configure(text="")
            self._online.pack(fill="x", before=self._frame_outer)

    def _esconder_busca_online(self) -> None:
        if getattr(self, "_online", None) is not None:
            self._online.pack_forget()

    def _buscar_online(self) -> None:
        termo = self.busca_var.get().strip()
        if not termo:
            return
        self._btn_online.configure(state="disabled")
        self._lbl_online.configure(text="Buscando na ANS…", fg=TEXT_DIM)

        resultado: dict = {}

        def trabalho():
            try:
                resultado["itens"] = tuss_online.buscar(termo)
            except tuss_online.TussOnlineError as exc:
                resultado["erro"] = str(exc)

        threading.Thread(target=trabalho, daemon=True).start()
        self._aguardar_online(resultado, termo)

    def _aguardar_online(self, resultado: dict, termo: str) -> None:
        """Consulta a thread de rede sem bloquear a UI (Tk não é thread-safe)."""
        if not resultado:
            self.after(100, self._aguardar_online, resultado, termo)
            return
        if not self.winfo_exists() or getattr(self, "_online", None) is None \
                or not self._online.winfo_manager():
            return  # busca mudou enquanto aguardava
        if "erro" in resultado:
            self._btn_online.configure(state="normal")
            self._lbl_online.configure(
                text="Sem conexão com a ANS. Tente novamente.", fg=DANGER)
            return
        itens = resultado["itens"]
        if not itens:
            self._btn_online.configure(state="normal")
            self._lbl_online.configure(text="Nada encontrado na ANS.", fg=TEXT_DIM)
            return
        self._btn_online.configure(state="normal")
        self._lbl_online.configure(text="")
        dlg = DialogoResultadosTuss(self, itens, termo)
        if dlg.escolhido:
            codigo, nome = dlg.escolhido
            novo = DialogoExame(self, self._db, codigo=codigo, nome=nome)
            if novo.resultado:
                self.busca_var.set("")
                self.recarregar()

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
             "codigo": "", "nome": "", "after": None,
             "norm": "", "bg": BG}

        def on_enter(e):
            frame.configure(bg=HOVER); lbl_nome.configure(bg=HOVER)

        def on_leave(e):
            frame.configure(bg=r["bg"]); lbl_nome.configure(bg=r["bg"])

        def restaurar():
            r["after"] = None
            frame.configure(bg=r["bg"]); lbl_nome.configure(bg=r["bg"])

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
        """Destaca grupos/exames que casam com o termo e rola até o primeiro.

        A lista nunca é filtrada. Grupos que casam têm prioridade como alvo;
        sem grupo, o alvo são os exames que casam.
        """
        self._debounce_after = None
        self._limpar_destaques()
        palavras = normalizar(self.busca_var.get()).split()

        if not palavras:
            self._alvos, self._idx = [], 0
            self._atualizar_contador()
            self._esconder_busca_online()
            self._canvas.yview_moveto(0)
            return

        grupos_ok, rows_ok = [], []
        for g in self._grupos_ui:
            if all(p in g["norm"] for p in palavras):
                grupos_ok.append(g)
            for r in g["rows"]:
                if all(p in r["norm"] for p in palavras):
                    rows_ok.append(r)

        for item in grupos_ok + rows_ok:
            self._destacar(item)

        self._alvos = grupos_ok or rows_ok
        self._idx   = 0
        self._atualizar_contador()
        if self._alvos:
            self._esconder_busca_online()
            self._rolar_para(self._alvos[0])
        else:
            self._mostrar_busca_online()

"""
Configuração centralizada dos estilos ttk.
Chamar ``aplicar(root)`` uma única vez na inicialização da aplicação.
"""

from tkinter import ttk
from ..constants import (
    BG, BG2, BG3, ACCENT, ACCENT2, TEXT, TEXT_DIM, BORDER, SELECTED,
    FONT_BTN, FONT_HEAD, FONT_SMALL,
)


def aplicar(root) -> None:  # root: tk.Tk
    """Aplica todos os estilos ttk na janela raiz."""
    st = ttk.Style(root)
    st.theme_use("clam")

    # Notebook principal e de configurações
    st.configure(
        "App.TNotebook",
        background=BG,
        borderwidth=0,
        tabmargins=[0, 0, 0, 0],
    )
    st.configure(
        "App.TNotebook.Tab",
        background=BG2,
        foreground=TEXT_DIM,
        font=FONT_BTN,
        padding=[14, 7],
        borderwidth=0,
    )
    st.map(
        "App.TNotebook.Tab",
        background=[("selected", BG3)],
        foreground=[("selected", ACCENT)],
    )

    # Scrollbar
    st.configure(
        "TScrollbar",
        troughcolor=BG2,
        background=BG3,
        borderwidth=0,
        arrowsize=11,
    )

    # Combobox
    st.configure(
        "TCombobox",
        fieldbackground=BG3,
        background=BG3,
        foreground=TEXT,
        selectbackground=ACCENT,
        borderwidth=0,
        arrowsize=12,
    )
    st.map(
        "TCombobox",
        fieldbackground=[("readonly", BG3)],
        foreground=[("readonly", TEXT)],
    )

    # Treeview (aba de configurações)
    st.configure(
        "Config.Treeview",
        background=BG2,
        foreground=TEXT,
        fieldbackground=BG2,
        rowheight=24,
        font=FONT_SMALL,
        borderwidth=0,
    )
    st.configure(
        "Config.Treeview.Heading",
        background=BG3,
        foreground=ACCENT2,
        font=FONT_HEAD,
        relief="flat",
    )
    st.map(
        "Config.Treeview",
        background=[("selected", SELECTED)],
        foreground=[("selected", TEXT)],
    )

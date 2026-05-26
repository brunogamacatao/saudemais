"""
Ponto de entrada da aplicação Clínica TUSS.

Uso:
    python main.py          # desenvolvimento
    python -m clinica_tuss  # como módulo instalado
"""

from clinica_tuss.ui.app import App


def main() -> None:
    app = App()
    try:
        import pyi_splash
        # Optional: Update text on the splash screen
        pyi_splash.update_text("Loading complete...")
        # Close the splash screen
        pyi_splash.close()
    except ImportError:
        # This happens when running the script directly (not as a bundled EXE)
        pass
    app.mainloop()


if __name__ == "__main__":
    main()

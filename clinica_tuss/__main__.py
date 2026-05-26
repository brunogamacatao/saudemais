"""Permite executar com ``python -m clinica_tuss``."""

from .ui.app import App


def main() -> None:
    app = App()
    app.mainloop()


main()

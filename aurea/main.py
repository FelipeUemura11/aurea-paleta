"""Ponto de entrada do Áurea."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QStandardPaths, QTranslator
from PySide6.QtWidgets import QApplication

from aurea.storage import Armazenamento
from aurea.ui.export_image import icone_do_app
from aurea.ui.main_window import JanelaPrincipal


def criar_app(argv: list[str]) -> QApplication:
    app = QApplication(argv)
    app.setApplicationName("Aurea")  # sem acento: vira o nome da pasta de dados
    app.setApplicationDisplayName("Áurea")
    app.setStyle("Fusion")
    app.setWindowIcon(icone_do_app())
    tradutor = QTranslator(app)  # botões do seletor de cor em português
    pasta = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if tradutor.load("qtbase_pt_BR", pasta):
        app.installTranslator(tradutor)
    return app


def main() -> int:
    app = criar_app(sys.argv)
    pasta = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    janela = JanelaPrincipal(Armazenamento(Path(pasta)))
    janela.show()
    janela.campo.setFocus()
    janela.campo.selectAll()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

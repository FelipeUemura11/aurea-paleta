"""Cores e estilos da interface. Nenhuma cor da interface fica fora daqui."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from aurea.palette import cor_do_texto

FONTES_MONO = ["Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "monospace"]
RAIO_BLOCO = 12


@dataclass(frozen=True)
class Tema:
    nome: str
    fundo: str
    superficie: str
    realce: str  # superfície sob o mouse ou selecionada
    texto: str
    suave: str
    linha: str
    erro: str


CLARO = Tema("claro", "#F4F4F4", "#FFFFFF", "#E6E6E6", "#1C1C1C", "#5E5E5E", "#C9C9C9", "#B3261E")
ESCURO = Tema("escuro", "#1A1A1A", "#282828", "#383838", "#EDEDED", "#A6A6A6", "#4A4A4A", "#FF9C92")


def tema_efetivo(preferencia: str) -> Tema:
    """Resolve "sistema", "claro" ou "escuro" para um Tema."""
    if preferencia == "sistema":
        escuro = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        return ESCURO if escuro else CLARO
    return ESCURO if preferencia == "escuro" else CLARO


def fonte_mono(pixels: int, negrito: bool = False) -> QFont:
    fonte = QFont()
    fonte.setFamilies(FONTES_MONO)
    fonte.setStyleHint(QFont.StyleHint.Monospace)
    fonte.setPixelSize(pixels)
    fonte.setBold(negrito)
    return fonte


def estilo_amostra(fundo: str, texto: str) -> str:
    return (
        f"background: {fundo}; color: {texto}; font-weight: 600;"
        "border: 1px solid rgba(128, 128, 128, 90); border-radius: 4px;"
    )



def _qpalette(t: Tema) -> QPalette:
    """Para o que o QSS não alcança, como o seletor de cor."""
    p = QPalette()
    papeis = {
        QPalette.ColorRole.Window: t.fundo,
        QPalette.ColorRole.WindowText: t.texto,
        QPalette.ColorRole.Base: t.superficie,
        QPalette.ColorRole.AlternateBase: t.realce,
        QPalette.ColorRole.Text: t.texto,
        QPalette.ColorRole.Button: t.superficie,
        QPalette.ColorRole.ButtonText: t.texto,
        QPalette.ColorRole.ToolTipBase: t.superficie,
        QPalette.ColorRole.ToolTipText: t.texto,
        QPalette.ColorRole.PlaceholderText: t.suave,
        QPalette.ColorRole.Highlight: t.texto,
        QPalette.ColorRole.HighlightedText: t.fundo,
    }
    for papel, cor in papeis.items():
        p.setColor(papel, QColor(cor))
    return p


def _qss(t: Tema) -> str:
    return f"""
    QMainWindow, QScrollArea, #conteudo {{ background: {t.fundo}; border: none; }}
    QLabel {{ color: {t.texto}; }}
    QLabel[papel="titulo"] {{ font-size: 13px; font-weight: 600; }}
    QLabel[papel="suave"] {{ color: {t.suave}; }}
    QLabel[papel="erro"] {{ color: {t.erro}; }}

    QLineEdit {{
        background: {t.superficie}; color: {t.texto};
        border: 2px solid {t.linha}; border-radius: 6px; padding: 0 8px;
        selection-background-color: {t.texto}; selection-color: {t.fundo};
    }}
    QLineEdit:focus {{ border-color: {t.texto}; }}
    QLineEdit[erro="true"] {{ border-color: {t.erro}; }}

    QPushButton {{
        background: {t.superficie}; color: {t.texto};
        border: 2px solid {t.superficie}; border-radius: 6px;
        padding: 0 12px; min-height: 28px;
    }}
    QPushButton:hover {{ background: {t.realce}; border-color: {t.realce}; }}
    QPushButton:checked {{ background: {t.texto}; border-color: {t.texto}; color: {t.fundo}; }}
    QPushButton:focus {{ border-color: {t.suave}; }}
    QPushButton:disabled {{ color: {t.suave}; background: {t.fundo}; border-color: {t.fundo}; }}
    QPushButton::menu-indicator {{ image: none; width: 0; }}

    QMenu {{ background: {t.superficie}; color: {t.texto}; border: 1px solid {t.linha}; padding: 4px; }}
    QMenu::item {{ padding: 6px 24px 6px 28px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {t.realce}; }}

    QSlider {{ min-height: 24px; }}
    QSlider::groove:horizontal {{ height: 4px; background: {t.linha}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {t.suave}; border-radius: 2px; }}
    QSlider::handle:horizontal {{
        background: {t.texto}; border: 2px solid {t.fundo};
        width: 14px; height: 14px; margin: -7px 0; border-radius: 9px;
    }}
    QSlider::handle:horizontal:focus {{ border-color: {t.suave}; }}

    QListWidget {{ background: transparent; color: {t.texto}; border: none; outline: none; }}
    QListWidget::item {{ border: 2px solid transparent; border-radius: 6px; padding: 6px; }}
    QListWidget::item:hover {{ background: {t.realce}; }}
    QListWidget::item:focus {{ border-color: {t.suave}; }}
    QListWidget::item:selected {{ background: {t.realce}; color: {t.texto}; }}

    QScrollBar:vertical {{ background: transparent; width: 16px; margin: 0 0 0 8px; }}
    QScrollBar::handle:vertical {{ background: {t.linha}; border-radius: 4px; min-height: 32px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """


def aplicar_tema(preferencia: str) -> Tema:
    app = QApplication.instance()
    assert isinstance(app, QApplication)
    # Deixa a barra de título do Windows e os diálogos no mesmo tema.
    app.styleHints().setColorScheme(
        {"claro": Qt.ColorScheme.Light, "escuro": Qt.ColorScheme.Dark}.get(
            preferencia, Qt.ColorScheme.Unknown
        )
    )
    tema = tema_efetivo(preferencia)
    app.setPalette(_qpalette(tema))
    app.setStyleSheet(_qss(tema))
    return tema

"""Painel lateral com as últimas paletas."""

from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from aurea.palette import Paleta
from aurea.ui.controls import rotulo
from aurea.ui.theme import fonte_mono

MINIATURA = QSize(88, 24)


def _miniatura(paleta: Paleta, escala: float) -> QIcon:
    pixmap = QPixmap(MINIATURA * escala)
    pixmap.setDevicePixelRatio(escala)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    area = QRectF(0.5, 0.5, MINIATURA.width() - 1, MINIATURA.height() - 1)
    recorte = QPainterPath()
    recorte.addRoundedRect(area, 4, 4)
    p.setClipPath(recorte)
    largura = MINIATURA.width() // 4
    for i, cor in enumerate(paleta.cores):
        p.fillRect(i * largura, 0, largura, MINIATURA.height(), QColor(cor.hex))
    p.setPen(QColor(128, 128, 128, 90))
    p.drawPath(recorte)
    p.end()
    icone = QIcon()
    # O mesmo desenho ao selecionar: o Qt tingiria as cores da miniatura.
    for modo in (QIcon.Mode.Normal, QIcon.Mode.Selected, QIcon.Mode.Active):
        icone.addPixmap(pixmap, modo)
    return icone


class PainelHistorico(QWidget):
    escolhida = Signal(object)  # Paleta

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._vazio = rotulo(
            "As paletas que você confirmar com Enter, copiar ou exportar aparecem aqui.", "suave"
        )
        self._vazio.setWordWrap(True)
        self._vazio.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.lista = QListWidget()
        self.lista.setAccessibleName("Últimas paletas")
        self.lista.setIconSize(MINIATURA)
        self.lista.setFont(fonte_mono(12))
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lista.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.lista.itemClicked.connect(self._escolher)
        self.lista.itemActivated.connect(self._escolher)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Histórico", "titulo"))
        layout.addWidget(self._vazio, 1)
        layout.addWidget(self.lista, 1)

    def mostrar(self, paletas: list[Paleta]) -> None:
        self.lista.clear()
        for paleta in paletas:
            item = QListWidgetItem(
                _miniatura(paleta, self.devicePixelRatioF()), paleta.principal.hex
            )
            item.setData(Qt.ItemDataRole.UserRole, paleta)
            item.setToolTip("  ".join(c.hex for c in paleta.cores))
            self.lista.addItem(item)
        self._vazio.setVisible(not paletas)
        self.lista.setVisible(bool(paletas))

    def _escolher(self, item: QListWidgetItem) -> None:
        self.escolhida.emit(item.data(Qt.ItemDataRole.UserRole))

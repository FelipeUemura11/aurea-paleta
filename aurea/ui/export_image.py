"""Imagem 1600x900 da paleta, desenhada com QPainter."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QImage, QPainter, QPainterPath, QPixmap

from aurea.palette import COR_INICIAL, Paleta, cor_do_texto, gerar_paleta
from aurea.storage import escrever_atomico
from aurea.ui.theme import fonte_mono

LARGURA, ALTURA = 1600, 900
MARGEM = 40


def desenhar(paleta: Paleta) -> QImage:
    imagem = QImage(LARGURA, ALTURA, QImage.Format.Format_RGB32)
    p = QPainter(imagem)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    coluna = LARGURA // 4
    nome = QFont()
    nome.setPixelSize(32)
    nome.setWeight(QFont.Weight.DemiBold)
    for i, cor in enumerate(paleta.cores):
        bloco = QRect(i * coluna, 0, coluna, ALTURA)
        p.fillRect(bloco, QColor(cor.hex))
        p.setPen(QColor(cor_do_texto(cor.hex)))
        dentro = bloco.adjusted(MARGEM, MARGEM, -MARGEM, -MARGEM)
        p.setFont(nome)
        p.drawText(dentro, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, cor.nome)
        p.setFont(fonte_mono(56, negrito=True))
        p.drawText(dentro, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom, cor.hex)
    p.end()
    return imagem


def exportar_png(paleta: Paleta, destino: Path) -> None:
    dados = QByteArray()
    buffer = QBuffer(dados)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not desenhar(paleta).save(buffer, "PNG"):  # type: ignore[call-overload]
        raise OSError("não foi possível gerar o PNG")
    escrever_atomico(destino, dados.data())


def imagem_do_icone(lado: int = 256) -> QImage:
    """As 4 cores iniciais em faixas, cada uma com 0,618 da largura da anterior."""
    imagem = QImage(lado, lado, QImage.Format.Format_ARGB32)
    imagem.fill(Qt.GlobalColor.transparent)
    p = QPainter(imagem)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    recorte = QPainterPath()
    recorte.addRoundedRect(0, 0, lado, lado, lado * 0.2, lado * 0.2)
    p.setClipPath(recorte)
    x = 0.0
    largura = lado / sum(0.618**i for i in range(4))
    for cor in gerar_paleta(COR_INICIAL).cores:
        p.fillRect(QRectF(x, 0, lado - x, lado), QColor(cor.hex))
        x += largura
        largura *= 0.618
    p.end()
    return imagem


def icone_do_app() -> QIcon:
    return QIcon(QPixmap.fromImage(imagem_do_icone()))

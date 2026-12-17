"""Blocos grandes de cor e a faixa que os reúne."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QKeyEvent, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton, QBoxLayout, QSizePolicy, QWidget

from aurea.palette import Cor, Paleta, cor_do_texto
from aurea.ui.theme import RAIO_BLOCO, fonte_mono

DURACAO_TRANSICAO = 150
DURACAO_COPIADO = 1200


def _caminho(r: QRectF, cantos: tuple[float, float, float, float]) -> QPainterPath:
    """Retângulo com um raio por canto: sup. esq., sup. dir., inf. dir., inf. esq."""
    se, sd, id_, ie = cantos
    p = QPainterPath()
    p.moveTo(r.left() + se, r.top())
    p.lineTo(r.right() - sd, r.top())
    p.arcTo(r.right() - 2 * sd, r.top(), 2 * sd, 2 * sd, 90, -90)
    p.lineTo(r.right(), r.bottom() - id_)
    p.arcTo(r.right() - 2 * id_, r.bottom() - 2 * id_, 2 * id_, 2 * id_, 0, -90)
    p.lineTo(r.left() + ie, r.bottom())
    p.arcTo(r.left(), r.bottom() - 2 * ie, 2 * ie, 2 * ie, 270, -90)
    p.lineTo(r.left(), r.top() + se)
    p.arcTo(r.left(), r.top(), 2 * se, 2 * se, 180, -90)
    p.closeSubpath()
    return p


class BlocoCor(QAbstractButton):
    def __init__(self, cor: Cor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cor = cor
        self._fundo = QColor(cor.hex)
        self._cantos = (0.0, 0.0, 0.0, 0.0)
        self._em_linha = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._animacao = QVariantAnimation(self)
        self._animacao.setDuration(DURACAO_TRANSICAO)
        self._animacao.valueChanged.connect(self._ao_animar)

        self._copiado = QTimer(self)
        self._copiado.setSingleShot(True)
        self._copiado.setInterval(DURACAO_COPIADO)
        self._copiado.timeout.connect(self.update)
        self._descrever()

    @property
    def cor(self) -> Cor:
        return self._cor

    @property
    def mostrando_copiado(self) -> bool:
        return self._copiado.isActive()

    def definir_cor(self, cor: Cor, animar: bool = True) -> None:
        if cor == self._cor:
            return
        self._cor = cor
        self._copiado.stop()
        self._descrever()
        self._animacao.stop()
        if animar and self.isVisible():
            self._animacao.setStartValue(self._fundo)
            self._animacao.setEndValue(QColor(cor.hex))
            self._animacao.start()
        else:
            self._ao_animar(QColor(cor.hex))

    def definir_forma(self, cantos: tuple[float, float, float, float], em_linha: bool) -> None:
        self._cantos = cantos
        self._em_linha = em_linha
        self.updateGeometry()
        self.update()

    def confirmar_copia(self) -> None:
        self._copiado.start()
        self.update()

    def _descrever(self) -> None:
        self.setAccessibleName(f"{self._cor.nome}, {self._cor.hex}. Copiar HEX")

    def _ao_animar(self, cor: QColor) -> None:
        self._fundo = QColor(cor)
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(448, 80) if self._em_linha else QSize(184, 240)

    def minimumSizeHint(self) -> QSize:
        return QSize(160, 72) if self._em_linha else QSize(160, 152)

    def keyPressEvent(self, evento: QKeyEvent) -> None:
        if evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not evento.isAutoRepeat():
            self.click()
            return
        super().keyPressEvent(evento)

    def event(self, evento: QEvent) -> bool:
        if evento.type() in (QEvent.Type.Enter, QEvent.Type.Leave):
            self.update()
        return super().event(evento)

    def paintEvent(self, _: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect())
        p.fillPath(_caminho(area, self._cantos), self._fundo)

        # Contorno discreto: separa branco de branco e preto do tema escuro.
        p.setPen(QPen(QColor(128, 128, 128, 56), 1))
        p.drawPath(_caminho(area.adjusted(0.5, 0.5, -0.5, -0.5), self._cantos))

        texto = QColor(cor_do_texto(self._fundo.name()))
        if self.hasFocus():
            dentro = tuple(max(c - 5.0, 4.0) for c in self._cantos)
            p.setPen(QPen(texto, 2))
            p.drawPath(_caminho(area.adjusted(6, 6, -6, -6), dentro))  # type: ignore[arg-type]

        p.setPen(texto)
        self._desenhar_textos(p, area.adjusted(16, 16, -16, -16))

    def _desenhar_textos(self, p: QPainter, r: QRectF) -> None:
        esq, dir_ = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight
        topo, base = Qt.AlignmentFlag.AlignTop, Qt.AlignmentFlag.AlignBottom
        rgb = "RGB " + ", ".join(map(str, self._cor.rgb))
        h, s, b = self._cor.hsb_exibicao
        detalhes = f"{rgb}\nHSB {h}°, {s}%, {b}%"

        nome = QFont(self.font())
        nome.setPixelSize(14)
        nome.setWeight(QFont.Weight.DemiBold)
        acao = "Copiado" if self.mostrando_copiado else "Copiar" if self.underMouse() else ""

        p.setFont(nome)
        p.drawText(r, esq | topo, self._cor.nome)
        if self._em_linha:
            if acao:
                p.drawText(r.adjusted(96, 0, 0, 0), esq | topo, acao)
            p.setFont(fonte_mono(22, negrito=True))
            p.drawText(r.adjusted(0, 0, 0, 5), esq | base, self._cor.hex)
            p.setFont(fonte_mono(12))
            # Alinhado à direita como bloco, com as linhas começando juntas.
            caixa = r.adjusted(r.width() - 152, 0, 0, 0)
            p.drawText(caixa, esq | Qt.AlignmentFlag.AlignVCenter, detalhes)
        else:
            if acao:
                p.drawText(r, dir_ | topo, acao)
            p.setFont(fonte_mono(12))
            altura = p.fontMetrics().lineSpacing() * 2
            p.drawText(r, esq | base, detalhes)
            p.setFont(fonte_mono(24, negrito=True))
            p.drawText(r.adjusted(0, 0, 0, -altura - 8), esq | base, self._cor.hex)


class FaixaCores(QWidget):
    """Os 4 blocos encostados: em colunas ou, em janelas estreitas, em lista."""

    cor_clicada = Signal(object)  # BlocoCor

    def __init__(self, paleta: Paleta, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.blocos = [BlocoCor(c, self) for c in paleta.cores]
        self._layout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        for bloco in self.blocos:
            self._layout.addWidget(bloco, 1)
            bloco.clicked.connect(lambda _=False, b=bloco: self.cor_clicada.emit(b))
        self.definir_em_lista(False)

    def definir_em_lista(self, em_lista: bool) -> None:
        direcao = QBoxLayout.Direction
        self._layout.setDirection(direcao.TopToBottom if em_lista else direcao.LeftToRight)
        r = float(RAIO_BLOCO)
        primeiro = (r, r, 0.0, 0.0) if em_lista else (r, 0.0, 0.0, r)
        ultimo = (0.0, 0.0, r, r) if em_lista else (0.0, r, r, 0.0)
        formas = [primeiro, (0.0,) * 4, (0.0,) * 4, ultimo]
        for bloco, cantos in zip(self.blocos, formas):
            bloco.definir_forma(cantos, em_lista)  # type: ignore[arg-type]

    def definir_paleta(self, paleta: Paleta, animar: bool = True) -> None:
        for bloco, cor in zip(self.blocos, paleta.cores):
            bloco.definir_cor(cor, animar)

"""Campo HEX e ajustes do destaque."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import (
    QButtonGroup,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from aurea.palette import Ajustes, EstadoHex, Paleta, arred, estado_hex, normalizar_hex
from aurea.ui.theme import fonte_mono


def rotulo(texto: str, papel: str) -> QLabel:
    label = QLabel(texto)
    label.setProperty("papel", papel)
    return label


class CampoHex(QLineEdit):
    """Emite digitada a cada HEX válido e confirmada quando a pessoa tecla Enter."""

    digitada = Signal(str)
    confirmada = Signal(str)
    erro_mudou = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._com_erro = False
        self.setFont(fonte_mono(15))
        self.setFixedSize(128, 32)
        self.setPlaceholderText("#00B2A9")
        self.setAccessibleName("Cor da marca em HEX")
        self.textEdited.connect(self._ao_editar)
        self.returnPressed.connect(self._ao_confirmar)

    @property
    def com_erro(self) -> bool:
        return self._com_erro

    def mostrar(self, hex_: str) -> None:
        self.setText(hex_)
        self._definir_erro(False)

    def _ao_editar(self, texto: str) -> None:
        estado = estado_hex(texto)
        self._definir_erro(estado is EstadoHex.INVALIDO)
        if estado is EstadoHex.VALIDO:
            self.digitada.emit(normalizar_hex(texto))

    def _ao_confirmar(self) -> None:
        if estado_hex(self.text()) is not EstadoHex.VALIDO:
            self._definir_erro(True)
            return
        hex_ = normalizar_hex(self.text())
        self.mostrar(hex_)
        self.confirmada.emit(hex_)

    def _definir_erro(self, erro: bool) -> None:
        if erro == self._com_erro:
            return
        self._com_erro = erro
        self.setProperty("erro", erro)
        self.style().unpolish(self)
        self.style().polish(self)
        self.erro_mudou.emit(erro)


class _Deslizante(QSlider):
    """Só reage à roda do mouse em foco, para não mudar ao rolar a janela."""

    def __init__(self, nome: str) -> None:
        super().__init__(Qt.Orientation.Horizontal)
        self.setRange(0, 100)
        self.setPageStep(10)
        self.setAccessibleName(nome)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, evento: QWheelEvent) -> None:
        if self.hasFocus():
            super().wheelEvent(evento)
        else:
            evento.ignore()


class ControlesDestaque(QWidget):
    alterado = Signal(object)  # Ajustes

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._ajustes = Ajustes()

        grupo = QButtonGroup(self)  # só um marcado por vez
        self.direcoes: dict[int, QPushButton] = {}
        linha = QHBoxLayout()
        linha.setSpacing(8)
        for direcao, texto in ((-1, "−137,5°"), (1, "+137,5°")):
            botao = QPushButton(texto)
            botao.setCheckable(True)
            botao.setAccessibleName(f"Girar o destaque em {texto}")
            botao.clicked.connect(
                lambda _=False, d=direcao: self._mudar(replace(self._ajustes, direcao=d))
            )
            grupo.addButton(botao)
            self.direcoes[direcao] = botao
            linha.addWidget(botao)
        self.restaurar = QPushButton("Restaurar")
        self.restaurar.clicked.connect(lambda: self._mudar(Ajustes()))
        linha.addStretch(1)
        linha.addWidget(self.restaurar)

        self.saturacao = _Deslizante("Saturação do destaque")
        self.brilho = _Deslizante("Brilho do destaque")
        self.saturacao.valueChanged.connect(
            lambda v: self._mudar(replace(self._ajustes, saturacao=float(v)))
        )
        self.brilho.valueChanged.connect(
            lambda v: self._mudar(replace(self._ajustes, brilho=float(v)))
        )
        self._valores: dict[QSlider, QLabel] = {}
        grade = QGridLayout()
        grade.setHorizontalSpacing(16)
        grade.setVerticalSpacing(8)
        for i, (nome, slider) in enumerate((("Saturação", self.saturacao), ("Brilho", self.brilho))):
            valor = QLabel()
            valor.setFont(fonte_mono(13))
            valor.setFixedWidth(40)
            valor.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._valores[slider] = valor
            grade.addWidget(rotulo(nome, "suave"), i, 0)
            grade.addWidget(slider, i, 1)
            grade.addWidget(valor, i, 2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Ajustes do destaque", "titulo"))
        layout.addLayout(linha)
        layout.addLayout(grade)

    def mostrar(self, paleta: Paleta) -> None:
        """Reflete a paleta nos controles sem emitir sinais."""
        self._ajustes = paleta.ajustes
        self.direcoes[paleta.ajustes.direcao].setChecked(True)
        valores = ((self.saturacao, paleta.saturacao_destaque), (self.brilho, paleta.ajustes.brilho))
        for slider, valor in valores:
            slider.blockSignals(True)
            slider.setValue(arred(valor))
            slider.blockSignals(False)
            self._valores[slider].setText(f"{arred(valor)}%")
        self.restaurar.setEnabled(paleta.ajustes != Ajustes())

    def _mudar(self, ajustes: Ajustes) -> None:
        if ajustes != self._ajustes:
            self._ajustes = ajustes
            self.alterado.emit(ajustes)

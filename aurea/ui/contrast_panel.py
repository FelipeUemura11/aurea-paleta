"""Contraste entre os 6 pares de cores da paleta."""

from __future__ import annotations

from itertools import combinations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

from aurea.palette import Legibilidade, Paleta, legibilidade, razao_contraste, truncar_2
from aurea.ui.controls import rotulo
from aurea.ui.theme import estilo_amostra, fonte_mono


class PainelContraste(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        grade = QGridLayout(self)
        grade.setContentsMargins(0, 0, 0, 0)
        grade.setHorizontalSpacing(8)
        grade.setVerticalSpacing(4)
        grade.setColumnStretch(1, 1)
        grade.addWidget(rotulo("Legibilidade entre as cores", "titulo"), 0, 0, 1, 4, Qt.AlignmentFlag.AlignTop)
        grade.setRowMinimumHeight(0, 24)

        self._linhas: list[tuple[QLabel, QLabel, QLabel, QLabel]] = []
        for i in range(1, 7):
            amostra = QLabel("Aa")
            amostra.setFixedSize(32, 24)
            amostra.setAlignment(Qt.AlignmentFlag.AlignCenter)
            nomes, razao, nivel = QLabel(), QLabel(), QLabel()
            razao.setFont(fonte_mono(13))
            razao.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            nivel.setMinimumWidth(112)  # cabe o rótulo mais longo: a coluna não pula
            linha = (amostra, nomes, razao, nivel)
            for coluna, widget in enumerate(linha):
                grade.addWidget(widget, i, coluna)
            self._linhas.append(linha)
        grade.setRowStretch(7, 1)

    def textos(self) -> list[tuple[str, str, str]]:
        return [(n.text(), r.text(), t.text()) for _, n, r, t in self._linhas]

    def mostrar(self, paleta: Paleta) -> None:
        for linha, (a, b) in zip(self._linhas, combinations(paleta.cores, 2)):
            amostra, nomes, razao, nivel = linha
            valor = razao_contraste(a.hex, b.hex)
            resultado = legibilidade(valor)
            amostra.setStyleSheet(estilo_amostra(a.hex, b.hex))
            nomes.setText(f"{a.nome} e {b.nome.lower()}")
            razao.setText(f"{truncar_2(valor):.2f}:1".replace(".", ","))
            nivel.setText(resultado.value)
            papel = "suave" if resultado is Legibilidade.EVITE else "titulo"
            if nivel.property("papel") != papel:
                nivel.setProperty("papel", papel)
                nivel.style().unpolish(nivel)
                nivel.style().polish(nivel)

"""Janela principal: liga a entrada, a paleta, o histórico e a exportação."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QColor, QGuiApplication, QResizeEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QColorDialog,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from aurea.palette import (
    COR_INICIAL,
    MENSAGEM_HEX_INVALIDO,
    Ajustes,
    Paleta,
    avisos,
    gerar_paleta,
    para_css,
)
from aurea.storage import Armazenamento, exportar_json
from aurea.ui.color_block import DURACAO_COPIADO, BlocoCor, FaixaCores
from aurea.ui.contrast_panel import PainelContraste
from aurea.ui.controls import CampoHex, ControlesDestaque, rotulo
from aurea.ui.export_image import exportar_png
from aurea.ui.history_panel import PainelHistorico
from aurea.ui.theme import aplicar_tema

LARGURA_ESTREITA = 720
LARGURA_HISTORICO = 208
LARGURA_MAXIMA = 16777215  # QWIDGETSIZE_MAX: sem limite
# Abaixo disso o histórico não cabe ao lado do conteúdo e passa a ocupar o lugar dele.
LARGURA_COM_HISTORICO = 944


class JanelaPrincipal(QMainWindow):
    def __init__(self, armazenamento: Armazenamento) -> None:
        super().__init__()
        self._arm = armazenamento
        historico = armazenamento.historico()
        self.paleta = historico[0] if historico else gerar_paleta(COR_INICIAL)
        self._estreita: bool | None = None
        self._cabe_historico: bool | None = None
        self._historico_aberto = True

        self.setWindowTitle("Áurea")
        self.setMinimumSize(480, 560)
        self.resize(960, 640)
        self._montar()
        self._montar_tema()

        self.historico.mostrar(historico)
        self.campo.mostrar(self.paleta.principal.hex)
        self._atualizar(animar=False)
        self._adaptar()

    # --- Montagem ------------------------------------------------------------

    def _montar(self) -> None:
        self.campo = CampoHex()
        self.campo.digitada.connect(self._ao_digitar)
        self.campo.confirmada.connect(self._ao_confirmar)
        self.campo.erro_mudou.connect(self._ao_mudar_erro)
        self.botao_cor = QPushButton("Escolher cor")
        self.botao_cor.clicked.connect(self._abrir_seletor)
        self.botao_historico = QPushButton("Histórico")
        self.botao_historico.setCheckable(True)
        self.botao_historico.clicked.connect(self._alternar_historico)
        self.botao_tema = QPushButton("Tema")

        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(self.campo)
        topo.addWidget(self.botao_cor)
        topo.addStretch(1)
        topo.addWidget(self.botao_historico)
        topo.addWidget(self.botao_tema)

        self.erro = rotulo(MENSAGEM_HEX_INVALIDO, "erro")
        self.erro.setWordWrap(True)
        self.erro.hide()

        self.faixa = FaixaCores(self.paleta)
        self.faixa.cor_clicada.connect(self._copiar_cor)
        self.aviso = rotulo("", "suave")
        self.aviso.setWordWrap(True)

        self.controles = ControlesDestaque()
        self.controles.alterado.connect(self._ao_ajustar)
        self.contraste = PainelContraste()

        esquerda = QVBoxLayout()
        esquerda.setSpacing(24)
        esquerda.addWidget(self.controles)
        esquerda.addLayout(self._montar_exportacao())
        esquerda.addStretch(1)

        self._inferior = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self._inferior.setSpacing(24)
        self._inferior.addLayout(esquerda, 1)
        self._inferior.addWidget(self.contraste, 1)

        conteudo = QWidget()
        conteudo.setObjectName("conteudo")
        coluna = QVBoxLayout(conteudo)
        coluna.setContentsMargins(0, 0, 0, 0)
        coluna.setSpacing(16)
        coluna.addWidget(self.faixa, 1)
        coluna.addWidget(self.aviso)
        coluna.addLayout(self._inferior)

        self._rolagem = QScrollArea()
        self._rolagem.setWidgetResizable(True)
        self._rolagem.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._rolagem.setWidget(conteudo)

        self.historico = PainelHistorico()
        self.historico.escolhida.connect(self._ao_escolher_historico)

        centro = QHBoxLayout()
        centro.setSpacing(24)
        centro.addWidget(self._rolagem, 1)
        centro.addWidget(self.historico)

        raiz = QWidget()
        raiz.setObjectName("conteudo")
        layout = QVBoxLayout(raiz)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        layout.addLayout(topo)
        layout.addWidget(self.erro)
        layout.addLayout(centro, 1)
        self.setCentralWidget(raiz)

    def _montar_exportacao(self) -> QVBoxLayout:
        self.botao_css = QPushButton("Copiar CSS")
        self.botao_png = QPushButton("Salvar PNG")
        self.botao_json = QPushButton("Salvar JSON")
        self.botao_css.clicked.connect(self._copiar_css)
        self.botao_png.clicked.connect(lambda: self._exportar("png", exportar_png))
        self.botao_json.clicked.connect(lambda: self._exportar("json", exportar_json))
        self.status = rotulo("", "suave")
        self.status.setWordWrap(True)
        self.status.hide()

        self._volta_css = QTimer(self)
        self._volta_css.setSingleShot(True)
        self._volta_css.setInterval(DURACAO_COPIADO)
        self._volta_css.timeout.connect(lambda: self.botao_css.setText("Copiar CSS"))

        linha = QHBoxLayout()
        linha.setSpacing(8)
        for botao in (self.botao_css, self.botao_png, self.botao_json):
            linha.addWidget(botao, 1)
        layout = QVBoxLayout()
        layout.setSpacing(8)
        layout.addWidget(rotulo("Exportar", "titulo"))
        layout.addLayout(linha)
        layout.addWidget(self.status)
        return layout

    def _montar_tema(self) -> None:
        self._tema = self._arm.tema()
        menu = QMenu(self)
        grupo = QActionGroup(self)
        opcoes = (("sistema", "Igual ao sistema"), ("claro", "Claro"), ("escuro", "Escuro"))
        for valor, texto in opcoes:
            acao = QAction(texto, self, checkable=True, checked=valor == self._tema)
            acao.triggered.connect(lambda _=False, v=valor: self.definir_tema(v))
            grupo.addAction(acao)
            menu.addAction(acao)
        self.botao_tema.setMenu(menu)
        aplicar_tema(self._tema)
        QGuiApplication.styleHints().colorSchemeChanged.connect(self._ao_mudar_sistema)

    # --- Tema ----------------------------------------------------------------

    def definir_tema(self, preferencia: str) -> None:
        self._tema = preferencia
        aplicar_tema(preferencia)
        try:
            self._arm.salvar_tema(preferencia)
        except OSError:
            self._informar("Não foi possível salvar a escolha de tema.", erro=True)

    def _ao_mudar_sistema(self) -> None:
        if self._tema == "sistema":
            aplicar_tema("sistema")

    # --- Paleta --------------------------------------------------------------

    def _definir(self, paleta: Paleta, animar: bool = True) -> None:
        if paleta != self.paleta:
            self.paleta = paleta
            self.status.hide()
            self._atualizar(animar)

    def _atualizar(self, animar: bool = True) -> None:
        self.faixa.definir_paleta(self.paleta, animar)
        self.controles.mostrar(self.paleta)
        self.contraste.mostrar(self.paleta)
        mensagens = avisos(self.paleta)
        self.aviso.setText("\n".join(mensagens))
        self.aviso.setVisible(bool(mensagens))

    def _ao_digitar(self, hex_: str) -> None:
        # Repetir a mesma cor não é uma nova cor: os ajustes continuam.
        if hex_ != self.paleta.principal.hex:
            self._definir(gerar_paleta(hex_))

    def _ao_confirmar(self, hex_: str) -> None:
        self._ao_digitar(hex_)
        self._guardar()

    def _ao_mudar_erro(self, erro: bool) -> None:
        self.erro.setVisible(erro)

    def _ao_ajustar(self, ajustes: Ajustes) -> None:
        # Sem transição: o bloco acompanha o slider em tempo real.
        self._definir(gerar_paleta(self.paleta.principal.hex, ajustes), animar=False)

    def _abrir_seletor(self) -> None:
        cor = QColorDialog.getColor(QColor(self.paleta.principal.hex), self, "Escolher cor")
        if cor.isValid():
            hex_ = cor.name().upper()
            self.campo.mostrar(hex_)
            self._ao_confirmar(hex_)

    # --- Histórico -----------------------------------------------------------

    def _guardar(self) -> None:
        try:
            self.historico.mostrar(self._arm.adicionar(self.paleta))
        except OSError:
            self._informar("Não foi possível salvar no histórico.", erro=True)

    def _ao_escolher_historico(self, paleta: Paleta) -> None:
        self.campo.mostrar(paleta.principal.hex)
        self._definir(paleta)
        if not self._cabe_historico:
            self._mostrar_historico(False)

    def _alternar_historico(self, aberto: bool) -> None:
        if self._cabe_historico:
            self._historico_aberto = aberto
        self._mostrar_historico(aberto)

    def _mostrar_historico(self, aberto: bool) -> None:
        self.botao_historico.setChecked(aberto)
        self.historico.setVisible(aberto)
        self._rolagem.setVisible(bool(self._cabe_historico) or not aberto)

    # --- Copiar e exportar ---------------------------------------------------

    def _copiar_cor(self, bloco: BlocoCor) -> None:
        QGuiApplication.clipboard().setText(bloco.cor.hex)
        bloco.confirmar_copia()
        self._guardar()

    def _copiar_css(self) -> None:
        QGuiApplication.clipboard().setText(para_css(self.paleta))
        self.botao_css.setText("Copiado")
        self._volta_css.start()
        self._guardar()

    def _exportar(self, extensao: str, salvar: Callable[[Paleta, Path], None]) -> None:
        pasta = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        sugestao = Path(pasta) / f"paleta-{self.paleta.principal.hex[1:]}.{extensao}"
        nome, _ = QFileDialog.getSaveFileName(
            self, f"Salvar {extensao.upper()}", str(sugestao), f"{extensao.upper()} (*.{extensao})"
        )
        if not nome:
            return
        destino = Path(nome)
        if destino.suffix.lower() != f".{extensao}":
            destino = destino.with_name(f"{destino.name}.{extensao}")
        try:
            salvar(self.paleta, destino)
        except OSError:
            self._informar(
                f"Não foi possível salvar {destino.name}. Escolha outra pasta.", erro=True
            )
            return
        self._informar(f"{destino.name} salvo.")
        self._guardar()

    def _informar(self, texto: str, erro: bool = False) -> None:
        self.status.setText(texto)
        self.status.setProperty("papel", "erro" if erro else "suave")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.show()

    # --- Layout responsivo ---------------------------------------------------

    def resizeEvent(self, evento: QResizeEvent) -> None:
        super().resizeEvent(evento)
        self._adaptar()

    def _adaptar(self) -> None:
        estreita = self.width() < LARGURA_ESTREITA
        if estreita != self._estreita:
            self._estreita = estreita
            direcao = QBoxLayout.Direction
            self._inferior.setDirection(direcao.TopToBottom if estreita else direcao.LeftToRight)
            self.faixa.definir_em_lista(estreita)

        cabe = self.width() >= LARGURA_COM_HISTORICO
        if cabe != self._cabe_historico:
            self._cabe_historico = cabe
            self.historico.setMinimumWidth(LARGURA_HISTORICO)
            self.historico.setMaximumWidth(LARGURA_HISTORICO if cabe else LARGURA_MAXIMA)
            self._mostrar_historico(cabe and self._historico_aberto)

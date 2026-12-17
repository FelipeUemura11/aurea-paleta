import json

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QColorDialog, QFileDialog

from aurea.main import criar_app
from aurea.palette import AVISO_NEUTRA, AVISO_PARECIDAS, Ajustes, gerar_paleta
from aurea.storage import Armazenamento
from aurea.ui.main_window import JanelaPrincipal


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or criar_app(["aurea"])


@pytest.fixture
def arm(tmp_path):
    return Armazenamento(tmp_path / "dados")


@pytest.fixture
def janela(app, arm):
    j = JanelaPrincipal(arm)
    j.show()
    yield j
    j.close()
    j.deleteLater()


def digitar(janela, texto):
    janela.campo.selectAll()
    QTest.keyClicks(janela.campo, texto)


def blocos(janela):
    return [b.cor.hex for b in janela.faixa.blocos]


def test_primeira_vez(janela):
    assert janela.campo.text() == "#00B2A9"
    assert blocos(janela) == ["#00B2A9", "#F29F00", "#80CFCB", "#004541"]
    assert not janela.aviso.isVisible()


def test_digitar_gera_os_4_blocos_sem_salvar(janela, arm):
    digitar(janela, "ff0000")
    assert blocos(janela) == ["#FF0000", "#0047F2", "#FF9E9E", "#610000"]
    assert arm.historico() == []


def test_bloco_termina_a_transicao_na_cor_certa(janela):
    digitar(janela, "#FF0000")
    QTest.qWait(300)
    assert janela.faixa.blocos[0].grab().toImage().pixelColor(80, 60).name() == "#ff0000"


def test_incompleto_mantem_a_paleta_e_so_acusa_no_enter(janela, arm):
    digitar(janela, "#12")
    assert blocos(janela)[0] == "#00B2A9"
    assert not janela.erro.isVisible()
    QTest.keyClick(janela.campo, Qt.Key.Key_Return)
    assert janela.erro.isVisible()
    assert arm.historico() == []
    QTest.keyClicks(janela.campo, "3")
    assert not janela.erro.isVisible()
    assert blocos(janela)[0] == "#112233"


def test_caractere_invalido_acusa_na_hora(janela):
    digitar(janela, "#0G")
    assert janela.erro.isVisible()
    assert janela.campo.com_erro


def test_enter_normaliza_e_salva(janela, arm):
    digitar(janela, " 0ba ")
    QTest.keyClick(janela.campo, Qt.Key.Key_Return)
    assert janela.campo.text() == "#00BBAA"
    assert arm.historico() == [gerar_paleta("#00BBAA")]
    assert janela.historico.lista.count() == 1


def test_avisos(janela):
    digitar(janela, "#FFF")
    assert janela.aviso.text() == f"{AVISO_NEUTRA}\n{AVISO_PARECIDAS}"


@pytest.mark.parametrize("tecla", [None, Qt.Key.Key_Return, Qt.Key.Key_Space])
def test_copiar_bloco(janela, arm, tecla):
    bloco = janela.faixa.blocos[1]
    if tecla is None:
        QTest.mouseClick(bloco, Qt.MouseButton.LeftButton)
    else:
        bloco.setFocus()
        QTest.keyClick(bloco, tecla)
    assert QGuiApplication.clipboard().text() == "#F29F00"
    assert bloco.mostrando_copiado
    assert len(arm.historico()) == 1
    QTest.qWait(1300)
    assert not bloco.mostrando_copiado


def test_ajustes_e_restaurar(janela, arm):
    c = janela.controles
    QTest.mouseClick(c.direcoes[1], Qt.MouseButton.LeftButton)
    assert blocos(janela) == ["#00B2A9", "#F200B8", "#80CFCB", "#004541"]
    c.saturacao.setValue(50)
    c.brilho.setValue(60)
    assert janela.paleta.ajustes == Ajustes(1, 50, 60)
    assert arm.historico() == []
    QTest.mouseClick(c.restaurar, Qt.MouseButton.LeftButton)
    assert blocos(janela)[1] == "#F29F00"
    assert not c.restaurar.isEnabled()


def test_nova_cor_restaura_os_ajustes_mas_repetir_a_mesma_nao(janela):
    janela.controles.brilho.setValue(50)
    digitar(janela, "#00B2A9")
    # Digitar passa por "#00B", que é outra cor válida: só o Enter na mesma cor conta.
    janela.controles.brilho.setValue(50)
    QTest.keyClick(janela.campo, Qt.Key.Key_Return)
    assert janela.paleta.ajustes.brilho == 50
    digitar(janela, "#FF0000")
    assert janela.paleta.ajustes == Ajustes()


def test_seletor(janela, arm, monkeypatch):
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_: QColor("#ff0000"))
    janela.botao_cor.click()
    assert janela.campo.text() == "#FF0000"
    assert arm.historico()[0].principal.hex == "#FF0000"
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_: QColor())  # cancelado
    janela.botao_cor.click()
    assert janela.campo.text() == "#FF0000"


def test_reabrir_carrega_a_ultima_paleta(app, arm):
    paleta = gerar_paleta("#1A1A2E", Ajustes(1, 40, 60))
    arm.adicionar(paleta)
    j = JanelaPrincipal(arm)
    assert j.paleta == paleta
    assert (j.controles.saturacao.value(), j.controles.brilho.value()) == (40, 60)


def test_escolher_no_historico(janela, arm):
    paleta = gerar_paleta("#FF0000", Ajustes(1, 40, 60))
    janela.historico.mostrar([paleta])
    janela.historico.lista.itemClicked.emit(janela.historico.lista.item(0))
    assert janela.paleta == paleta
    assert janela.campo.text() == "#FF0000"


def test_exportar(janela, arm, tmp_path, monkeypatch):
    alvos = iter([str(tmp_path / "ação"), str(tmp_path / "p.json")])  # 1º sem extensão
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (next(alvos), ""))
    janela.botao_png.click()
    janela.botao_json.click()
    imagem = QImage(str(tmp_path / "ação.png"))
    assert (imagem.width(), imagem.height()) == (1600, 900)
    assert [imagem.pixelColor(x, 450).name().upper() for x in (200, 600, 1000, 1400)] == (
        blocos(janela)
    )
    assert len(json.loads((tmp_path / "p.json").read_text("utf-8"))["cores"]) == 4
    assert len(arm.historico()) == 1


def test_falha_ao_exportar_informa(janela, tmp_path, monkeypatch):
    (tmp_path / "arquivo").write_text("")
    alvo = str(tmp_path / "arquivo" / "p.png")
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (alvo, ""))
    janela.botao_png.click()
    assert "Não foi possível salvar" in janela.status.text()


def test_copiar_css(janela):
    janela.botao_css.click()
    assert "--cor-destaque: #F29F00;" in QGuiApplication.clipboard().text()


def test_painel_de_legibilidade(janela):
    textos = janela.contraste.textos()
    assert textos[0] == ("Principal e destaque", "1,22:1", "Evite para texto")
    assert textos[2] == ("Principal e contraste", "4,11:1", "Só texto grande")
    assert textos[5] == ("Clara e contraste", "6,07:1", "Texto normal")


def test_tema_e_lembrado(janela, arm):
    janela.definir_tema("escuro")
    assert arm.tema() == "escuro"
    assert QApplication.instance().palette().window().color().name() == "#1a1a1a"
    janela.definir_tema("claro")


@pytest.mark.parametrize("largura", [480, 600, 719, 720, 943, 944, 960, 1400])
def test_nada_fica_cortado_na_horizontal(janela, largura):
    janela.resize(largura, 560)
    QTest.qWait(20)
    rolagem = janela._rolagem
    assert janela.width() == largura
    assert rolagem.isVisible()
    assert rolagem.widget().width() <= rolagem.viewport().width()


def test_historico_na_janela_estreita_substitui_o_conteudo(janela):
    janela.resize(480, 560)
    QTest.qWait(20)
    assert not janela.historico.isVisible()
    janela.botao_historico.click()
    assert janela.historico.isVisible() and not janela._rolagem.isVisible()
    janela.resize(960, 640)
    QTest.qWait(20)
    assert janela.historico.isVisible() and janela._rolagem.isVisible()

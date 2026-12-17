import pytest

from aurea.palette import (
    AVISO_NEUTRA,
    AVISO_PARECIDAS,
    Ajustes,
    EstadoHex,
    Legibilidade,
    arred,
    avisos,
    cor_do_texto,
    estado_hex,
    gerar_paleta,
    legibilidade,
    normalizar_hex,
    para_css,
    para_dicionario,
    razao_contraste,
    truncar_2,
)

TABELA = [
    ("#00B2A9", "#F29F00", "#80CFCB", "#004541"),
    ("#FF0000", "#0047F2", "#FF9E9E", "#610000"),
    ("#1A1A2E", "#A8F289", "#68687D", "#0A0A12"),
    ("#808080", "#F2F2F2", "#B0B0B0", "#303030"),
    ("#000000", "#F2F2F2", "#616161", "#000000"),
    ("#FFFFFF", "#F2F2F2", "#FFFFFF", "#616161"),
]


@pytest.mark.parametrize("esperada", TABELA, ids=lambda t: t[0])
def test_tabela_de_referencia(esperada):
    assert tuple(c.hex for c in gerar_paleta(esperada[0]).cores) == esperada


def test_direcao_positiva():
    assert gerar_paleta("#00B2A9", Ajustes(direcao=1)).destaque.hex == "#F200B8"


def test_ajustes_mudam_so_o_destaque():
    padrao = gerar_paleta("#00B2A9")
    ajustada = gerar_paleta("#00B2A9", Ajustes(1, 40, 60))
    assert ajustada.destaque != padrao.destaque
    assert (ajustada.principal, ajustada.clara, ajustada.contraste) == (
        padrao.principal, padrao.clara, padrao.contraste,
    )


@pytest.mark.parametrize("ajuste", [(0, None, 95), (-1, 101, 95), (-1, None, -1)])
def test_ajustes_fora_da_faixa(ajuste):
    with pytest.raises(ValueError):
        Ajustes(*ajuste)


@pytest.mark.parametrize("texto", ["0ba", "#0BA", " #00bbaa ", "00BBAA"])
def test_normaliza(texto):
    assert normalizar_hex(texto) == "#00BBAA"


@pytest.mark.parametrize("texto", ["", "#", "12345", "#GGGGGG", "#1234567", "##123", "１２３"])
def test_invalidos(texto):
    with pytest.raises(ValueError):
        normalizar_hex(texto)


def test_estado_durante_a_digitacao():
    assert estado_hex("#00B2") is EstadoHex.INCOMPLETO
    assert estado_hex("#00X") is EstadoHex.INVALIDO
    assert estado_hex("#00B2A9") is EstadoHex.VALIDO


def test_arredonda_meio_para_cima():
    assert [arred(x) for x in (0.5, 1.5, 2.5, 2.49)] == [1, 2, 3, 2]


def test_matiz_exibido_nunca_e_360():
    assert gerar_paleta("#FF0001").principal.hsb_exibicao[0] == 0


def test_contraste_wcag():
    assert truncar_2(razao_contraste("#00B2A9", "#F29F00")) == 1.22
    assert truncar_2(razao_contraste("#80CFCB", "#004541")) == 6.07
    assert truncar_2(razao_contraste("#000000", "#FFFFFF")) == 21
    assert truncar_2(4.4999) == 4.49


def test_faixas_de_legibilidade():
    assert legibilidade(4.5) is Legibilidade.NORMAL
    assert legibilidade(4.4999) is Legibilidade.GRANDE
    assert legibilidade(2.9999) is Legibilidade.EVITE


def test_cor_do_texto():
    assert cor_do_texto("#00B2A9") == "#000000"
    assert cor_do_texto("#004541") == "#FFFFFF"


def test_avisos():
    assert avisos(gerar_paleta("#00B2A9")) == []
    assert avisos(gerar_paleta("#808080")) == [AVISO_NEUTRA]
    assert avisos(gerar_paleta("#FFFFFF")) == [AVISO_NEUTRA, AVISO_PARECIDAS]


def test_aviso_neutra_some_ao_avivar_o_destaque():
    assert avisos(gerar_paleta("#808080", Ajustes(saturacao=60))) == []


def test_css():
    assert para_css(gerar_paleta("#00B2A9")) == (
        ":root {\n"
        "  --cor-principal: #00B2A9;\n"
        "  --cor-destaque: #F29F00;\n"
        "  --cor-clara: #80CFCB;\n"
        "  --cor-contraste: #004541;\n"
        "}\n"
    )


def test_dicionario():
    cor = para_dicionario(gerar_paleta("#00B2A9"))["cores"][0]
    assert cor == {
        "nome": "Principal", "hex": "#00B2A9", "rgb": [0, 178, 169], "hsb": [176.97, 100, 69.8],
    }

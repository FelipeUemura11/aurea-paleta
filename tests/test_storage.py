import json

import pytest

from aurea.palette import Ajustes, gerar_paleta
from aurea.storage import Armazenamento, escrever_atomico, exportar_json


@pytest.fixture
def arm(tmp_path):
    return Armazenamento(tmp_path / "dados")


def test_comeca_vazio(arm):
    assert arm.historico() == []
    assert arm.tema() == "sistema"


def test_guarda_ajustes(arm):
    paleta = gerar_paleta("#00B2A9", Ajustes(1, 40, 60))
    arm.adicionar(paleta)
    assert arm.historico() == [paleta]


def test_limite_de_20_mais_recente_primeiro(arm):
    for i in range(25):
        arm.adicionar(gerar_paleta(f"#0000{i:02X}"))
    hexes = [p.principal.hex for p in arm.historico()]
    assert len(hexes) == 20
    assert (hexes[0], hexes[-1]) == ("#000018", "#000005")


def test_repetida_volta_para_o_topo(arm):
    a, b = gerar_paleta("#111111"), gerar_paleta("#222222")
    for p in (a, b, a):
        arm.adicionar(p)
    assert arm.historico() == [a, b]


@pytest.mark.parametrize("conteudo", [b"{quebrado", b"\xff\xfe\x00", b'{"a": 1}', b""])
def test_corrompido_vira_bak(arm, tmp_path, conteudo):
    arquivo = tmp_path / "dados" / "historico.json"
    arquivo.parent.mkdir()
    arquivo.write_bytes(conteudo)
    assert arm.historico() == []
    assert not arquivo.exists()
    assert (tmp_path / "dados" / "historico.json.bak").read_bytes() == conteudo


def test_item_estragado_nao_derruba_os_outros(arm, tmp_path):
    arquivo = tmp_path / "dados" / "historico.json"
    arquivo.parent.mkdir()
    itens = [
        {"principal": "xyz"}, 7, {"principal": 5}, {"principal": "#FFF", "brilho": "a"},
        {"principal": "#00B2A9"},
    ]
    arquivo.write_text(json.dumps(itens))
    assert arm.historico() == [gerar_paleta("#00B2A9")]


def test_tema(arm):
    arm.salvar_tema("escuro")
    assert arm.tema() == "escuro"


def test_falha_na_troca_preserva_o_original(tmp_path, monkeypatch):
    alvo = tmp_path / "a.json"
    alvo.write_bytes(b"original")

    def falhar(*_):
        raise OSError("disco cheio")

    monkeypatch.setattr("aurea.storage.os.replace", falhar)
    with pytest.raises(OSError):
        escrever_atomico(alvo, b"novo")
    assert alvo.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [alvo]


def test_exportar_json(tmp_path):
    alvo = tmp_path / "p.json"
    exportar_json(gerar_paleta("#00B2A9"), alvo)
    dados = json.loads(alvo.read_text(encoding="utf-8"))
    assert [c["hex"] for c in dados["cores"]] == ["#00B2A9", "#F29F00", "#80CFCB", "#004541"]
    assert set(dados["cores"][0]) == {"nome", "hex", "rgb", "hsb"}

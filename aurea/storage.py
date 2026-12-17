"""Histórico e preferências em JSON. Recebe a pasta pronta; não importa Qt."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from aurea.palette import BRILHO_DESTAQUE, Ajustes, Paleta, gerar_paleta, para_dicionario

LIMITE_HISTORICO = 20
TEMAS = ("sistema", "claro", "escuro")


def escrever_atomico(destino: Path, dados: bytes) -> None:
    """Grava num arquivo temporário e troca: nunca deixa um arquivo pela metade."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    fd, temporario = tempfile.mkstemp(dir=destino.parent, prefix=f".{destino.name}.")
    try:
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(dados)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, destino)
    except BaseException:
        Path(temporario).unlink(missing_ok=True)
        raise


def _json_bytes(dados: Any) -> bytes:
    return (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def exportar_json(paleta: Paleta, destino: Path) -> None:
    escrever_atomico(destino, _json_bytes(para_dicionario(paleta)))


def _para_item(paleta: Paleta) -> dict[str, Any]:
    a = paleta.ajustes
    return {
        "principal": paleta.principal.hex,
        "direcao": a.direcao,
        "saturacao": a.saturacao,
        "brilho": a.brilho,
    }


def _de_item(item: Any) -> Paleta:
    return gerar_paleta(
        item["principal"],
        Ajustes(item.get("direcao", -1), item.get("saturacao"), item.get("brilho", BRILHO_DESTAQUE)),
    )


class Armazenamento:
    def __init__(self, pasta: Path) -> None:
        self._historico = pasta / "historico.json"
        self._preferencias = pasta / "preferencias.json"

    def _ler(self, caminho: Path, tipo: type) -> Any:
        """Lê o JSON. Se estiver corrompido, guarda como .bak e devolve vazio."""
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            if isinstance(dados, tipo):
                return dados
        except OSError:
            return tipo()  # ainda não existe ou não pode ser lido
        except ValueError:
            pass  # JSON ou UTF-8 inválido
        try:
            os.replace(caminho, caminho.with_name(caminho.name + ".bak"))
        except OSError:
            pass
        return tipo()

    def historico(self) -> list[Paleta]:
        """Paletas da mais recente para a mais antiga."""
        paletas: list[Paleta] = []
        for item in self._ler(self._historico, list):
            try:
                paletas.append(_de_item(item))
            except (AttributeError, KeyError, TypeError, ValueError):
                continue  # ignora só o item estragado
        return paletas[:LIMITE_HISTORICO]

    def adicionar(self, paleta: Paleta) -> list[Paleta]:
        """Põe a paleta no topo, sem duplicar, e devolve o histórico atualizado."""
        paletas = [paleta, *(p for p in self.historico() if p != paleta)][:LIMITE_HISTORICO]
        escrever_atomico(self._historico, _json_bytes([_para_item(p) for p in paletas]))
        return paletas

    def tema(self) -> str:
        tema = self._ler(self._preferencias, dict).get("tema")
        return tema if tema in TEMAS else "sistema"

    def salvar_tema(self, tema: str) -> None:
        escrever_atomico(self._preferencias, _json_bytes({"tema": tema}))

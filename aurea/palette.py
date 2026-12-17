"""Cálculo da paleta na proporção áurea. Não depende da interface."""

from __future__ import annotations

import colorsys
import math
import re
from dataclasses import dataclass
from enum import Enum
from itertools import combinations

ANGULO_AUREO = 137.5  # 360 - 360 / 1.618
FATOR_AUREO = 0.382  # 1 - 1 / 1.618

# Padrão estético, escolhido por dar um destaque vivo. NÃO vem da proporção áurea.
BRILHO_DESTAQUE = 95.0

LIMITE_NEUTRA = 15.0  # saturação (%) abaixo da qual a cor é quase neutra
LIMITE_PARECIDAS = 8  # diferença máxima por canal RGB

COR_INICIAL = "#00B2A9"

MENSAGEM_HEX_INVALIDO = "Use 3 ou 6 dígitos de 0 a 9 e A a F. Exemplo: #00B2A9"
AVISO_NEUTRA = (
    "Cor quase neutra: o destaque terá pouca cor. "
    "Aumente a saturação do destaque para avivá-lo."
)
AVISO_PARECIDAS = "Duas cores ficaram quase iguais."


def arred(x: float) -> int:
    """Arredonda meio para cima. round() arredondaria 0.5 para o par mais próximo."""
    return math.floor(x + 0.5)


# --- Entrada -----------------------------------------------------------------


class EstadoHex(Enum):
    VALIDO = "valido"
    INCOMPLETO = "incompleto"  # só tem dígitos válidos, mas não são 3 nem 6
    INVALIDO = "invalido"  # tem algum caractere que não é hexadecimal


def _digitos(texto: str) -> str:
    return texto.strip().removeprefix("#")


def estado_hex(texto: str) -> EstadoHex:
    digitos = _digitos(texto)
    if not re.fullmatch(r"[0-9a-fA-F]*", digitos):
        return EstadoHex.INVALIDO
    return EstadoHex.VALIDO if len(digitos) in (3, 6) else EstadoHex.INCOMPLETO


def normalizar_hex(texto: str) -> str:
    """Devolve #RRGGBB em maiúsculas ou levanta ValueError."""
    if estado_hex(texto) is not EstadoHex.VALIDO:
        raise ValueError(MENSAGEM_HEX_INVALIDO)
    digitos = _digitos(texto).upper()
    if len(digitos) == 3:
        digitos = "".join(d * 2 for d in digitos)
    return f"#{digitos}"


# --- Conversões --------------------------------------------------------------


def hex_para_rgb(hex_: str) -> tuple[int, int, int]:
    h = normalizar_hex(hex_)
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def hex_para_hsb(hex_: str) -> tuple[float, float, float]:
    """H em graus, S e B em %, sem arredondar."""
    r, g, b = hex_para_rgb(hex_)
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    return h * 360, s * 100, v * 100


def hsb_para_hex(h: float, s: float, b: float) -> str:
    canais = colorsys.hsv_to_rgb((h % 360) / 360, s / 100, b / 100)
    return "#" + "".join(f"{arred(c * 255):02X}" for c in canais)


# --- Paleta ------------------------------------------------------------------


@dataclass(frozen=True)
class Cor:
    nome: str
    hex: str

    @property
    def rgb(self) -> tuple[int, int, int]:
        return hex_para_rgb(self.hex)

    @property
    def hsb(self) -> tuple[float, float, float]:
        return hex_para_hsb(self.hex)

    @property
    def hsb_exibicao(self) -> tuple[int, int, int]:
        h, s, b = self.hsb
        return arred(h) % 360, arred(s), arred(b)


@dataclass(frozen=True)
class Ajustes:
    """Ajustes do destaque. saturacao=None usa a saturação exata da principal."""

    direcao: int = -1  # -1 gira -137.5°, +1 gira +137.5°
    saturacao: float | None = None
    brilho: float = BRILHO_DESTAQUE

    def __post_init__(self) -> None:
        if self.direcao not in (-1, 1):
            raise ValueError("direcao deve ser -1 ou 1")
        for valor in (self.saturacao, self.brilho):
            if valor is not None and not 0 <= valor <= 100:
                raise ValueError("saturacao e brilho devem estar entre 0 e 100")


@dataclass(frozen=True)
class Paleta:
    principal: Cor
    destaque: Cor
    clara: Cor
    contraste: Cor
    ajustes: Ajustes = Ajustes()

    @property
    def cores(self) -> tuple[Cor, Cor, Cor, Cor]:
        return self.principal, self.destaque, self.clara, self.contraste

    @property
    def saturacao_destaque(self) -> float:
        if self.ajustes.saturacao is not None:
            return self.ajustes.saturacao
        return self.principal.hsb[1]


def gerar_paleta(hex_: str, ajustes: Ajustes = Ajustes()) -> Paleta:
    principal = normalizar_hex(hex_)
    h, s, b = hex_para_hsb(principal)
    br = arred(b)
    s_destaque = s if ajustes.saturacao is None else ajustes.saturacao

    return Paleta(
        principal=Cor("Principal", principal),
        destaque=Cor(
            "Destaque",
            hsb_para_hex(h + ajustes.direcao * ANGULO_AUREO, s_destaque, ajustes.brilho),
        ),
        clara=Cor(
            "Clara",
            hsb_para_hex(h, s * FATOR_AUREO, arred(br + (100 - br) * FATOR_AUREO)),
        ),
        # Usa o brilho da cor principal, não o da clara.
        contraste=Cor("Contraste", hsb_para_hex(h, s, arred(br * FATOR_AUREO))),
        ajustes=ajustes,
    )


def avisos(paleta: Paleta) -> list[str]:
    mensagens: list[str] = []
    # Se a pessoa já avivou o destaque nos ajustes, o primeiro aviso perde o sentido.
    if paleta.principal.hsb[1] < LIMITE_NEUTRA and paleta.saturacao_destaque < LIMITE_NEUTRA:
        mensagens.append(AVISO_NEUTRA)
    if any(
        max(abs(x - y) for x, y in zip(a.rgb, b.rgb)) <= LIMITE_PARECIDAS
        for a, b in combinations(paleta.cores, 2)
    ):
        mensagens.append(AVISO_PARECIDAS)
    return mensagens


# --- Legibilidade (WCAG 2) ---------------------------------------------------


class Legibilidade(Enum):
    NORMAL = "Texto normal"
    GRANDE = "Só texto grande"
    EVITE = "Evite para texto"


def luminancia(hex_: str) -> float:
    r, g, b = (
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (canal / 255 for canal in hex_para_rgb(hex_))
    )
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def razao_contraste(a: str, b: str) -> float:
    clara, escura = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (clara + 0.05) / (escura + 0.05)


def truncar_2(x: float) -> float:
    """Trunca em 2 casas, para 4.499 nunca aparecer como 4.50."""
    return math.floor(x * 100 + 1e-9) / 100


def legibilidade(razao: float) -> Legibilidade:
    if razao >= 4.5:
        return Legibilidade.NORMAL
    return Legibilidade.GRANDE if razao >= 3 else Legibilidade.EVITE


def cor_do_texto(fundo: str) -> str:
    """Preto ou branco, o que tiver maior contraste com o fundo."""
    preto, branco = "#000000", "#FFFFFF"
    return preto if razao_contraste(fundo, preto) >= razao_contraste(fundo, branco) else branco


# --- Exportação em texto -----------------------------------------------------


def para_css(paleta: Paleta) -> str:
    linhas = [f"  --cor-{c.nome.lower()}: {c.hex};" for c in paleta.cores]
    return "\n".join([":root {", *linhas, "}"]) + "\n"


def para_dicionario(paleta: Paleta) -> dict[str, list[dict[str, object]]]:
    return {
        "cores": [
            {
                "nome": c.nome,
                "hex": c.hex,
                "rgb": list(c.rgb),
                "hsb": [arred(v * 100) / 100 for v in c.hsb],
            }
            for c in paleta.cores
        ]
    }

# Áurea

App desktop que recebe a cor de uma marca em HEX e gera 4 cores na proporção áurea:
principal, destaque, clara e contraste. Funciona offline.

![Tela do Áurea](captura.png)

## Instalar e abrir (Windows)

Precisa de Python 3.11 ou mais novo. Na pasta do projeto, no PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m aurea.main
```

No Linux e no macOS, troque `py` por `python3` e `.venv\Scripts\` por `.venv/bin/`.
No Linux, o Qt também precisa do pacote `libxcb-cursor0`.

## Usar

- Digite o HEX (com ou sem `#`, 3 ou 6 dígitos) ou clique em **Escolher cor**.
- Clique num bloco para copiar o HEX. Pelo teclado: Tab até o bloco e Enter ou Espaço.
- Ajuste a direção, a saturação e o brilho do destaque. **Restaurar** volta ao padrão.
- **Copiar CSS** copia as 4 cores como variáveis. **Salvar PNG** e **Salvar JSON** exportam.
- O histórico guarda as últimas 20 paletas confirmadas com Enter, escolhidas no seletor,
  copiadas ou exportadas.

## Testes

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

## Gerar o executável

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\pyinstaller --noconfirm aurea.spec
```

O app fica em `dist\Aurea\`. Distribua a pasta inteira e abra `Aurea.exe`. O PyInstaller gera
o executável do sistema em que roda: para ter o `.exe`, rode o comando no Windows.

Para medir o tamanho no Windows, em MB:

```powershell
(Get-ChildItem dist\Aurea -Recurse | Measure-Object Length -Sum).Sum / 1MB
```

## Como a paleta é calculada

H em graus, S e B em %. `Br` é o brilho da principal arredondado, e `arred(x) = floor(x + 0.5)`.

| Cor | H | S | B |
|---|---|---|---|
| Principal | H | S | B |
| Destaque | H − 137,5 | S | 95 |
| Clara | H | S × 0,382 | arred(Br + (100 − Br) × 0,382) |
| Contraste | H | S | arred(Br × 0,382) |

O brilho 95 do destaque é uma escolha estética, não vem da proporção áurea.

## Estrutura

- `aurea/palette.py`: cálculo, validação, contraste WCAG e CSS. Não depende do Qt.
- `aurea/storage.py`: histórico, preferências e JSON. Não depende do Qt.
- `aurea/ui/`: interface. As cores da interface ficam em `theme.py`.

Os dados ficam em `historico.json` e `preferencias.json`, em `%APPDATA%\Aurea` no Windows.

## Decisões onde a especificação deixava margem

- **HSB exibido e exportado:** calculado a partir do HEX final, para bater com o que outra
  ferramenta mostra ao colar aquele HEX.
- **Aviso de cor neutra:** some quando a saturação do destaque chega a 15%, porque o conselho
  já foi seguido.
- **3 dígitos enquanto se digita:** `#00B` já é uma cor válida, então a paleta muda nesse
  momento e de novo ao completar 6 dígitos.
- **Histórico abaixo de 944 px:** ao lado dele o conteúdo ficaria cortado. Abaixo dessa largura
  ele recolhe e, ao ser aberto, ocupa o lugar do conteúdo.
- **Paletas repetidas:** a mesma cor com ajustes diferentes conta como outra paleta.
- **Tema:** o botão abre três opções, para dar como voltar a seguir o sistema.
- **Histórico com um item estragado:** só esse item é ignorado. Se o arquivo inteiro for
  ilegível, ele vira `.bak`.

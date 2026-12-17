# Uso: pyinstaller --noconfirm aurea.spec
# Gera dist/Aurea/ (modo onedir, sem console).
import re

# Módulos da biblioteca padrão que o app não usa.
EXCLUIR = [
    "tkinter", "unittest", "pydoc", "sqlite3", "ssl", "_ssl", "_hashlib",
    "PySide6.QtNetwork", "PySide6.QtOpenGL", "PySide6.QtQml", "PySide6.QtQuick",
    "PySide6.QtSvg", "PySide6.QtPdf", "PySide6.QtDBus",
]

# Bibliotecas do Qt para recursos que o app não usa.
BIBLIOTECAS_FORA = re.compile(
    r"(opengl32sw|d3dcompiler|(lib)?Qt6(Network|OpenGL|Pdf|Qml|Quick|Svg|VirtualKeyboard)"
    r"|libgtk-3|libgdk-3)",
    re.IGNORECASE,
)
# Dos plugins, só a janela da plataforma. PNG já vem embutido no QtGui.
PLUGINS_DENTRO = re.compile(r"/plugins/(platforms/|xcbglintegrations/|wayland)")
TRADUCAO_DENTRO = "qtbase_pt_BR.qm"


def necessario(destino):
    caminho = destino.replace("\\", "/")
    if "/translations/" in caminho:
        return caminho.endswith(TRADUCAO_DENTRO)
    if "/plugins/" in caminho:
        return bool(PLUGINS_DENTRO.search(caminho))
    return not BIBLIOTECAS_FORA.match(caminho.rsplit("/", 1)[-1])


a = Analysis(["aurea/main.py"], pathex=["."], excludes=EXCLUIR)
a.binaries = [x for x in a.binaries if necessario(x[0])]
a.datas = [x for x in a.datas if necessario(x[0])]

exe = EXE(
    PYZ(a.pure), a.scripts, [],
    exclude_binaries=True,
    name="Aurea",
    icon="aurea.ico",
    console=False,
    upx=False,
)
COLLECT(exe, a.binaries, a.datas, name="Aurea", upx=False)

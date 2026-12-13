#!/usr/bin/python3
"""User-scoped installer. Preview by default; no sudo or package changes."""
import argparse
import os
import shutil
from pathlib import Path

APP_ID = "io.github.koresolucoes.Copilot"
FILES = ("app.py", "core.py")
MARKER = ".kore-copilot-managed"
MANAGED = "X-Kore-Copilot-Managed=true"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
ROOT = DATA / "kore-copilot"
DESKTOP = DATA / "applications" / (APP_ID + ".desktop")
SOURCE = Path(__file__).resolve().parent

def desktop_entry():
    path = str(ROOT / "app.py")
    if not ROOT.is_absolute() or any(c in path for c in '\n\r\t"\\$\x60%'):
        raise RuntimeError("XDG_DATA_HOME não suportado pelo instalador; use um caminho absoluto simples.")
    return (
        "[Desktop Entry]\nType=Application\nName=Kore Copilot\n"
        "Comment=Assistente local de engenharia e IA\n"
        f'Exec=/usr/bin/python3 "{path}"\n'
        "Icon=applications-development\nTerminal=false\n"
        f"Categories=Development;Utility;\nStartupNotify=true\n{MANAGED}\n"
    )

def check_ownership():
    if ROOT.is_symlink() or DESKTOP.is_symlink():
        raise RuntimeError("Destino simbólico inesperado; nenhuma alteração feita.")
    if ROOT.exists():
        marker = ROOT / MARKER
        if not marker.is_file() or marker.is_symlink() or marker.read_text() != APP_ID + "\n":
            raise RuntimeError("Pasta existente não gerenciada; nenhuma alteração feita.")
    for name in FILES:
        if (ROOT / name).is_symlink():
            raise RuntimeError("Arquivo simbólico inesperado.")
    if DESKTOP.exists() and MANAGED not in DESKTOP.read_text().splitlines():
        raise RuntimeError("Atalho existente não gerenciado; nenhuma alteração feita.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    entry = desktop_entry()
    check_ownership()
    if args.uninstall:
        if ROOT.exists():
            for name in (*FILES, MARKER):
                (ROOT / name).unlink(missing_ok=True)
            try:
                ROOT.rmdir()
            except OSError:
                print("Arquivos adicionais foram preservados em", ROOT)
        DESKTOP.unlink(missing_ok=True)
        print("Kore Copilot removido; pacotes e configurações do GNOME preservados.")
        return
    print("Arquivos:", ROOT, "\nAtalho:", DESKTOP)
    if not args.apply:
        print("Prévia: nenhuma mudança. Use --apply para instalar.")
        return
    for name in FILES:
        if not (SOURCE / name).is_file():
            raise RuntimeError("Arquivo de origem ausente: " + name)
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / MARKER).write_text(APP_ID + "\n")
    for name in FILES:
        shutil.copyfile(SOURCE / name, ROOT / name)
    DESKTOP.parent.mkdir(parents=True, exist_ok=True)
    DESKTOP.write_text(entry)
    print("Instalado. Procure Kore Copilot no menu de aplicativos.")

if __name__ == "__main__":
    main()

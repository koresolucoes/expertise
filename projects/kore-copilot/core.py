"""Kore Copilot: explicit, bounded local operations. Python standard library."""
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request

DIAGNOSTICS = (
    ("Fedora", ("cat", "/etc/fedora-release")),
    ("GNOME", ("gnome-shell", "--version")),
    ("CPU", ("lscpu",)),
    ("Memória", ("free", "-h")),
    ("Disco", ("df", "-h", "/")),
    ("ZRAM", ("zramctl",)),
    ("Inicialização", ("systemd-analyze",)),
)
MAX_RESPONSE = 2_000_000
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def run_fixed(argv, cwd=None):
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True,
                                text=True, errors="replace", timeout=12,
                                check=False)
        output = (result.stdout or result.stderr).strip()
        return (output or "Sem saída")[:16000] + (
            f"\n[código {result.returncode}]" if result.returncode else "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Indisponível: {exc}"

def diagnostics():
    sections = [f"## {name}\n{run_fixed(argv)}" for name, argv in DIAGNOSTICS]
    sections.append("## Ferramentas\n" + "\n".join(
        f"{name}: {'disponível' if shutil.which(name) else 'não encontrado'}"
        for name in ("git", "codex", "ollama", "ptyxis", "podman", "docker", "uv", "gh")))
    return "\n\n".join(sections)

def project_directory(path):
    if not path or not str(path).strip():
        raise ValueError("Selecione uma pasta de projeto primeiro.")
    directory = Path(path).expanduser().resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("O projeto deve ser uma pasta.")
    return directory

def git_status(path):
    directory = project_directory(path)
    return run_fixed(("git", "--no-optional-locks", "-c", "core.fsmonitor=false",
                      "status", "--short", "--branch"), cwd=directory)

def codex_command(path):
    directory = project_directory(path)
    ptyxis, codex = shutil.which("ptyxis"), shutil.which("codex")
    if not ptyxis or not codex:
        raise RuntimeError("Ptyxis e Codex precisam estar instalados e no PATH da sessão gráfica.")
    return [ptyxis, "--new-window", "--working-directory", str(directory),
            "--", codex, "--sandbox", "read-only", "--ask-for-approval", "on-request"]

def open_codex(path):
    argv = codex_command(path)
    subprocess.Popen(argv, cwd=project_directory(path), start_new_session=True)
    return "Codex iniciado em modo de leitura; confirme qualquer ampliação de permissões no terminal."

def ask_ollama(model, messages):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", model):
        raise ValueError("Nome de modelo inválido.")
    clean = []
    for item in messages[-12:]:
        if item["role"] not in ("user", "assistant"):
            raise ValueError("Papel de mensagem inválido.")
        clean.append({"role": item["role"], "content": str(item["content"])[:12000]})
    payload = {"model": model, "stream": False, "messages": [
        {"role": "system", "content": "Você é Kore Copilot, assistente de engenharia. "
         "Responda no idioma do usuário. Não alegue executar ações; sugira comandos "
         "para revisão humana. Não possui acesso a arquivos ou terminal nesta conversa."},
        *clean], "options": {"num_predict": 1024}}
    request = Request(OLLAMA_URL, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    # Loopback only: no proxy, no redirect, no external tool execution.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=120) as response:
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise RuntimeError("Resposta do modelo excedeu o limite.")
    answer = json.loads(raw)["message"]["content"]
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("O modelo não retornou texto.")
    return answer

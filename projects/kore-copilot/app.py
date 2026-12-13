#!/usr/bin/python3
"""Kore Copilot — GNOME desktop MVP."""
import sys
from threading import Thread
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk, GLib, Gio
from core import diagnostics, git_status, open_codex, ask_ollama

class Copilot(Adw.Application):
    def __init__(self):
        super().__init__(application_id="io.github.koresolucoes.Copilot")
        self.window = None
        self.project = None
        self.history = []
        self.busy = False
        self.actions = []

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title="Kore Copilot")
        self.window.set_default_size(860, 620)
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="Kore Copilot", subtitle="Fedora • Engenharia e IA"))
        toolbar.add_top_bar(header)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for side in ("top", "bottom", "start", "end"):
            getattr(box, "set_margin_" + side)(16)
        toolbar.set_content(box)
        self.window.set_content(toolbar)
        self.project_label = Gtk.Label(label="Nenhum projeto selecionado", xalign=0, wrap=True)
        box.append(self.project_label)
        controls = Gtk.Box(spacing=6, homogeneous=True)
        box.append(controls)
        for label, callback in (("Projeto", self.choose_project),
                                ("Diagnóstico", self.diagnose),
                                ("Git status", self.inspect_git),
                                ("Abrir Codex", self.launch_codex)):
            button = Gtk.Button(label=label)
            button.connect("clicked", callback)
            controls.append(button)
            self.actions.append(button)
        self.status = Gtk.Label(label="Pronto • nenhuma ação automática", xalign=0, wrap=True)
        self.status.add_css_class("dim-label")
        box.append(self.status)
        scroller = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
        self.output = Gtk.TextView(editable=False, cursor_visible=False,
                                   wrap_mode=Gtk.WrapMode.WORD_CHAR,
                                   top_margin=12, bottom_margin=12,
                                   left_margin=12, right_margin=12)
        scroller.set_child(self.output)
        box.append(scroller)
        self.append("Kore Copilot", "Converse com seu modelo local ou selecione um projeto para consultar o Git e abrir o Codex. Diagnósticos não são enviados ao modelo automaticamente.")
        model_row = Gtk.Box(spacing=8)
        model_row.append(Gtk.Label(label="Ollama local:"))
        self.model = Gtk.Entry(text="qwen3:1.7b", hexpand=True)
        model_row.append(self.model)
        clear = Gtk.Button(label="Nova conversa")
        clear.connect("clicked", self.clear)
        model_row.append(clear)
        self.actions.append(clear)
        box.append(model_row)
        prompt_row = Gtk.Box(spacing=8)
        self.prompt = Gtk.Entry(placeholder_text="Pergunte ao assistente local…", hexpand=True)
        self.prompt.connect("activate", self.send)
        prompt_row.append(self.prompt)
        send = Gtk.Button(label="Enviar")
        send.add_css_class("suggested-action")
        send.connect("clicked", self.send)
        prompt_row.append(send)
        self.actions.append(send)
        box.append(prompt_row)
        self.window.present()

    def append(self, heading, text):
        buffer = self.output.get_buffer()
        buffer.insert(buffer.get_end_iter(), f"{heading}\n{text}\n\n")
        mark = buffer.create_mark(None, buffer.get_end_iter(), False)
        self.output.scroll_mark_onscreen(mark)
        buffer.delete_mark(mark)

    def clear(self, *_):
        self.history.clear()
        self.output.get_buffer().set_text("")
        self.append("Kore Copilot", "Nova conversa. Nenhum histórico anterior será enviado.")

    def choose_project(self, *_):
        dialog = Gtk.FileDialog(title="Selecionar projeto")
        dialog.select_folder(self.window, None, self.project_chosen)

    def project_chosen(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
            path = folder.get_path()
            if not path:
                raise ValueError("Escolha uma pasta local.")
            self.project = path
            self.project_label.set_label("Projeto: " + path)
        except GLib.Error:
            pass
        except ValueError as exc:
            self.status.set_label(str(exc))

    def work(self, title, operation, complete=None):
        if self.busy:
            return
        self.busy = True
        for button in self.actions:
            button.set_sensitive(False)
        self.status.set_label(title + "…")
        def worker():
            try:
                result = operation()
                GLib.idle_add(self.finished, title, result, True, complete)
            except Exception as exc:
                GLib.idle_add(self.finished, title, str(exc), False, None)
        Thread(target=worker, daemon=True).start()

    def finished(self, title, result, success, complete):
        self.busy = False
        for button in self.actions:
            button.set_sensitive(True)
        self.status.set_label("Concluído" if success else "Falha • confira os detalhes")
        if complete and success:
            complete(result)
        self.append(title if success else "Erro: " + title, result)
        return GLib.SOURCE_REMOVE

    def diagnose(self, *_):
        self.work("Diagnóstico local", diagnostics)

    def inspect_git(self, *_):
        path = self.project
        self.work("Git status", lambda: git_status(path))

    def launch_codex(self, *_):
        path = self.project
        self.work("Codex", lambda: open_codex(path))

    def send(self, *_):
        if self.busy:
            return
        prompt = self.prompt.get_text().strip()
        if not prompt:
            return
        if len(prompt) > 12000:
            self.status.set_label("Mensagem muito longa (limite: 12 mil caracteres).")
            return
        model = self.model.get_text().strip()
        self.prompt.set_text("")
        self.append("Você", prompt)
        messages = (self.history + [{"role": "user", "content": prompt}])[-12:]
        def save(answer):
            self.history = (messages + [{"role": "assistant", "content": answer}])[-12:]
        self.work("Kore Copilot • Ollama", lambda: ask_ollama(model, messages), save)

if __name__ == "__main__":
    sys.exit(Copilot().run(sys.argv))

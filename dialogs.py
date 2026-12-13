"""
dialogs.py
----------
Jendela popup bergaya Atelier Veil (pengganti messagebox bawaan Windows).

  show_info(parent, judul, pesan, open_path=None)  -> popup informasi
  show_warning(parent, judul, pesan)               -> popup peringatan
  ask_yes_no(parent, judul, pesan, yes, no)        -> True / False
"""

import os
import subprocess
import sys
import tkinter as tk

from theme import (BG, BORDER, BROWN, GREEN, GREEN_DARK, MAROON, WHITE,
                   FlatButton, sans, serif)


# Membuka folder tempat file disimpan (dipakai tombol "Buka folder"). Caranya
# berbeda untuk tiap sistem operasi, jadi dicek dengan if-elif-else.
def open_folder(path):
    """Buka folder tempat file berada (Windows / macOS / Linux)."""
    folder = os.path.dirname(path) if os.path.isfile(path) else path
    try:
        if sys.platform.startswith("win"):
            os.startfile(folder)                       # noqa
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])
    except OSError:
        pass


# CLASS Dialog = jendela popup buatan sendiri. Mewarisi tk.Toplevel
# (inheritance) sehingga berupa jendela terpisah di atas jendela utama.
class Dialog(tk.Toplevel):
    # Parameter: judul, isi pesan, daftar tombol [(teks, nilai, gaya)], dan
    # jenis ikon (check / warn / ask).
    def __init__(self, parent, title, message, buttons, icon="check"):
        super().__init__(parent)
        self.parent = parent
        self.result = None
        self.title("Atelier Veil")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)

        body = tk.Frame(self, bg=BG)
        body.pack(padx=34, pady=(26, 8))
        badge = tk.Canvas(body, width=54, height=54, bg=BG, highlightthickness=0)
        badge.pack()
        colour = MAROON if icon == "warn" else GREEN
        badge.create_oval(2, 2, 52, 52, fill=colour, outline=colour)
        if icon == "check":
            badge.create_line(15, 28, 24, 37, 40, 18, fill=WHITE, width=5,
                              capstyle="round", joinstyle="round")
        else:
            badge.create_text(27, 28, text="!" if icon == "warn" else "?",
                              fill=WHITE, font=serif(24, "bold"))
        tk.Label(body, text=title, bg=BG, fg=GREEN_DARK,
                 font=serif(17, "bold")).pack(pady=(10, 4))
        tk.Label(body, text=message, bg=BG, fg=BROWN, font=sans(11),
                 wraplength=340, justify="center").pack()

        row = tk.Frame(self, bg=BG)
        row.pack(pady=(14, 24))
        for label, value, style in buttons:            # tombol-tombol
            FlatButton(row, label, style=style, size=11, padx=20, pady=6,
                       command=lambda v=value: self.close(v)
                       ).pack(side="left", padx=6)

        self.protocol("WM_DELETE_WINDOW", lambda: self.close(None))
        self.bind("<Escape>", lambda e: self.close(None))
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 2
        self.geometry(f"+{max(0, x)}+{max(0, y)}")

    # Simpan pilihan pengguna lalu tutup popup.
    def close(self, value):
        self.result = value
        self.destroy()

    # run: menampilkan popup dan MENUNGGU. grab_set membuat jendela utama tidak
    # bisa diklik, wait_window menahan program sampai popup ditutup, lalu
    # hasilnya dikembalikan.
    def run(self):
        """Tampilkan dan tunggu sampai ditutup, lalu kembalikan hasilnya."""
        self.grab_set()
        self.focus_set()
        self.wait_window(self)
        return self.result


# show_info: popup informasi. Jika open_path diberikan, muncul tombol "Buka
# folder" untuk membuka lokasi file.
def show_info(parent, title, message, open_path=None):
    buttons = [("OK", "ok", "primary")]
    if open_path:
        buttons = [("Buka folder", "open", "primary"),
                   ("Tutup", "ok", "outline")]
    result = Dialog(parent, title, message, buttons, icon="check").run()
    if result == "open":
        open_folder(open_path)


# show_warning: popup peringatan (ikon tanda seru) dengan satu tombol OK.
def show_warning(parent, title, message):
    Dialog(parent, title, message, [("OK", "ok", "primary")], icon="warn").run()


# ask_yes_no: popup konfirmasi. Mengembalikan True jika pengguna memilih tombol
# "Ya", selain itu False.
def ask_yes_no(parent, title, message, yes="Ya", no="Batal"):
    return Dialog(parent, title, message,
                  [(yes, True, "primary"), (no, False, "outline")],
                  icon="ask").run() is True

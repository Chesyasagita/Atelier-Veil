"""
theme.py
--------
Palet warna (diambil dari desain Canva), pemilihan font, loader gambar,
dan widget kustom yang dipakai ulang di banyak halaman:
FlatButton, ColorDot, QtyBox, PasswordField, ScrollFrame.
"""

import os
import sys
import tkinter as tk
from tkinter import font as tkfont

# BASE_DIR = folder tempat program berada; ASSET_DIR = folder gambar (assets/).
# Dengan path relatif seperti ini program bisa dijalankan dari komputer mana
# pun.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")

# Konstanta warna (kode hex) dari desain Canva. Ditulis sekali di sini lalu
# dipakai di semua halaman, jadi mengganti warna cukup di satu tempat.
#Warna
BG = "#FCF9F5"        # krem latar halaman
WHITE = "#FFFFFF"
BEIGE = "#F3EFEA"     # hero / chip
GREEN = "#4B5D43"     # tombol utama
GREEN_DARK = "#2E4134"  # judul
BROWN = "#785549"     # teks isi
LABEL = "#624022"     # label (Available Colors dll)
BORDER = "#D9C7B5"
MAROON = "#3B1A22"    # tombol "Place order"
PANEL = "#E4D8C9"     # kotak ringkasan pesanan
ERROR = "#B0413E"

# Font cadangan. Akan diganti oleh init_fonts() jika ada font yang lebih mirip
# desain.
SERIF = "Georgia"
SANS = "Helvetica"


# Memilih font terbaik yang ADA di komputer pengguna: periksa daftar font
# berurutan (perulangan for), pakai yang pertama ditemukan lalu berhenti
# (break).
def init_fonts():
    """Pilih font terbaik yang tersedia di komputer pengguna (dipanggil sekali)."""
    global SERIF, SANS
    available = set(tkfont.families())
    for name in ("Libre Baskerville", "Georgia", "Baskerville",
                 "Times New Roman", "DejaVu Serif"):
        if name in available:
            SERIF = name
            break
    for name in ("Josefin Sans", "Segoe UI", "Helvetica Neue", "Arial",
                 "DejaVu Sans"):
        if name in available:
            SANS = name
            break


# serif() dan sans() membuat tuple font (nama, ukuran, gaya) untuk parameter
# font= pada widget.
def serif(size=12, style="normal"):
    return (SERIF, size, style)


def sans(size=10, style="normal"):
    return (SANS, size, style)


#Gambar
# Cache (penyimpanan sementara) gambar. Jika gambar yang sama dipanggil lagi,
# tidak dibaca ulang dari file, dan objek gambar tetap hidup di memori (kalau
# tidak, Tkinter akan menghapusnya dan gambar hilang).
_image_cache = {}     # PhotoImage harus disimpan, kalau tidak akan hilang


# Memuat gambar PNG dari folder assets. Langkah: cek cache -> jika belum ada,
# baca file -> (opsional) perkecil -> simpan ke cache -> kembalikan.
def load_image(rel_path, target_width=None):
    """Muat PNG dari folder assets. Jika target_width diberi, gambar
    diperkecil (subsample) mendekati lebar tersebut."""
    key = (rel_path, target_width)
    if key not in _image_cache:
        full = os.path.join(ASSET_DIR, *rel_path.split("/"))
        try:
            img = tk.PhotoImage(file=full)
            if target_width:
                factor = max(1, img.width() // target_width)
                img = img.subsample(factor, factor)
        except tk.TclError:
            img = tk.PhotoImage(width=10, height=10)   # gambar kosong (cadangan)
        _image_cache[key] = img
    return _image_cache[key]


# ---- WIDGET BUATAN SENDIRI (custom) yang dipakai ulang di banyak halaman ----
#Widget kustom 
# CLASS FlatButton = tombol buatan sendiri yang dibuat dari Label (mewarisi
# tk.Label). Memakai Label agar warnanya tampil sama di Windows, macOS, dan
# Linux.
class FlatButton(tk.Label):
    """Tombol datar berbasis Label (warna tampil sama di Windows/macOS/Linux)."""

    # Daftar gaya tombol (dictionary): warna latar, warna teks, warna saat
    # kursor di atas (hover), dan warna garis tepi.
    STYLES = {
        "primary":  dict(bg=GREEN, fg=WHITE, hover="#3C4C36", border=GREEN),
        "outline":  dict(bg=WHITE, fg=BROWN, hover=BEIGE, border=BORDER),
        "chip":     dict(bg=BEIGE, fg=GREEN_DARK, hover="#E8E2DA", border=BEIGE),
        "chip_on":  dict(bg=GREEN, fg=WHITE, hover=GREEN, border=GREEN),
        "dark":     dict(bg=MAROON, fg=WHITE, hover="#552832", border=MAROON),
        "link":     dict(bg=None, fg=LABEL, hover=None, border=None),
    }

    def __init__(self, parent, text, command=None, style="primary",
                 size=11, padx=20, pady=8, bg=None, **kw):
        self.command = command
        self.style_name = style
        st = self.STYLES[style]
        base_bg = st["bg"] or bg or parent.cget("bg")
        bold = "bold" if style == "link" else "normal"
        super().__init__(parent, text=text, bg=base_bg, fg=st["fg"],
                         font=serif(size, bold), padx=padx, pady=pady,
                         cursor="hand2", bd=0,
                         highlightthickness=2 if st["border"] else 0,
                         highlightbackground=st["border"] or base_bg,
                         highlightcolor=st["border"] or base_bg, **kw)
        self._base_bg = base_bg
        self.bind("<Button-1>", self._click)
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))

    # Mengubah warna saat kursor berada di atas tombol atau meninggalkannya.
    def _hover(self, on):
        hover = self.STYLES[self.style_name]["hover"]
        if hover:
            self.configure(bg=hover if on else self._base_bg)
        elif self.style_name == "link":
            self.configure(fg=GREEN if on else LABEL)

    def _click(self, _event):
        if self.command:
            self.command()

    # Mengganti gaya tombol saat program berjalan.
    def set_style(self, style):
        """Ganti gaya (dipakai untuk chip kategori aktif/nonaktif)."""
        self.style_name = style
        st = self.STYLES[style]
        self._base_bg = st["bg"]
        self.configure(bg=st["bg"], fg=st["fg"],
                       highlightbackground=st["border"],
                       highlightcolor=st["border"])


# CLASS ColorDot = lingkaran warna (swatch) yang digambar di Canvas. Ada cincin
# tipis yang disembunyikan dan baru ditampilkan jika warna itu dipilih.
class ColorDot(tk.Canvas):
    """Lingkaran warna (swatch) yang bisa dipilih."""

    def __init__(self, parent, color, size=22, command=None, bg=BG,
                 ring=GREEN_DARK):
        pad = 4
        super().__init__(parent, width=size + pad * 2, height=size + pad * 2,
                         bg=bg, highlightthickness=0,
                         cursor="hand2" if command else "")
        self.create_oval(pad, pad, size + pad, size + pad, fill=color,
                         outline="#D9D2C8")
        self._ring = self.create_oval(1, 1, size + pad * 2 - 1,
                                      size + pad * 2 - 1, outline=ring,
                                      width=2, state="hidden")
        if command:
            self.bind("<Button-1>", lambda e: command())

    # select(True) menampilkan cincin = warna ini sedang dipilih; select(False)
    # menyembunyikannya.
    def select(self, flag):
        self.itemconfigure(self._ring, state="normal" if flag else "hidden")


# CLASS QtyBox = pengatur jumlah [ - 1 + ].
class QtyBox(tk.Frame):
    """Pengatur jumlah:  [ -  |  1  |  + ]"""

    def __init__(self, parent, command=None, value=1, bg=BG, fg=LABEL,
                 minimum=1, maximum=20):
        super().__init__(parent, bg=bg, highlightthickness=2,
                         highlightbackground=BORDER)
        self.value = value
        self.command = command
        self.minimum, self.maximum = minimum, maximum
        minus = tk.Label(self, text="−", bg=bg, fg=fg, font=serif(14, "bold"),
                         width=3, cursor="hand2")
        self.label = tk.Label(self, text=str(value), bg=bg, fg=fg,
                              font=serif(13, "bold"), width=4)
        plus = tk.Label(self, text="+", bg=bg, fg=fg, font=serif(14, "bold"),
                        width=3, cursor="hand2")
        minus.pack(side="left")
        self.label.pack(side="left")
        plus.pack(side="left")
        minus.bind("<Button-1>", lambda e: self.change(-1))
        plus.bind("<Button-1>", lambda e: self.change(+1))

    # Ubah jumlah sebesar step (+1 / -1) hanya jika masih dalam batas minimum-
    # maksimum (if). Lalu perbarui angka di layar dan panggil command agar
    # halaman tahu jumlahnya berubah.
    def change(self, step):
        new = self.value + step
        if self.minimum <= new <= self.maximum:
            self.value = new
            self.label.configure(text=str(new))
            if self.command:
                self.command(new)


# Pabrik kolom input teks bergaya desain; dipakai di form login, register, dan
# checkout.
def make_entry(parent, width=34, show=None):
    """Kolom input bergaya desain (garis tepi tipis)."""
    return tk.Entry(parent, width=width, show=show, font=sans(11),
                    relief="flat", bg=WHITE, fg=GREEN_DARK,
                    insertbackground=GREEN_DARK, highlightthickness=1,
                    highlightbackground=BORDER, highlightcolor=GREEN)


# CLASS PasswordField = kolom password + tombol Show/Hide. Parameter show="•"
# menyamarkan huruf yang diketik.
class PasswordField(tk.Frame):
    """Input password dengan tombol 'Show' / 'Hide'."""

    def __init__(self, parent, width=30):
        super().__init__(parent, bg=WHITE, highlightthickness=1,
                         highlightbackground=BORDER, highlightcolor=GREEN)
        self.entry = tk.Entry(self, width=width, show="•", font=sans(11),
                              relief="flat", bg=WHITE, fg=GREEN_DARK,
                              insertbackground=GREEN_DARK)
        self.entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(6, 0))
        self.toggle = tk.Label(self, text="Show", bg=WHITE, fg=BROWN,
                               font=sans(9, "bold"), cursor="hand2", padx=8)
        self.toggle.pack(side="right")
        self.toggle.bind("<Button-1>", lambda e: self._toggle())
        self._hidden = True

    # Membalik status tersembunyi/terlihat, lalu mengubah tampilan teks dan
    # label tombol.
    def _toggle(self):
        self._hidden = not self._hidden
        self.entry.configure(show="•" if self._hidden else "")
        self.toggle.configure(text="Show" if self._hidden else "Hide")

    def get(self):
        return self.entry.get()

    # Mengosongkan kolom password.
    def clear(self):
        self.entry.delete(0, "end")


# CLASS ScrollFrame = area yang bisa di-scroll (Canvas + Scrollbar). Semua isi
# halaman ditaruh di self.inner. Roda mouse dipasang SEKALI saja untuk semua
# halaman (lihat _wheel_bound).
class ScrollFrame(tk.Frame):
    """Frame yang bisa di-scroll dengan mouse wheel. Isi ditaruh di .inner"""

    # Atribut milik class (dibagi oleh semua objek): daftar semua ScrollFrame
    # yang ada.
    _instances = []
    _wheel_bound = False

    def __init__(self, parent, bg=BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.vbar = tk.Scrollbar(self, orient="vertical",
                                 command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.vbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner,
                                              anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(
            self._win, width=e.width))
        ScrollFrame._instances.append(self)
        if not ScrollFrame._wheel_bound:          # pasang sekali saja
            for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.bind_all(seq, ScrollFrame._on_wheel, add="+")
            ScrollFrame._wheel_bound = True

    # Menangani putaran roda mouse: cari ScrollFrame yang sedang tampil lalu
    # geser. Windows/macOS memakai event.delta, Linux memakai tombol 4/5.
    @staticmethod
    def _on_wheel(event):
        for sf in ScrollFrame._instances:
            if sf.winfo_ismapped():
                if sf.inner.winfo_height() <= sf.canvas.winfo_height():
                    return
                if getattr(event, "num", 0) == 4:
                    step = -1
                elif getattr(event, "num", 0) == 5:
                    step = 1
                elif sys.platform == "darwin":
                    step = -1 if event.delta > 0 else 1
                else:
                    step = -1 if event.delta > 0 else 1
                sf.canvas.yview_scroll(step * 2, "units")
                return

    # Kembali ke posisi paling atas (dipanggil setiap halaman dibuka).
    def scroll_top(self):
        self.canvas.yview_moveto(0)


# Menghapus semua widget anak agar daftar bisa digambar ulang dari awal
# (perulangan for + destroy).
def clear_children(widget):
    """Hapus semua widget anak (dipakai sebelum menggambar ulang daftar)."""
    for child in widget.winfo_children():
        child.destroy()


# Menghitung titik-titik sudut persegi bersudut membulat; dipakai bersama
# smooth=True pada create_polygon.
def rounded_points(x1, y1, x2, y2, r):
    """Titik-titik persegi bersudut membulat (dipakai dengan smooth=True)."""
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


# CLASS PillButton = tombol berbentuk kapsul yang bisa "terpilih" (berwarna
# hijau). Dipakai untuk kategori Shop serta pilihan Occasion dan Mood.
class PillButton(tk.Canvas):
    """Tombol berbentuk kapsul (pill) yang bisa 'terpilih', sesuai desain."""

    def __init__(self, parent, text, command=None, bg=BG, size=12, padx=22,
                 height=42, fill=WHITE, border="#E3D5C4", fg=BROWN,
                 selected=False):
        self.text, self.size, self.height = text, size, height
        self.fill, self.border, self.fg = fill, border, fg
        self.command = command
        self.selected = selected
        font_obj = tkfont.Font(font=serif(size, "bold"))
        self.width = font_obj.measure(text) + padx * 2
        super().__init__(parent, width=self.width, height=height, bg=bg,
                         highlightthickness=0, cursor="hand2")
        self.bind("<Button-1>", lambda e: self.command and self.command())
        self._paint()

    # Menggambar ulang kapsul: hijau jika terpilih, selain itu memakai warna
    # normal.
    def _paint(self):
        self.delete("all")
        on = self.selected
        self.create_polygon(
            rounded_points(2, 2, self.width - 2, self.height - 2,
                           self.height // 2 - 2),
            smooth=True, fill=GREEN if on else self.fill,
            outline=GREEN if on else self.border, width=3)
        self.create_text(self.width / 2, self.height / 2, text=self.text,
                         fill=WHITE if on else self.fg, font=serif(self.size, "bold"))

    def set_selected(self, flag):
        self.selected = flag
        self._paint()


# CLASS PosterCarousel = banner poster di Home. Poster berganti otomatis setiap
# beberapa detik DAN bisa digeser (drag) dengan mouse.
class PosterCarousel(tk.Canvas):
    """Banner poster yang bisa DIGESER dengan mouse (drag kiri/kanan) dan juga
    berganti otomatis. Poster bergeser mulus (animasi) saat dilepas."""

    # Ukuran banner; THRESHOLD = jarak geser minimum agar poster berpindah.
    WIDTH, HEIGHT = 560, 309
    THRESHOLD = 70            # jarak geser minimum (px) agar pindah poster

    def __init__(self, parent, image_paths, bg=BEIGE, delay=4000):
        super().__init__(parent, width=self.WIDTH, height=self.HEIGHT, bg=bg,
                         highlightthickness=0, cursor="hand2")
        self.paths = image_paths
        self.delay = delay
        self.index = 0
        self.offset = 0.0         # posisi poster aktif (0 = pas di tengah)
        self.target = 0.0
        self.dragging = False
        self.start_x = 0
        self.anim_job = None
        self.timer_job = None
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    #menggambar poster aktif + tetangganya
    def _image(self, i):
        return load_image(self.paths[i % len(self.paths)])

    # Menggambar poster aktif dan poster tetangganya yang ikut masuk saat
    # sedang digeser.
    def _draw(self):
        self.delete("all")
        self.create_image(self.offset, 0, anchor="nw", image=self._image(self.index))
        if self.offset < 0:       # poster berikutnya masuk dari kanan
            self.create_image(self.offset + self.WIDTH, 0, anchor="nw",
                              image=self._image(self.index + 1))
        elif self.offset > 0:     # poster sebelumnya masuk dari kiri
            self.create_image(self.offset - self.WIDTH, 0, anchor="nw",
                              image=self._image(self.index - 1))

    #interaksi mouse
    # Mulai menyeret: hentikan animasi dan timer, catat posisi awal.
    def _press(self, event):
        self._cancel_anim()
        self._cancel_timer()
        self.dragging = True
        self.start_x = event.x - self.offset

    # Saat diseret: poster mengikuti mouse (dibatasi satu lebar poster) lalu
    # digambar ulang.
    def _drag(self, event):
        if self.dragging:
            self.offset = max(-self.WIDTH, min(self.WIDTH, event.x - self.start_x))
            self._draw()

    # Saat dilepas: jika geseran melewati ambang -> pindah ke poster
    # berikut/sebelumnya (if-elif-else), jika tidak -> kembali ke tengah.
    def _release(self, event):
        if not self.dragging:
            return
        self.dragging = False
        if self.offset <= -self.THRESHOLD:
            self.slide(+1)
        elif self.offset >= self.THRESHOLD:
            self.slide(-1)
        else:
            self._animate_to(0)

    #animasi
    # slide(+1) = poster berikutnya, slide(-1) = poster sebelumnya (dengan
    # animasi).
    def slide(self, direction):
        """direction +1 = poster berikutnya, -1 = sebelumnya."""
        self._cancel_anim()
        self._animate_to(-self.WIDTH if direction > 0 else self.WIDTH)

    def _animate_to(self, target):
        self.target = target
        self._step()

    # Satu langkah animasi: geser sebagian jarak ke tujuan, lalu jadwalkan
    # langkah berikutnya 16 milidetik lagi (sekitar 60 gambar per detik)
    # memakai after(). Jika sudah dekat tujuan: selesai, ganti nomor poster,
    # lalu jadwalkan pergantian otomatis berikutnya.
    def _step(self):
        distance = self.target - self.offset
        if abs(distance) <= 3:                    # sampai tujuan
            self.offset = self.target
            if self.target != 0:                  # poster berpindah
                self.index = (self.index + (1 if self.target < 0 else -1)) % len(self.paths)
                self.offset = 0
            self._draw()
            self.anim_job = None
            self._schedule()
            return
        step = distance * 0.28
        step = step if abs(step) >= 4 else (4 if distance > 0 else -4)
        self.offset += step
        self._draw()
        self.anim_job = self.after(16, self._step)

    #pergantian otomatis
    # Memulai pergantian otomatis (dipanggil oleh HomePage.on_show).
    def start(self):
        if self.timer_job is None and self.anim_job is None and not self.dragging:
            self._schedule()

    # Menjadwalkan _auto() dijalankan setelah "delay" milidetik memakai
    # after().
    def _schedule(self):
        self._cancel_timer()
        self.timer_job = self.after(self.delay, self._auto)

    # Pergantian otomatis; berhenti jika halaman Home sedang tidak tampil
    # (winfo_ismapped).
    def _auto(self):
        self.timer_job = None
        if not self.winfo_ismapped():             # halaman tidak tampil -> berhenti
            return
        self.slide(+1)

    def _cancel_anim(self):
        if self.anim_job is not None:
            self.after_cancel(self.anim_job)
            self.anim_job = None

    def _cancel_timer(self):
        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None

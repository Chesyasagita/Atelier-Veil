"""
pages.py
--------
Satu class untuk setiap halaman pada desain Canva:

  LoginPage, RegisterPage   -> slide 1-2
  HomePage                  -> slide 3
  ShopPage                  -> slide 4-12  (filter kategori + harga)
  DetailPage                -> slide 13-48 (pilih warna, jumlah, cart)
  FindVeilPage              -> slide 52-53 (Find Your Veil, rekomendasi)
  CheckoutPage              -> slide 54
  ConfirmPage               -> slide 55
  + CartPage, OrdersPage (My Orders)

Semua halaman mewarisi BasePage (konsep inheritance).
"""

import os
import re
import tkinter as tk

from dialogs import show_info, show_warning
from models import CartItem, Order, is_valid_email, rupiah
from recommender import Recommender
from theme import (BG, BEIGE, BORDER, BROWN, ERROR, GREEN, GREEN_DARK, LABEL,
                   MAROON, PANEL, WHITE, ColorDot, FlatButton, PasswordField,
                   PillButton, PosterCarousel, QtyBox, ScrollFrame, clear_children,
                   load_image, rounded_points,
                   make_entry, sans, serif)


# CLASS BasePage = induk semua halaman (INHERITANCE / pewarisan). Halaman lain
# mewarisi sifat ini lalu menimpa (override) build() dan on_show() sesuai
# kebutuhan masing-masing.
class BasePage(tk.Frame):
    """Kerangka dasar semua halaman."""

    # Tiga atribut pengaturan: needs_login (perlu login?), show_nav (tampilkan
    # navbar?), nav_key (menu mana yang diberi garis bawah). Halaman turunan
    # tinggal mengganti nilainya.
    needs_login = True      # halaman ini hanya boleh dibuka setelah login
    show_nav = True         # tampilkan navigasi atas?
    nav_key = None          # menu mana yang diberi garis bawah

    # Constructor: simpan referensi "app" (program utama) supaya halaman bisa
    # memakai data bersama (user, cart, store), lalu panggil build() untuk
    # membuat tampilan.
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self.build()

    # build(): dijalankan SEKALI saat program mulai; membuat widget yang tidak
    # berubah.
    def build(self):
        """Dipanggil sekali: membuat widget statis."""

    # on_show(): dijalankan SETIAP halaman dibuka; menyegarkan isi halaman.
    def on_show(self, **kwargs):
        """Dipanggil setiap halaman ditampilkan: menyegarkan isi."""


# ======================================================================
#  LOGIN & REGISTER  (slide 1-2)
# ======================================================================
# CLASS AuthBase = kerangka bersama halaman Login dan Register (panel gambar di
# kanan + form di kiri) supaya kode tidak ditulis dua kali.
class AuthBase(BasePage):
    # Login dan Register boleh dibuka tanpa login, dan tidak menampilkan
    # navbar.
    needs_login = False
    show_nav = False

    def build(self):
        right = tk.Frame(self, bg=GREEN_DARK, width=600)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        tk.Label(right, image=load_image("ui/auth.png"), bd=0,
                 bg=GREEN_DARK).pack(side="top")
        caption = tk.Frame(right, bg=GREEN_DARK)
        caption.pack(fill="both", expand=True, padx=28)
        tk.Label(caption, text="A veil, uniquely yours.", bg=GREEN_DARK,
                 fg=WHITE, font=serif(20, "italic")).pack(anchor="w", pady=(26, 2))
        tk.Label(caption, text="An expression of you in every fold",
                 bg=GREEN_DARK, fg="#DDE3D8", font=sans(11)).pack(anchor="w")

        left = tk.Frame(self, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        form = tk.Frame(left, bg=BG)
        # Form diletakkan tepat di tengah panel kiri.
        form.place(relx=0.5, rely=0.5, anchor="center")
        self.build_form(form)

    # --- potongan yang dipakai bersama -------------------------------
    # Tiga fungsi bantu pembuat komponen form: label, kolom input teks, dan
    # kolom password.
    def label(self, parent, text):
        tk.Label(parent, text=text, bg=BG, fg=GREEN_DARK,
                 font=sans(10, "bold")).pack(anchor="w", pady=(10, 2))

    def add_entry(self, parent, placeholder_label):
        self.label(parent, placeholder_label)
        entry = make_entry(parent, width=38)
        entry.pack(fill="x", ipady=6)
        return entry

    def add_password(self, parent, label):
        self.label(parent, label)
        field = PasswordField(parent, width=34)
        field.pack(fill="x")
        return field

    # Label kosong untuk menampilkan pesan error validasi (berwarna merah).
    def add_message(self, parent):
        self.msg = tk.Label(parent, text="", bg=BG, fg=ERROR, font=sans(9),
                            wraplength=330, justify="left")
        self.msg.pack(anchor="w", pady=(8, 0))

    def set_error(self, text):
        self.msg.configure(text=text)


# CLASS RegisterPage = halaman daftar akun baru (slide 2 desain).
class RegisterPage(AuthBase):
    def build_form(self, form):
        tk.Label(form, text="Create Your Own\nSignature", bg=BG, fg=GREEN_DARK,
                 font=serif(24, "bold"), justify="left").pack(anchor="w")
        tk.Label(form, text="Your vision, beautifully woven into every detail",
                 bg=BG, fg=BROWN, font=sans(10)).pack(anchor="w", pady=(4, 0))
        self.f_name = self.add_entry(form, "Full name")
        self.f_email = self.add_entry(form, "Email address")
        self.f_pass = self.add_password(form, "Password")
        self.f_pass2 = self.add_password(form, "Confirm password")
        self.add_message(form)
        FlatButton(form, "Sign up", command=self.submit, size=12,
                   pady=9).pack(fill="x", pady=(12, 0))
        row = tk.Frame(form, bg=BG)
        row.pack(pady=12)
        tk.Label(row, text="Don't have an account? ", bg=BG, fg=BROWN,
                 font=sans(9)).pack(side="left")
        link = tk.Label(row, text="Log in", bg=BG, fg=GREEN, cursor="hand2",
                        font=sans(9, "bold"))
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: self.app.show_page("login"))

    # SUBMIT REGISTER: dijalankan saat tombol "Sign up" ditekan. Langkah: (1)
    # ambil isian; (2) validasi bertahap; (3) jika valid, simpan akun lewat
    # DataStore.
    def submit(self):
        name = self.f_name.get().strip()
        email = self.f_email.get().strip()
        pw, pw2 = self.f_pass.get(), self.f_pass2.get()

        if not name or not email or not pw or not pw2:
            self.set_error("Semua kolom wajib diisi.")
        elif not is_valid_email(email):
            self.set_error("Format email tidak valid.")
        elif len(pw) < 6:
            self.set_error("Password minimal 6 karakter.")
        elif pw != pw2:
            self.set_error("Konfirmasi password tidak sama.")
        else:
            ok, message = self.app.store.register_user(name, email, pw)
            if ok:
                show_info(self.app, "Akun berhasil dibuat",
                          "Silakan login dengan akun baru Anda.")
                self.app.show_page("login", prefill=email)
            else:
                self.set_error(message)

    # Setiap halaman dibuka, semua kolom dan pesan error dikosongkan.
    def on_show(self, **kw):
        for entry in (self.f_name, self.f_email):
            entry.delete(0, "end")
        self.f_pass.clear()
        self.f_pass2.clear()
        self.set_error("")


# CLASS LoginPage = halaman masuk (slide 1 desain).
class LoginPage(AuthBase):
    def build_form(self, form):
        tk.Label(form, text="Create Your Own\nSignature", bg=BG, fg=GREEN_DARK,
                 font=serif(24, "bold"), justify="left").pack(anchor="w")
        tk.Label(form, text="Your vision, beautifully woven into every detail",
                 bg=BG, fg=BROWN, font=sans(10)).pack(anchor="w", pady=(4, 0))
        # Kolom username menerima nama lengkap ATAU email.
        self.f_user = self.add_entry(form, "Username (nama lengkap / email)")
        self.f_pass = self.add_password(form, "Password")
        forgot = tk.Label(form, text="Forgot password?", bg=BG, fg=BROWN,
                          font=sans(9), cursor="hand2")
        forgot.pack(anchor="e", pady=(4, 0))
        forgot.bind("<Button-1>", lambda e: show_info(self.app, 
            "Info", "Fitur reset password hanya simulasi pada tugas ini."))
        self.add_message(form)
        FlatButton(form, "Log in", command=self.submit, size=12,
                   pady=9).pack(fill="x", pady=(12, 0))
        row = tk.Frame(form, bg=BG)
        row.pack(pady=12)
        tk.Label(row, text="Don't have an account? ", bg=BG, fg=BROWN,
                 font=sans(9)).pack(side="left")
        link = tk.Label(row, text="Sign in", bg=BG, fg=GREEN, cursor="hand2",
                        font=sans(9, "bold"))
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: self.app.show_page("register"))
        self.f_pass.entry.bind("<Return>", lambda e: self.submit())

    # SUBMIT LOGIN. Langkah: (1) pastikan kolom tidak kosong; (2) minta
    # DataStore memeriksa akun; (3) jika cocok -> app.login(user), jika tidak
    # -> tampilkan pesan error.
    def submit(self):
        ident, pw = self.f_user.get().strip(), self.f_pass.get()
        if not ident or not pw:
            self.set_error("Isi username dan password.")
            return
        user = self.app.store.authenticate(ident, pw)
        if user is None:
            self.set_error("Username atau password salah.")
        else:
            self.app.login(user)

    # prefill = email dari halaman Register agar pengguna tidak perlu mengetik
    # ulang.
    def on_show(self, prefill=None, **kw):
        self.f_user.delete(0, "end")
        if prefill:
            self.f_user.insert(0, prefill)
        self.f_pass.clear()
        self.set_error("")


# ======================================================================
#  HOME  (slide 3)
# ======================================================================
# CLASS HomePage = halaman beranda (slide 3): banner poster + pilihan kategori.
class HomePage(BasePage):
    nav_key = "home"
    # List comprehension: membuat nama file poster_1 sampai poster_4.
    POSTERS = [f"ui/poster_{i}.png" for i in range(1, 5)]
    POSTER_DELAY = 4000          # milidetik antar poster

    def build(self):
        sf = ScrollFrame(self)
        sf.pack(fill="both", expand=True)
        body = sf.inner

        # HERO (bagian atas): teks sambutan di kiri, banner poster di kanan.
        hero = tk.Frame(body, bg=BEIGE)
        hero.pack(fill="x")
        self.carousel = PosterCarousel(hero, self.POSTERS, bg=BEIGE,
                                       delay=self.POSTER_DELAY)
        self.carousel.pack(side="right")
        text = tk.Frame(hero, bg=BEIGE)
        text.pack(side="left", fill="both", expand=True, padx=(50, 10))
        inner = tk.Frame(text, bg=BEIGE)
        inner.pack(expand=True, anchor="w")
        tk.Label(inner, text="Elegance in", bg=BEIGE, fg=GREEN_DARK,
                 font=serif(40)).pack(anchor="w")
        tk.Label(inner, text="Every fold.", bg=BEIGE, fg=BROWN,
                 font=serif(40, "italic")).pack(anchor="w")
        tk.Label(inner, text="Discover timeless hijab styles or create your "
                             "own signature design.", bg=BEIGE, fg=BROWN,
                 font=sans(12), wraplength=400, justify="left"
                 ).pack(anchor="w", pady=(14, 18))
        buttons = tk.Frame(inner, bg=BEIGE)
        buttons.pack(anchor="w")
        FlatButton(buttons, "Explore Collection   →", style="primary",
                   command=lambda: self.app.show_page("shop")).pack(side="left")

        tk.Label(body, text="THE COLLECTION", bg=BG, fg=BROWN,
                 font=sans(9)).pack(anchor="w", padx=50, pady=(28, 0))
        tk.Label(body, text="Shop by Category", bg=BG, fg=GREEN_DARK,
                 font=serif(24)).pack(anchor="w", padx=50)

        row = tk.Frame(body, bg=BG)
        row.pack(fill="x", padx=50, pady=(10, 36))
        categories = [("Square Hijab", "Square Hijab", "ui/cat1.png"),
                      ("Pashmina Hijab", "Pashmina Flowy", "ui/cat2.png"),
                      ("Printed Collection", "Printed Collection", "ui/cat3.png")]
        for col, (title, category, img) in enumerate(categories):
            row.columnconfigure(col, weight=1)
            card = tk.Frame(row, bg=WHITE, highlightthickness=2,
                            highlightbackground=BORDER)
            card.grid(row=0, column=col, padx=10, sticky="n")
            tk.Label(card, image=load_image(img), bd=0).pack()
            bottom = tk.Frame(card, bg=WHITE)
            bottom.pack(fill="x", padx=10, pady=8)
            tk.Label(bottom, text=title, bg=WHITE, fg=BROWN,
                     font=serif(15)).pack(side="left")
            FlatButton(bottom, "Explore →", style="outline", size=9, padx=8,
                       pady=2, command=lambda c=category: self.app.show_page(
                           "shop", category=c)).pack(side="right")
        self.sf = sf

    def on_show(self, **kw):
        self.sf.scroll_top()
        # Mulai pergantian poster otomatis.
        self.carousel.start()              # mulai pergantian otomatis


# ======================================================================
#  SHOP  (slide 4-12)
# ======================================================================
# CLASS ShopPage = katalog produk (slide 4-12) dengan filter kategori dan
# harga.
class ShopPage(BasePage):
    nav_key = "shop"
    # CATEGORIES = daftar tombol kategori. PRICE_RULES = pasangan (kode, teks)
    # untuk checkbox rentang harga.
    CATEGORIES = ["All Collection", "Square Hijab", "Pashmina Flowy",
                  "Printed Collection"]
    PRICE_RULES = [("under", "Under Rp90.000"),
                   ("mid", "Rp90.000 - Rp100.000"),
                   ("over", "Over Rp100.000")]

    def build(self):
        self.category = "All Collection"
        self.price_vars = {}
        self.chips = {}

        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        body = self.sf.inner

        # Bagian atas: bunga lily di kiri-kanan, judul, dan tombol kategori.
        header = tk.Frame(body, bg=WHITE)
        header.pack(fill="x")
        tk.Label(header, image=load_image("ui/lily_l.png"), bd=0,
                 bg=WHITE).pack(side="left", padx=(30, 0))
        tk.Label(header, image=load_image("ui/lily_r.png"), bd=0,
                 bg=WHITE).pack(side="right", padx=(0, 30))
        center = tk.Frame(header, bg=WHITE)
        center.pack(expand=True, pady=14)
        tk.Label(center, text="Explore Our Collection", bg=WHITE,
                 fg=GREEN_DARK, font=serif(28)).pack()
        tk.Label(center, text="Discover timeless  pieces crafted for your "
                              "everyday elegance", bg=WHITE, fg=BROWN,
                 font=sans(11)).pack(pady=(2, 14))
        chip_row = tk.Frame(center, bg=WHITE)
        chip_row.pack()
        for name in self.CATEGORIES:
            chip = PillButton(chip_row, name, bg=WHITE, size=11, padx=18,
                              height=38, fill=BEIGE, border=BEIGE,
                              fg=GREEN_DARK,
                              command=lambda n=name: self.set_category(n))
            chip.pack(side="left", padx=6)
            self.chips[name] = chip

        content = tk.Frame(body, bg=BG)
        content.pack(fill="both", expand=True, padx=36, pady=24)
        filt = tk.Frame(content, bg=BG, width=220)
        filt.pack(side="left", fill="y", anchor="n")
        tk.Label(filt, text="Price Range", bg=BG, fg=GREEN_DARK,
                 font=serif(16, "bold")).pack(anchor="w", pady=(0, 12))
        for key, text in self.PRICE_RULES:
            var = tk.BooleanVar(value=False)
            self.price_vars[key] = var
            tk.Checkbutton(filt, text=text, variable=var, bg=BG, fg=BROWN,
                           activebackground=BG, selectcolor=WHITE,
                           font=sans(11), command=self.render,
                           anchor="w").pack(anchor="w", pady=3)
        tk.Frame(content, bg=BORDER, width=1).pack(side="left", fill="y",
                                                   padx=(10, 20))
        self.grid_frame = tk.Frame(content, bg=BG)
        self.grid_frame.pack(side="left", fill="both", expand=True)

    # Ganti kategori aktif lalu gambar ulang daftar produk.
    def set_category(self, name):
        self.category = name
        self.render()

    # FILTER PRODUK (inti halaman ini). Langkah: (1) kumpulkan checkbox harga
    # yang aktif; (2) periksa tiap produk dengan perulangan; (3) lewati produk
    # yang tidak sesuai kategori; (4) jika ada filter harga, produk harus cocok
    # dengan minimal satu rentang; (5) kumpulkan produk yang lolos.
    def filtered_products(self):
        """Terapkan filter kategori + harga (if / for)."""
        active_rules = [k for k, v in self.price_vars.items() if v.get()]
        result = []
        for product in self.app.products:
            if self.category != "All Collection" and \
                    product.category != self.category:
                continue
            if active_rules:                       # ada checkbox dicentang
                ok = False
                for rule in active_rules:
                    if product.matches_price(rule):
                        ok = True
                if not ok:
                    continue
            result.append(product)
        return result

    # RENDER: menggambar ulang daftar produk. Langkah: (1) sorot tombol
    # kategori aktif; (2) hapus kartu lama; (3) hitung produk yang lolos
    # filter; (4) jika kosong tampilkan pesan; (5) susun kartu dalam grid 3
    # kolom.
    def render(self):
        for name, chip in self.chips.items():
            chip.set_selected(name == self.category)
        clear_children(self.grid_frame)
        products = self.filtered_products()
        if not products:
            tk.Label(self.grid_frame, text="Tidak ada produk yang cocok "
                     "dengan filter.", bg=BG, fg=BROWN,
                     font=sans(12)).pack(pady=40)
            return
        columns = 3
        for index, product in enumerate(products):
            row, col = divmod(index, columns)
            card = tk.Frame(self.grid_frame, bg=BG)
            card.grid(row=row, column=col, padx=10, pady=(0, 22), sticky="n")
            img = tk.Label(card, image=load_image(product.thumb), bd=0,
                           cursor="hand2")
            img.pack()
            img.bind("<Button-1>", lambda e, p=product: self.open(p))
            tk.Label(card, text=product.name, bg=BG, fg=BROWN,
                     font=serif(13, "bold")).pack(anchor="w", pady=(8, 0))
            tk.Label(card, text=product.price_text, bg=BG, fg=BROWN,
                     font=sans(11)).pack(anchor="w")
            dots = tk.Frame(card, bg=BG)
            dots.pack(anchor="w", pady=4)
            for color in product.colors:
                ColorDot(dots, color["hex"], size=14).pack(side="left")
            FlatButton(card, "View Details", style="outline", size=10,
                       pady=3, command=lambda p=product: self.open(p)
                       ).pack(fill="x", pady=(2, 0))

    # Membuka halaman detail produk (data produk dikirim lewat **kwargs pada
    # show_page).
    def open(self, product):
        self.app.show_page("detail", product=product)

    # Jika datang dari kartu kategori di Home, terapkan kategori tersebut.
    def on_show(self, category=None, **kw):
        if category:
            self.category = category
        self.render()
        self.sf.scroll_top()


# ======================================================================
#  DETAIL PRODUK  (slide 13-48)
# ======================================================================
# CLASS DetailPage = detail satu produk (slide 13-48): foto per warna,
# deskripsi, jumlah, Add to Cart, dan Buy Now.
class DetailPage(BasePage):
    nav_key = "shop"

    def build(self):
        self.product = None
        self.color_idx = 0
        self.image_label = tk.Label(self, bd=0, bg=BG)
        self.image_label.pack(side="left", anchor="n")
        self.info = tk.Frame(self, bg=BG)
        self.info.pack(side="left", fill="both", expand=True, padx=(46, 30),
                       pady=(34, 10))

    # Dipanggil setiap detail dibuka: isi halaman dibuat ulang sesuai produk
    # yang dipilih. color_idx = warna awal (dipakai saat datang dari Find Your
    # Veil).
    def on_show(self, product=None, color_idx=0, **kw):
        if product is not None:
            self.product = product
            self.color_idx = color_idx
        p = self.product
        clear_children(self.info)

        tk.Label(self.info, text=p.name, bg=BG, fg=GREEN_DARK,
                 font=serif(26, "bold")).pack(anchor="w")
        tk.Label(self.info, text=p.price_text, bg=BG, fg=GREEN_DARK,
                 font=sans(24, "bold")).pack(anchor="w", pady=(4, 10))
        tk.Label(self.info, text=p.description, bg=BG, fg=BROWN, font=sans(11),
                 wraplength=500, justify="left").pack(anchor="w")

        tk.Label(self.info, text="Available Colors:", bg=BG, fg=LABEL,
                 font=serif(14, "bold")).pack(anchor="w", pady=(18, 4))
        dot_row = tk.Frame(self.info, bg=BG)
        dot_row.pack(anchor="w")
        self.dots = []
        for i, color in enumerate(p.colors):
            dot = ColorDot(dot_row, color["hex"], size=24,
                           command=lambda idx=i: self.select_color(idx))
            dot.pack(side="left", padx=2)
            self.dots.append(dot)
        self.color_name = tk.Label(dot_row, text="", bg=BG, fg=BROWN,
                                   font=sans(10, "italic"))
        self.color_name.pack(side="left", padx=10)

        qty_row = tk.Frame(self.info, bg=BG)
        qty_row.pack(anchor="w", pady=(16, 0))
        tk.Label(qty_row, text="Quantity:", bg=BG, fg=LABEL,
                 font=serif(14, "bold")).pack(side="left", padx=(0, 14))
        self.qty = QtyBox(qty_row)
        self.qty.pack(side="left")

        btn_row = tk.Frame(self.info, bg=BG)
        btn_row.pack(anchor="w", pady=(22, 0))
        FlatButton(btn_row, "Add to Cart", style="outline", size=12, padx=26,
                   pady=9, command=self.add_to_cart).pack(side="left")
        FlatButton(btn_row, "Buy Now", style="primary", size=12, padx=30,
                   pady=9, command=self.buy_now).pack(side="left", padx=16)
        FlatButton(self.info, "← Kembali ke koleksi", style="link", size=10,
                   padx=0, command=lambda: self.app.show_page("shop")
                   ).pack(anchor="w", pady=(26, 0))
        self.select_color(self.color_idx)

    # Ganti warna terpilih: foto utama mengikuti warna, nama warna diperbarui,
    # dan cincin penanda dipindah (perulangan + kondisi).
    def select_color(self, idx):
        self.color_idx = idx
        color = self.product.colors[idx]
        self.image_label.configure(image=load_image(color["image"]))
        self.color_name.configure(text=color["name"])
        for i, dot in enumerate(self.dots):
            dot.select(i == idx)

    # Membuat objek CartItem dari pilihan saat ini. key = "idproduk|warna"
    # supaya warna yang berbeda dianggap barang berbeda.
    def make_item(self):
        color = self.product.colors[self.color_idx]
        return CartItem(key=f"{self.product.pid}|{color['name']}",
                        name=self.product.name,
                        unit_price=self.product.price, qty=self.qty.value,
                        color_name=color["name"], image=color["image"])

    # ADD TO CART. Langkah: (1) tambahkan ke objek Cart; (2) cart_changed
    # menyimpan ke file dan memperbarui badge; (3) tampilkan notifikasi.
    def add_to_cart(self):
        self.app.cart.add(self.make_item())
        self.app.cart_changed()
        self.app.toast("Ditambahkan ke keranjang ✓")

    # BUY NOW: langsung checkout hanya dengan produk ini (from_cart=False, jadi
    # keranjang tidak berubah).
    def buy_now(self):
        self.app.start_checkout([self.make_item()], from_cart=False)


# ======================================================================
#  FIND YOUR VEIL  (slide 52-53)  -  rekomendasi kerudung
# ======================================================================
# CLASS ResultBox = satu kotak putus-putus pada "Your top 3 veil". Punya dua
# keadaan: kosong (angka 1/2/3) atau berisi produk rekomendasi.
class ResultBox(tk.Canvas):
    """Satu kotak putus-putus pada 'Your top 3 veil' (kosong / berisi produk)."""

    WIDTH, HEIGHT = 240, 346

    def __init__(self, parent, number):
        super().__init__(parent, width=self.WIDTH, height=self.HEIGHT, bg=BG,
                         highlightthickness=0)
        self.number = number
        self._widgets = []
        self.show_empty()

    # Menggambar garis putus-putus (dash) dengan sudut membulat.
    def _border(self):
        self.create_polygon(
            rounded_points(4, 4, self.WIDTH - 4, self.HEIGHT - 4, 26),
            smooth=True, fill="", outline="#9F8772", width=3, dash=(9, 6))

    # Menghapus gambar dan tombol lama sebelum menggambar isi yang baru.
    def clear(self):
        self.delete("all")
        for widget in self._widgets:
            widget.destroy()
        self._widgets = []

    # Keadaan kosong: tampilkan angka urutan kotak.
    def show_empty(self):
        self.clear()
        self._border()
        self.create_text(self.WIDTH / 2, self.HEIGHT / 2, text=str(self.number),
                         fill="#785549", font=serif(32, "bold"))

    # Keadaan berisi: gambar produk (pada warna yang disarankan), label "Match
    # %", nama, harga, alasan, titik warna, dan dua tombol.
    def show_result(self, rec, on_view, on_add):
        self.clear()
        self._border()
        product = rec.product
        self.create_image(16, 18, anchor="nw", image=load_image(
            f"fyv/{product.pid}_{rec.color_index + 1}.png"))
        self.create_polygon(rounded_points(16, 160, 104, 181, 10), smooth=True,
                            fill=GREEN, outline=GREEN)
        self.create_text(60, 170, text=f"Match {rec.score}%", fill=WHITE,
                         font=sans(9, "bold"))
        self.create_text(16, 190, anchor="nw", text=product.name,
                         fill=GREEN_DARK, font=serif(12, "bold"), width=208)
        self.create_text(16, 212, anchor="nw", text=product.price_text,
                         fill=BROWN, font=sans(11))
        self.create_text(16, 234, anchor="nw", text=rec.reason, fill=BROWN,
                         font=sans(9), width=208)
        for i, color in enumerate(product.colors):          # warna tersedia
            x = 24 + i * 24
            if i == rec.color_index:                        # warna yang disarankan
                self.create_oval(x - 10, 281, x + 10, 301, outline=GREEN_DARK,
                                 width=2)
            self.create_oval(x - 7, 284, x + 7, 298, fill=color["hex"],
                             outline="#D9D2C8")
        view = FlatButton(self, "View Details", style="outline", size=9,
                          padx=8, pady=2, command=on_view)
        add = FlatButton(self, "Add to Cart", style="primary", size=9,
                         padx=8, pady=2, command=on_add)
        self.create_window(14, 310, anchor="nw", window=view)
        self.create_window(112, 310, anchor="nw", window=add)
        self._widgets += [view, add]


# CLASS FindVeilPage = halaman rekomendasi (slide 52-53). Alur: pengguna
# memilih warna outfit + acara + mood -> tekan Find My Veil -> Recommender
# menghitung -> 3 produk terbaik tampil di kotak.
class FindVeilPage(BasePage):
    nav_key = "find"

    def build(self):
        self.engine = Recommender(self.app.products, self.app.rules)
        # State pilihan pengguna: nomor warna outfit (awalnya yang pertama),
        # acara dan mood (None = belum memilih).
        self.outfit = 0                 # indeks warna outfit terpilih
        self.occasion = None
        self.mood = None
        outfits = self.engine.outfits()

        # ---------- kolom kiri: pilihan pengguna
        left = tk.Frame(self, bg=BG)
        left.pack(side="left", fill="y", padx=(40, 10), pady=(22, 0))
        tk.Label(left, text="Find Your Veil", bg=BG, fg=GREEN_DARK,
                 font=serif(34, "bold")).pack(anchor="w")
        tk.Label(left, text="Tell us your outfit, we'll find your veil",
                 bg=BG, fg=LABEL, font=sans(14), wraplength=330,
                 justify="left").pack(anchor="w", pady=(0, 14))

        tk.Label(left, text="Outfit Color", bg=BG, fg=GREEN_DARK,
                 font=serif(17, "bold")).pack(anchor="w")
        row = tk.Frame(left, bg=BG)
        row.pack(anchor="w", pady=(6, 0))
        self.dots = []
        for i, outfit in enumerate(outfits):
            dot = ColorDot(row, outfit["hex"], size=44, bg=BG,
                           command=lambda idx=i: self.pick_outfit(idx))
            dot.pack(side="left", padx=2)
            self.dots.append(dot)
        self.outfit_name = tk.Label(left, text="", bg=BG, fg=BROWN,
                                    font=sans(10, "italic"))
        self.outfit_name.pack(anchor="w", pady=(2, 8))

        tk.Label(left, text="Occasion", bg=BG, fg=GREEN_DARK,
                 font=serif(17, "bold")).pack(anchor="w")
        row = tk.Frame(left, bg=BG)
        row.pack(anchor="w", pady=(6, 14))
        self.occasion_pills = {}
        for name in self.engine.occasions():
            pill = PillButton(row, name, command=lambda n=name: self.pick_occasion(n))
            pill.pack(side="left", padx=(0, 8))
            self.occasion_pills[name] = pill

        tk.Label(left, text="Mood", bg=BG, fg=GREEN_DARK,
                 font=serif(17, "bold")).pack(anchor="w")
        row = tk.Frame(left, bg=BG)
        row.pack(anchor="w", pady=(6, 18))
        self.mood_pills = {}
        for name in self.engine.moods():
            pill = PillButton(row, name, command=lambda n=name: self.pick_mood(n))
            pill.pack(side="left", padx=(0, 8))
            self.mood_pills[name] = pill

        FlatButton(left, "Find My Veil          →", style="primary", size=12,
                   padx=22, pady=12, command=self.find).pack(anchor="w")
        self.msg = tk.Label(left, text="", bg=BG, fg=ERROR, font=sans(10))
        self.msg.pack(anchor="w", pady=(8, 0))

        # ---------- kolom kanan: Your top 3 veil
        right = tk.Frame(self, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(20, 20),
                   pady=(44, 0))
        tk.Label(right, text="Your top 3 veil", bg=BG, fg=LABEL,
                 font=serif(26, "bold")).pack(anchor="w", padx=6)
        boxes = tk.Frame(right, bg=BG)
        boxes.pack(anchor="w", pady=(26, 0))
        self.boxes = []
        for number in (1, 2, 3):
            box = ResultBox(boxes, number)
            box.pack(side="left", padx=(0, 6))
            self.boxes.append(box)
        self.pick_outfit(0)

    # ---------- interaksi pilihan
    # Menyimpan warna outfit terpilih dan memindahkan cincin penanda
    # (perulangan + kondisi), lalu menampilkan nama warnanya.
    def pick_outfit(self, index):
        self.outfit = index
        for i, dot in enumerate(self.dots):
            dot.select(i == index)
        self.outfit_name.configure(text=self.engine.outfits()[index]["name"])

    # Menyimpan acara terpilih. Hanya kapsul yang terpilih yang berwarna hijau
    # (set_selected(key == name)). pick_mood bekerja dengan cara yang sama.
    def pick_occasion(self, name):
        self.occasion = name
        for key, pill in self.occasion_pills.items():
            pill.set_selected(key == name)

    def pick_mood(self, name):
        self.mood = name
        for key, pill in self.mood_pills.items():
            pill.set_selected(key == name)

    # ---------- hitung & tampilkan rekomendasi
    # FIND. Langkah: (1) pastikan acara dan mood sudah dipilih (if); (2) minta
    # Recommender menghitung; (3) isi tiga kotak hasil; (4) simpan pilihan ke
    # preferences.json.
    def find(self):
        if self.occasion is None or self.mood is None:
            self.msg.configure(text="Please choose an occasion and a mood first.")
            return
        self.msg.configure(text="")
        results = self.engine.recommend(self.outfit, self.occasion, self.mood)
        for box, rec in zip(self.boxes, results):
            box.show_result(rec, lambda r=rec: self.view(r),
                            lambda r=rec: self.add(r))
        self.app.store.save_preferences(self.app.user.email, {
            "outfit": self.outfit, "occasion": self.occasion,
            "mood": self.mood})

    # Buka halaman detail produk pada warna yang direkomendasikan.
    def view(self, rec):
        self.app.show_page("detail", product=rec.product,
                           color_idx=rec.color_index)

    # Tambahkan produk rekomendasi (warna terbaik, jumlah 1) langsung ke
    # keranjang.
    def add(self, rec):
        color = rec.color
        self.app.cart.add(CartItem(
            key=f"{rec.product.pid}|{color['name']}", name=rec.product.name,
            unit_price=rec.product.price, qty=1, color_name=color["name"],
            image=color["image"]))
        self.app.cart_changed()
        self.app.toast("Ditambahkan ke keranjang ✓")

    # Saat halaman dibuka: baca pilihan terakhir pengguna dari preferences.json
    # lalu pulihkan (dengan pengecekan agar data yang salah tidak membuat
    # error).
    def on_show(self, **kw):
        """Pulihkan pilihan terakhir pengguna (dibaca dari preferences.json)."""
        prefs = self.app.store.load_preferences(self.app.user.email)
        outfit = prefs.get("outfit", 0)
        if isinstance(outfit, int) and 0 <= outfit < len(self.dots):
            self.pick_outfit(outfit)
        if prefs.get("occasion") in self.occasion_pills:
            self.pick_occasion(prefs["occasion"])
        if prefs.get("mood") in self.mood_pills:
            self.pick_mood(prefs["mood"])
        if self.occasion and self.mood:
            self.find()
        else:
            for box in self.boxes:
                box.show_empty()


# ======================================================================
#  CART
# ======================================================================
# CLASS CartPage = keranjang belanja. Isinya digambar ulang setiap halaman
# dibuka atau jumlah berubah.
class CartPage(BasePage):
    nav_key = None

    def build(self):
        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        self.body = self.sf.inner

    # Langkah: (1) hapus isi lama; (2) jika keranjang kosong, tampilkan pesan +
    # tombol Mulai Belanja lalu selesai (return); (3) jika ada barang, buat
    # satu baris per barang; (4) tampilkan subtotal dan tombol Checkout.
    def on_show(self, **kw):
        body = self.body
        clear_children(body)
        wrap = tk.Frame(body, bg=BG)
        wrap.pack(fill="both", expand=True, padx=70, pady=26)
        tk.Label(wrap, text="Shopping Cart", bg=BG, fg=GREEN_DARK,
                 font=serif(28)).pack(anchor="w", pady=(0, 14))
        cart = self.app.cart
        if not cart.items:
            tk.Label(wrap, text="Keranjang Anda masih kosong.", bg=BG,
                     fg=BROWN, font=sans(12)).pack(anchor="w", pady=10)
            FlatButton(wrap, "Mulai Belanja", style="primary",
                       command=lambda: self.app.show_page("shop")
                       ).pack(anchor="w")
            return
        for item in cart.items:
            row = tk.Frame(wrap, bg=WHITE, highlightthickness=1,
                           highlightbackground=BORDER)
            row.pack(fill="x", pady=5)
            tk.Label(row, image=load_image(item.image, 64), bd=0,
                     bg=WHITE).pack(side="left", padx=10, pady=8)
            info = tk.Frame(row, bg=WHITE)
            info.pack(side="left", fill="x", expand=True)
            tk.Label(info, text=item.name, bg=WHITE, fg=GREEN_DARK,
                     font=serif(14, "bold")).pack(anchor="w")
            tk.Label(info, text=f"{item.color_name}  •  "
                                f"{rupiah(item.unit_price)}", bg=WHITE,
                     fg=BROWN, font=sans(10)).pack(anchor="w")
            tk.Label(row, text=rupiah(item.subtotal), bg=WHITE, fg=GREEN_DARK,
                     font=sans(13, "bold"), width=12).pack(side="right",
                                                          padx=8)
            FlatButton(row, "Remove", style="link", size=10, padx=6,
                       bg=WHITE, command=lambda k=item.key: self.remove(k)
                       ).pack(side="right")
            QtyBox(row, value=item.qty, bg=WHITE,
                   command=lambda v, k=item.key: self.change(k, v)
                   ).pack(side="right", padx=10)

        total = tk.Frame(wrap, bg=BG)
        total.pack(fill="x", pady=(18, 0))
        tk.Label(total, text="Subtotal:", bg=BG, fg=LABEL,
                 font=serif(16, "bold")).pack(side="left")
        tk.Label(total, text=rupiah(cart.total), bg=BG, fg=GREEN_DARK,
                 font=sans(20, "bold")).pack(side="left", padx=12)
        FlatButton(total, "Checkout", style="primary", size=12, padx=30,
                   command=lambda: self.app.start_checkout(
                       list(cart.items), from_cart=True)).pack(side="right")
        FlatButton(total, "Continue Shopping", style="outline", size=12,
                   command=lambda: self.app.show_page("shop")
                   ).pack(side="right", padx=12)

    # Ubah jumlah: perbarui objek Cart -> simpan ke file -> gambar ulang
    # halaman.
    def change(self, key, qty):
        self.app.cart.set_qty(key, qty)
        self.app.cart_changed()
        self.on_show()

    # Hapus barang -> simpan ke file -> gambar ulang halaman.
    def remove(self, key):
        self.app.cart.remove(key)
        self.app.cart_changed()
        self.on_show()


# ======================================================================
#  CHECKOUT  (slide 65)
# ======================================================================
# CLASS CheckoutPage = pengisian alamat dan pemesanan (slide 54).
class CheckoutPage(BasePage):
    nav_key = "orders"
    # REQUIRED = daftar kolom wajib: (nama kunci, label yang ditampilkan pada
    # pesan error).
    REQUIRED = [("first_name", "First Name"), ("last_name", "Last Name"),
                ("email", "Email Address"), ("phone", "Phone Number"),
                ("address", "Address"), ("city", "City"),
                ("house", "House Number")]

    def build(self):
        self.items = []
        self.from_cart = False
        # StringVar/BooleanVar = variabel Tkinter yang terhubung ke widget
        # (radio button dan checkbox). method = metode kirim terpilih;
        # save_addr = centang "simpan alamat".
        self.method = tk.StringVar(value="standard")
        self.save_addr = tk.BooleanVar(value=True)
        self.fields = {}

        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        body = self.sf.inner
        wrap = tk.Frame(body, bg=BG)
        wrap.pack(fill="both", expand=True, padx=40, pady=22)

        # ---- kolom kiri: form pengiriman
        left = tk.Frame(wrap, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 30))
        tk.Label(left, text="Shipping information", bg=BG, fg=GREEN_DARK,
                 font=serif(18, "bold")).pack(anchor="w", pady=(0, 8))
        form = tk.Frame(left, bg=BG)
        form.pack(fill="x")
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        self.add_field(form, "country", "Country/Region", 0, 0, 2)
        self.add_field(form, "first_name", "First Name", 1, 0)
        self.add_field(form, "last_name", "Last Name", 1, 1)
        self.add_field(form, "email", "Email Address", 2, 0)
        self.add_field(form, "phone", "Phone Number", 2, 1)
        self.add_field(form, "address", "Address", 3, 0, 2)
        self.add_field(form, "city", "City", 4, 0)
        self.add_field(form, "house", "House Number", 4, 1)
        tk.Checkbutton(left, text="I agree to save my home address for future "
                                  "orders.", variable=self.save_addr, bg=BG,
                       activebackground=BG, fg=BROWN, selectcolor=WHITE,
                       font=sans(9)).pack(anchor="w", pady=(8, 4))

        tk.Label(left, text="Delivery Method", bg=BG, fg=GREEN_DARK,
                 font=serif(16, "bold")).pack(anchor="w", pady=(8, 6))
        drow = tk.Frame(left, bg=BG)
        drow.pack(fill="x")
        self.option_frames = {}
        for col, (key, (label, fee)) in enumerate(Order.DELIVERY.items()):
            drow.columnconfigure(col, weight=1)
            box = tk.Frame(drow, bg=BG, highlightthickness=1,
                           highlightbackground=BORDER)
            box.grid(row=0, column=col, sticky="ew", padx=(0, 8))
            tk.Radiobutton(box, text=label, variable=self.method, value=key,
                           bg=BG, activebackground=BG, fg=BROWN,
                           font=sans(10), command=self.refresh_summary
                           ).pack(side="left", padx=6, pady=8)
            tk.Label(box, text="FREE" if fee == 0 else rupiah(fee), bg=BG,
                     fg=BROWN, font=sans(9)).pack(side="right", padx=8)
            self.option_frames[key] = box

        self.summary = tk.Frame(wrap, bg=PANEL, highlightthickness=2,
                                highlightbackground="#B9A892", width=330)
        self.summary.pack(side="right", anchor="n")

    # Membuat satu kolom input (label + Entry) lalu mendaftarkannya di
    # self.fields.
    def add_field(self, parent, key, label, row, col, span=1):
        cell = tk.Frame(parent, bg=BG)
        cell.grid(row=row, column=col, columnspan=span, sticky="ew",
                  padx=(0, 8 if col == 0 and span == 1 else 0), pady=2)
        tk.Label(cell, text=label, bg=BG, fg=BROWN,
                 font=sans(8)).pack(anchor="w")
        entry = make_entry(cell, width=20)
        entry.pack(fill="x", ipady=4)
        self.fields[key] = entry

    # Mengisi kolom: hapus isi lama lalu tulis nilai baru.
    def set_field(self, key, value):
        entry = self.fields[key]
        entry.delete(0, "end")
        entry.insert(0, value)

    # Saat checkout dibuka dengan barang baru: simpan daftar barang; isi form
    # otomatis dari alamat tersimpan atau data akun; reset metode ke Standard.
    # Ringkasan selalu dihitung ulang.
    def on_show(self, items=None, from_cart=False, **kw):
        if items is not None:
            self.items = items
            self.from_cart = from_cart
            user = self.app.user
            saved = self.app.store.load_address(user.email)
            parts = user.name.split(" ", 1)
            defaults = {"country": "Indonesia", "first_name": parts[0],
                        "last_name": parts[1] if len(parts) > 1 else "",
                        "email": user.email, "phone": "", "address": "",
                        "city": "", "house": ""}
            defaults.update(saved)
            for key, value in defaults.items():
                self.set_field(key, value)
            self.method.set("standard")
        self.refresh_summary()
        self.sf.scroll_top()

    # Menggambar ulang kotak Order summary: daftar barang, subtotal, ongkir,
    # total, dan tombol Place order. Dipanggil saat halaman dibuka dan saat
    # metode kirim diganti.
    def refresh_summary(self):
        box = self.summary
        clear_children(box)
        inner = tk.Frame(box, bg=PANEL)
        inner.pack(padx=16, pady=14)
        tk.Label(inner, text="Order summary", bg=PANEL, fg=GREEN_DARK,
                 font=serif(15, "bold")).pack(anchor="w", pady=(0, 6))
        subtotal = 0
        for item in self.items:
            subtotal += item.subtotal
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill="x", pady=4)
            tk.Label(row, image=load_image(item.image, 50), bd=0,
                     bg=PANEL).pack(side="left")
            info = tk.Frame(row, bg=PANEL)
            info.pack(side="left", padx=8)
            tk.Label(info, text=item.name, bg=PANEL, fg=GREEN_DARK,
                     font=serif(11, "bold"), wraplength=140,
                     justify="left").pack(anchor="w")
            tk.Label(info, text=f"{item.color_name}\nQty : {item.qty}",
                     bg=PANEL, fg=BROWN, font=sans(8),
                     justify="left").pack(anchor="w")
            tk.Label(row, text=rupiah(item.subtotal), bg=PANEL, fg=BROWN,
                     font=sans(9)).pack(side="right")
        fee = Order.DELIVERY[self.method.get()][1]
        total = subtotal + fee
        tk.Frame(inner, bg=GREEN_DARK, height=1, width=290).pack(pady=8)
        for label, value in (("Subtotal", rupiah(subtotal)),
                             ("Delivery", "FREE" if fee == 0 else rupiah(fee))):
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill="x")
            tk.Label(row, text=label, bg=PANEL, fg=BROWN,
                     font=sans(9)).pack(side="left")
            tk.Label(row, text=value, bg=PANEL, fg=BROWN,
                     font=sans(9)).pack(side="right")
        tk.Frame(inner, bg=GREEN_DARK, height=1, width=290).pack(pady=8)
        row = tk.Frame(inner, bg=PANEL)
        row.pack(fill="x")
        tk.Label(row, text="Total", bg=PANEL, fg=GREEN_DARK,
                 font=sans(10, "bold")).pack(side="left")
        tk.Label(row, text=rupiah(total), bg=PANEL, fg=GREEN_DARK,
                 font=sans(10, "bold")).pack(side="right")
        FlatButton(inner, f"Place order - {rupiah(total)}", style="dark",
                   size=11, pady=9, command=self.place_order
                   ).pack(fill="x", pady=(14, 0))
        for key, frame in self.option_frames.items():     # sorot opsi terpilih
            selected = key == self.method.get()
            frame.configure(highlightbackground=GREEN if selected else BORDER,
                            highlightthickness=2 if selected else 1)

    # PLACE ORDER. Langkah: (1) kumpulkan isian form; (2) cek kolom wajib
    # dengan perulangan; (3) validasi bertahap if-elif-else (barang ada, kolom
    # lengkap, email, telepon); (4) jika semua lolos -> buat pesanan dan simpan
    # ke file; (5) simpan alamat jika dicentang; (6) kosongkan keranjang jika
    # berasal dari keranjang; (7) tampilkan halaman konfirmasi.
    def place_order(self):
        data = {key: entry.get().strip() for key, entry in self.fields.items()}
        phone = re.sub(r"[\s+\-]", "", data["phone"])

        missing = []
        for key, label in self.REQUIRED:
            if not data[key]:
                missing.append(label)
        if not self.items:
            show_warning(self.app, "Checkout", "Tidak ada barang untuk dipesan.")
        elif missing:
            show_warning(self.app, "Data belum lengkap",
                                   "Mohon isi: " + ", ".join(missing))
        elif not is_valid_email(data["email"]):
            show_warning(self.app, "Email", "Format email tidak valid.")
        elif not phone.isdigit() or not 9 <= len(phone) <= 15:
            show_warning(self.app, "Telepon", "Nomor telepon harus 9-15 digit.")
        else:
            order = self.app.store.create_order(
                self.app.user.email, list(self.items), data, self.method.get())
            if self.save_addr.get():
                self.app.store.save_address(self.app.user.email, data)
            if self.from_cart:
                self.app.cart.clear()
                self.app.cart_changed()
            self.items = []
            self.app.show_page("confirm", order=order)


# ======================================================================
#  ORDER CONFIRMED  (slide 66)
# ======================================================================
# CLASS ConfirmPage = layar "Order Confirmed" (slide 55). Bunga lily diletakkan
# dengan place() di tepi kiri dan kanan.
class ConfirmPage(BasePage):
    nav_key = "orders"

    def build(self):
        self.configure(bg=WHITE)
        tk.Label(self, image=load_image("ui/lily2_l.png"), bd=0,
                 bg=WHITE).place(relx=0.0, rely=0.55, anchor="w")
        tk.Label(self, image=load_image("ui/lily2_r.png"), bd=0,
                 bg=WHITE).place(relx=1.0, rely=0.55, anchor="e")
        center = tk.Frame(self, bg=WHITE)
        center.place(relx=0.5, rely=0.5, anchor="center")
        circle = tk.Canvas(center, width=100, height=100, bg=WHITE,
                           highlightthickness=0)
        circle.pack()
        circle.create_oval(2, 2, 98, 98, fill=MAROON, outline=MAROON)
        circle.create_line(28, 52, 44, 68, 72, 34, fill=WHITE, width=9,
                           capstyle="round", joinstyle="round")
        tk.Label(center, text="Order Confirmed!", bg=WHITE, fg=GREEN_DARK,
                 font=serif(30, "bold")).pack(pady=(10, 0))
        tk.Label(center, text="Thank you for shopping with Atelier Veil.",
                 bg=WHITE, fg=BROWN, font=sans(15)).pack()
        box = tk.Frame(center, bg=BEIGE, highlightthickness=2,
                       highlightbackground="#7B7670")
        box.pack(pady=18, ipadx=50, ipady=6)
        tk.Label(box, text="Order Number", bg=BEIGE, fg=BROWN,
                 font=sans(13)).pack(pady=(8, 0))
        # Label nomor order: dikosongkan dulu, lalu diisi pada on_show.
        self.order_label = tk.Label(box, text="", bg=BEIGE, fg=GREEN_DARK,
                                    font=serif(22, "bold"))
        self.order_label.pack()
        tk.Label(box, text="Your order has been successfully  placed",
                 bg=BEIGE, fg=BROWN, font=sans(13)).pack(pady=(2, 8))
        FlatButton(center, "View My Orders", style="primary", size=12,
                   padx=60, pady=9,
                   command=lambda: self.app.show_page("orders")).pack()
        FlatButton(center, "Back to Home", style="link", size=11, bg=WHITE,
                   command=lambda: self.app.show_page("home")).pack(pady=8)

    # Menampilkan nomor order dari pesanan yang baru dibuat.
    def on_show(self, order=None, **kw):
        if order is not None:
            self.order_label.configure(text=order.order_id)


# ======================================================================
#  MY ORDERS
# ======================================================================
# CLASS OrdersPage = My Orders: riwayat pesanan milik pengguna yang login.
class OrdersPage(BasePage):
    nav_key = "orders"

    def build(self):
        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)

    # Langkah: (1) hapus isi lama; (2) buat judul dan tombol Export CSV; (3)
    # ambil pesanan pengguna dari file; (4) jika kosong tampilkan pesan; (5)
    # perulangan: satu kartu per pesanan, di dalamnya perulangan satu baris per
    # barang.
    def on_show(self, **kw):
        body = self.sf.inner
        clear_children(body)
        wrap = tk.Frame(body, bg=BG)
        wrap.pack(fill="both", expand=True, padx=70, pady=26)
        top = tk.Frame(wrap, bg=BG)
        top.pack(fill="x", pady=(0, 12))
        tk.Label(top, text="My Orders", bg=BG, fg=GREEN_DARK,
                 font=serif(28)).pack(side="left")
        FlatButton(top, "Export semua (.csv)", style="outline", size=10,
                   command=self.export_csv).pack(side="right")

        orders = self.app.store.orders_for(self.app.user.email)
        if not orders:
            tk.Label(wrap, text="Belum ada pesanan.", bg=BG, fg=BROWN,
                     font=sans(12)).pack(anchor="w", pady=10)
            return
        for order in orders:
            card = tk.Frame(wrap, bg=WHITE, highlightthickness=1,
                            highlightbackground=BORDER)
            card.pack(fill="x", pady=6)
            head = tk.Frame(card, bg=WHITE)
            head.pack(fill="x", padx=14, pady=(10, 2))
            tk.Label(head, text=order.order_id, bg=WHITE, fg=GREEN_DARK,
                     font=serif(15, "bold")).pack(side="left")
            tk.Label(head, text=order.date, bg=WHITE, fg=BROWN,
                     font=sans(9)).pack(side="right")
            for item in order.items:
                line = tk.Frame(card, bg=WHITE)
                line.pack(fill="x", padx=14)
                tk.Label(line, text=f"{item.name} ({item.color_name}) "
                                    f"x{item.qty}", bg=WHITE, fg=BROWN,
                         font=sans(10)).pack(side="left")
                tk.Label(line, text=rupiah(item.subtotal), bg=WHITE,
                         fg=BROWN, font=sans(10)).pack(side="right")
            foot = tk.Frame(card, bg=WHITE)
            foot.pack(fill="x", padx=14, pady=(6, 10))
            tk.Label(foot, text=f"{order.method_label}  •  Total "
                                f"{rupiah(order.total)}", bg=WHITE,
                     fg=GREEN_DARK, font=sans(10, "bold")).pack(side="left")
            FlatButton(foot, "Simpan struk (.txt)", style="outline", size=9,
                       padx=10, pady=2,
                       command=lambda o=order: self.save_receipt(o)
                       ).pack(side="right")
        self.sf.scroll_top()

    # Export semua pesanan ke file CSV lalu tampilkan popup dengan tombol "Buka
    # folder".
    def export_csv(self):
        path = self.app.store.export_orders_csv(self.app.user.email)
        show_info(self.app, "Riwayat tersimpan",
                  f"File CSV berhasil dibuat:\n{os.path.basename(path)}",
                  open_path=path)

    # Menulis struk satu pesanan ke file .txt lalu menampilkan lokasi filenya.
    def save_receipt(self, order):
        path = self.app.store.write_receipt(order)
        show_info(self.app, "Struk tersimpan",
                  f"Struk pesanan {order.order_id} berhasil disimpan:\n"
                  f"{os.path.basename(path)}", open_path=path)

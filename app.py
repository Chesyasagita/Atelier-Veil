"""
app.py
------
Class utama aplikasi:
  NavBar : bilah navigasi atas (logo, menu, ikon keranjang & akun)
  App    : jendela utama, menyimpan state (user, keranjang, katalog),
           dan berpindah antar halaman lewat show_page().
"""

import tkinter as tk

from dialogs import ask_yes_no
from models import Cart
from pages import (CartPage, CheckoutPage, ConfirmPage, DetailPage,
                   FindVeilPage, HomePage, LoginPage, OrdersPage,
                   RegisterPage, ShopPage)
from storage import DataStore
from theme import (BASE_DIR, BG, BORDER, GREEN_DARK, MAROON, WHITE,
                   init_fonts, load_image, sans, serif)


# CLASS NavBar = bilah navigasi di atas (logo, menu, ikon tas, ikon akun).
# Dibuat SEKALI dan dipakai bersama oleh semua halaman.
class NavBar(tk.Frame):
    # Daftar menu: (teks yang tampil, nama halaman tujuan).
    LINKS = [("Home", "home"), ("Shop", "shop"),
             ("Find Your Veil", "find"), ("My Orders", "orders")]

    def __init__(self, parent, app):
        super().__init__(parent, bg=WHITE, height=58)
        self.app = app
        self.pack_propagate(False)
        self.underlines = {}

        logo = tk.Frame(self, bg=WHITE, cursor="hand2")
        logo.pack(side="left", padx=(30, 0))
        parts = [("Av", serif(20, "italic")), ("  |  ", serif(16)),
                 ("Atelier Veil", serif(16))]
        for text, fnt in parts:
            lbl = tk.Label(logo, text=text, bg=WHITE, fg=GREEN_DARK, font=fnt)
            lbl.pack(side="left")
            lbl.bind("<Button-1>", lambda e: app.show_page("home"))

        menu = tk.Frame(self, bg=WHITE)
        menu.place(relx=0.5, rely=0.5, anchor="center")
        for text, key in self.LINKS:
            cell = tk.Frame(menu, bg=WHITE)
            cell.pack(side="left", padx=14)
            lbl = tk.Label(cell, text=text, bg=WHITE, fg=GREEN_DARK,
                           font=serif(10, "bold"), cursor="hand2")
            lbl.pack()
            line = tk.Frame(cell, bg=WHITE, height=2)
            line.pack(fill="x")
            self.underlines[key] = line
            lbl.bind("<Button-1>", lambda e, k=key: app.show_page(k))

        right = tk.Frame(self, bg=WHITE)
        right.pack(side="right", padx=30)
        bag = tk.Frame(right, bg=WHITE, cursor="hand2")
        bag.pack(side="left", padx=14)
        bag_icon = tk.Label(bag, image=load_image("ui/bag.png"), bg=WHITE,
                            bd=0)
        bag_icon.pack()
        self.badge = tk.Label(bag, text="0", bg=MAROON, fg=WHITE,
                              font=sans(7, "bold"), padx=3)
        bag_icon.bind("<Button-1>", lambda e: app.show_page("cart"))
        self.badge.bind("<Button-1>", lambda e: app.show_page("cart"))
        user_icon = tk.Label(right, image=load_image("ui/user.png"),
                             bg=WHITE, bd=0, cursor="hand2")
        user_icon.pack(side="left")
        user_icon.bind("<Button-1>", lambda e: app.account_menu())

        tk.Frame(self, bg=BORDER, height=1).place(relx=0, rely=1.0,
                                                  relwidth=1, anchor="sw")

    # Menyalakan garis bawah pada menu halaman yang sedang dibuka dan
    # memadamkan yang lain (perulangan + kondisi).
    def set_active(self, key):
        for name, line in self.underlines.items():
            line.configure(bg=GREEN_DARK if name == key else WHITE)

    # Memperbarui badge: jika ada barang, tampilkan angkanya; jika kosong,
    # sembunyikan badge.
    def set_count(self, count):
        if count > 0:
            self.badge.configure(text=str(count))
            self.badge.place(relx=1.0, y=-2, anchor="ne")
        else:
            self.badge.place_forget()


# CLASS App = program utama. Mewarisi tk.Tk (inheritance), jadi App sendiri
# adalah jendela aplikasi. App menyimpan STATE bersama: pengguna yang login,
# keranjang, dan daftar produk.
class App(tk.Tk):
    # Peta nama halaman -> class halamannya. Menambah halaman baru cukup
    # menambah satu baris di sini.
    PAGE_CLASSES = {
        "login": LoginPage, "register": RegisterPage, "home": HomePage,
        "shop": ShopPage, "detail": DetailPage, "find": FindVeilPage,
        "orders": OrdersPage, "cart": CartPage,
        "checkout": CheckoutPage, "confirm": ConfirmPage,
    }

    # KONSTRUKTOR App: dijalankan sekali saat App() dibuat di main.py.
    def __init__(self):
        super().__init__()
        init_fonts()
        self.title("Atelier Veil - Hijab Catalog")
        self.configure(bg=BG)
        self.place_window(1180, 700)

        self.store = DataStore(BASE_DIR)
        self.products = self.store.load_products()
        self.rules = self.store.load_rules()       # aturan Find Your Veil
        self.user = None
        self.cart = Cart()
        self.current = None

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)
        self.nav = NavBar(self, self)

        self.pages = {}
        for name, page_class in self.PAGE_CLASSES.items():
            self.pages[name] = page_class(self.container, self)

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_page("login")

    # Menghitung posisi agar jendela berada di tengah layar dan tidak lebih
    # besar dari layar (min() memilih nilai terkecil).
    def place_window(self, width, height):
        """Letakkan jendela di tengah layar (muat di layar kecil)."""
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        width, height = min(width, sw - 40), min(height, sh - 90)
        x, y = (sw - width) // 2, max(0, (sh - height) // 2 - 20)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1000, 620)

    # FUNGSI NAVIGASI UTAMA - dipakai semua tombol/menu untuk pindah halaman.
    # **kwargs = data tambahan yang diteruskan ke halaman tujuan (mis.
    # product=..., category=...). Langkah: (1) ambil halaman; (2) jika halaman
    # butuh login & belum login -> alihkan ke Login; (3) sembunyikan halaman
    # lama; (4) tampilkan halaman baru; (5) atur NavBar; (6) panggil on_show
    # agar halaman menyegarkan isinya.
    def show_page(self, name, **kwargs):
        page = self.pages[name]
        # Langkah 2: pengaman - halaman terkunci sebelum login.
        if page.needs_login and self.user is None:     # belum login
            name, page, kwargs = "login", self.pages["login"], {}
        if self.current is not None:
            # Langkah 3: sembunyikan halaman sebelumnya (grid_remove hanya
            # menyembunyikan, tidak menghapus).
            self.current.grid_remove()
        # Langkah 4: tampilkan halaman baru memenuhi seluruh wadah.
        page.grid(row=0, column=0, sticky="nsew")
        self.current = page
        # Langkah 5: NavBar hanya muncul di halaman yang show_nav = True
        # (Login/Register tidak memakainya).
        if page.show_nav:
            self.nav.pack(side="top", fill="x", before=self.container)
        else:
            self.nav.pack_forget()
        self.nav.set_active(page.nav_key)
        # Langkah 6: halaman memuat ulang isinya sesuai data terbaru.
        page.on_show(**kwargs)

    # ------------------------------------------------------------------
    # LOGIN BERHASIL (dipanggil LoginPage): simpan pengguna, muat keranjang
    # miliknya dari carts.json, perbarui badge, lalu masuk ke Home.
    def login(self, user):
        self.user = user
        self.cart = self.store.load_cart(user.email)   # baca keranjang tersimpan
        self.nav.set_count(self.cart.count)
        self.show_page("home")

    # LOGOUT: simpan keranjang dulu, kosongkan data sesi, lalu kembali ke
    # halaman Login.
    def logout(self):
        self.cart_changed()
        self.user = None
        self.cart = Cart()
        self.nav.set_count(0)
        self.show_page("login")

    # Dipanggil saat ikon akun diklik: tanya konfirmasi lewat popup ask_yes_no;
    # jika "Ya" -> logout.
    def account_menu(self):
        if self.user is None:
            self.show_page("login")
        elif ask_yes_no(self, "Keluar dari akun?",
                        f"Masuk sebagai {self.user.name}\n({self.user.email})",
                        yes="Ya, keluar", no="Batal"):
            self.logout()

    # Dipanggil SETIAP isi keranjang berubah: (1) simpan ke carts.json; (2)
    # perbarui angka badge.
    def cart_changed(self):
        """Dipanggil setiap isi keranjang berubah: simpan ke file + update badge."""
        if self.user is not None:
            self.store.save_cart(self.user.email, self.cart)
        self.nav.set_count(self.cart.count)

    # Memulai checkout. items = daftar barang yang dibeli; from_cart bernilai
    # True jika berasal dari keranjang (keranjang dikosongkan setelah order),
    # False jika dari tombol Buy Now.
    def start_checkout(self, items, from_cart):
        self.show_page("checkout", items=items, from_cart=from_cart)

    # Pesan singkat (notifikasi) yang muncul di atas layar lalu hilang sendiri
    # setelah 1,8 detik (after).
    def toast(self, text):
        label = tk.Label(self, text=text, bg=GREEN_DARK, fg=WHITE,
                         font=sans(10, "bold"), padx=18, pady=9)
        label.place(relx=0.5, y=74, anchor="n")
        label.lift()
        self.after(1800, label.destroy)

    # Dijalankan saat jendela ditutup: simpan keranjang lalu hancurkan jendela.
    def on_close(self):
        self.cart_changed()
        self.destroy()

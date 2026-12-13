"""
models.py
---------
Berisi class-class (OOP) yang merepresentasikan data aplikasi:
Product, CartItem, Cart, User, Order, dan fungsi bantu (rupiah, validasi email).
Tidak ada kode GUI di sini, jadi mudah diuji dan dibaca.
"""

import hashlib
import os
import re


# Fungsi bantu
# FUNGSI 1 - format angka ke Rupiah. Contoh: 170000 menjadi "Rp170.000".
# f"{angka:,}" memberi pemisah ribuan berupa koma (170,000), lalu koma diganti
# titik.
def rupiah(amount):
    """Ubah angka 170000 menjadi teks 'Rp170.000'."""
    return "Rp" + f"{int(amount):,}".replace(",", ".")


# FUNGSI 2 - cek format email. re.match mencocokkan pola "teks@domain.xxx".
# Hasilnya None jika tidak cocok, sehingga "is not None" bernilai True hanya
# untuk email yang valid.
def is_valid_email(email):
    """Validasi format email sederhana."""
    return re.match(r"^[\w.+-]+@[\w-]+\.[\w.-]+$", email) is not None

# Product

# CLASS Product = cetakan (blueprint) untuk satu produk kerudung. Setiap baris
# di products.json diubah menjadi satu OBJEK Product.
class Product:
    """Satu produk kerudung di katalog."""

    # batas harga untuk filter "Price Range"
    # Konstanta milik class: batas harga untuk filter "Price Range" di halaman
    # Shop.
    LOW_LIMIT = 90000
    HIGH_LIMIT = 100000

    # __init__ adalah constructor: otomatis dijalankan saat objek dibuat, mis.
    # Product(...). "self" berarti objek itu sendiri; nilai parameter disimpan
    # sebagai atribut (self.nama).
    def __init__(self, pid, name, category, price, description, colors, thumb):
        self.pid = pid
        self.name = name
        self.category = category
        self.price = price
        self.description = description
        self.colors = colors          # list of {"name", "hex", "image"}
        self.thumb = thumb

    # @classmethod = method milik class (bukan milik satu objek). from_dict
    # mengubah dictionary hasil baca JSON menjadi objek Product.
    @classmethod
    def from_dict(cls, data):
        return cls(data["id"], data["name"], data["category"], data["price"],
                   data["description"], data["colors"], data["thumb"])

    # @property = method yang dipanggil seperti atribut biasa
    # (product.price_text tanpa tanda kurung).
    @property
    def price_text(self):
        return rupiah(self.price)

    # Mengecek apakah harga produk masuk rentang yang dipilih pengguna (dipakai
    # filter harga di ShopPage). Menggunakan if-elif-else.
    def matches_price(self, rule):
        """rule: 'under' | 'mid' | 'over' (sesuai checkbox di desain)."""
        if rule == "under":
            return self.price < self.LOW_LIMIT
        elif rule == "mid":
            return self.LOW_LIMIT <= self.price <= self.HIGH_LIMIT
        elif rule == "over":
            return self.price > self.HIGH_LIMIT
        else:
            return False


# CartItem & Cart

# CLASS CartItem = satu baris di keranjang (produk + warna + jumlah). Bisa
# berupa produk katalog atau desain custom.
class CartItem:
    """Satu baris pada keranjang (produk katalog ATAU desain custom)."""

    def __init__(self, key, name, unit_price, qty, color_name, image,
                 kind="catalog"):
        self.key = key                # penanda unik (produk+warna)
        self.name = name
        self.unit_price = unit_price
        self.qty = qty
        self.color_name = color_name
        self.image = image            # path gambar relatif ke folder assets
        self.kind = kind              # "catalog" / "custom"

    # subtotal = harga satuan x jumlah (dihitung otomatis setiap dipanggil).
    @property
    def subtotal(self):
        return self.unit_price * self.qty

    # to_dict: mengubah objek menjadi dictionary agar bisa ditulis ke file JSON
    # (JSON tidak mengerti objek Python). self.__dict__ berisi semua atribut
    # objek.
    def to_dict(self):
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d):
        return cls(d["key"], d["name"], d["unit_price"], d["qty"],
                   d["color_name"], d["image"], d.get("kind", "catalog"))


# CLASS Cart = keranjang belanja. Menyimpan banyak CartItem di dalam list
# "items" (konsep composition: Cart "memiliki" CartItem).
class Cart:
    """Keranjang belanja: kumpulan CartItem."""

    def __init__(self):
        self.items = []

    # add: menambah barang. Jika barang yang sama (key sama) sudah ada, cukup
    # tambah jumlahnya. Jika belum ada, barang ditambahkan sebagai baris baru.
    def add(self, new_item):
        for item in self.items:
            if item.key == new_item.key:
                item.qty += new_item.qty
                return
        self.items.append(new_item)

    # remove: menghapus barang ber-key tertentu. List comprehension membuat
    # list baru yang HANYA berisi barang dengan key berbeda.
    def remove(self, key):
        self.items = [i for i in self.items if i.key != key]

    # set_qty: mengubah jumlah barang. Jika jumlah baru <= 0 berarti barang
    # dihapus.
    def set_qty(self, key, qty):
        for item in self.items:
            if item.key == key:
                if qty <= 0:
                    self.remove(key)
                else:
                    item.qty = qty
                return

    # clear: mengosongkan keranjang (dipakai setelah checkout dari keranjang).
    def clear(self):
        self.items = []

    # count: total jumlah semua barang (semua qty dijumlahkan). Angka ini
    # tampil pada badge ikon tas di navbar.
    @property
    def count(self):
        total = 0
        for item in self.items:
            total += item.qty
        return total

    # total: jumlah harga seluruh barang. sum(... for ...) adalah generator
    # expression, cara ringkas menjumlahkan hasil perulangan.
    @property
    def total(self):
        return sum(item.subtotal for item in self.items)

    # to_list / from_list: mengubah seluruh keranjang menjadi list of
    # dictionary (untuk disimpan ke carts.json) dan sebaliknya.
    def to_list(self):
        return [i.to_dict() for i in self.items]

    @classmethod
    def from_list(cls, rows):
        cart = cls()
        for row in rows:
            cart.items.append(CartItem.from_dict(row))
        return cart


# User

# CLASS User = akun pengguna. Password TIDAK disimpan apa adanya; yang disimpan
# hanya hash + salt (demi keamanan).
class User:
    """Pengguna aplikasi. Password disimpan dalam bentuk hash (bukan teks asli)."""

    def __init__(self, name, email, salt, password_hash):
        self.name = name
        self.email = email.lower()
        self.salt = salt
        self.password_hash = password_hash

    # _hash: mengacak password dengan PBKDF2-SHA256 (100.000 putaran) + salt.
    # Hasilnya tidak bisa dikembalikan menjadi password asli. @staticmethod =
    # method yang tidak butuh "self". Awalan "_" menandakan fungsi internal
    # class.
    @staticmethod
    def _hash(password, salt):
        raw = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                  bytes.fromhex(salt), 100_000)
        return raw.hex()

    # create: dipakai saat Register. Dibuat salt acak (8 byte) yang unik untuk
    # tiap pengguna, lalu password di-hash bersama salt itu.
    @classmethod
    def create(cls, name, email, password):
        salt = os.urandom(8).hex()
        return cls(name, email, salt, cls._hash(password, salt))

    # check_password: dipakai saat Login. Password yang diketik di-hash dengan
    # salt yang sama lalu dibandingkan dengan hash tersimpan. Jika sama berarti
    # password benar.
    def check_password(self, password):
        return self._hash(password, self.salt) == self.password_hash

    def to_dict(self):
        return {"name": self.name, "email": self.email,
                "salt": self.salt, "password_hash": self.password_hash}

    @classmethod
    def from_dict(cls, d):
        return cls(d["name"], d["email"], d["salt"], d["password_hash"])


# Order

# CLASS Order = pesanan yang sudah di-checkout: berisi banyak CartItem, alamat
# pengiriman, dan metode pengiriman.
class Order:
    """Pesanan yang sudah di-checkout."""

    # Tabel metode pengiriman (dictionary): kunci -> (nama yang tampil, ongkos
    # kirim). Dengan dictionary, menambah metode baru cukup menambah satu
    # baris.
    DELIVERY = {            # metode: (label, ongkir)
        "standard": ("Standard delivery", 0),
        "express": ("Express delivery", 9000),
    }

    def __init__(self, order_id, email, date, items, shipping, method):
        self.order_id = order_id
        self.email = email
        self.date = date
        self.items = items            # list of CartItem
        self.shipping = shipping      # dict alamat
        self.method = method          # "standard" / "express"

    # subtotal pesanan = jumlah subtotal semua barang di pesanan.
    @property
    def subtotal(self):
        return sum(i.subtotal for i in self.items)

    # shipping_fee: ambil ongkir dari tabel DELIVERY sesuai metode terpilih
    # ([1] = elemen kedua pada pasangan).
    @property
    def shipping_fee(self):
        return self.DELIVERY[self.method][1]

    @property
    def method_label(self):
        return self.DELIVERY[self.method][0]

    # total pesanan = subtotal barang + ongkos kirim.
    @property
    def total(self):
        return self.subtotal + self.shipping_fee

    def to_dict(self):
        return {"order_id": self.order_id, "email": self.email,
                "date": self.date,
                "items": [i.to_dict() for i in self.items],
                "shipping": self.shipping, "method": self.method}

    @classmethod
    def from_dict(cls, d):
        items = [CartItem.from_dict(x) for x in d["items"]]
        return cls(d["order_id"], d["email"], d["date"], items,
                   d["shipping"], d["method"])

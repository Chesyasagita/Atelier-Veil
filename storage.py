"""
storage.py
----------
Seluruh pengolahan FILE ada di sini (class DataStore):

  JSON : products.json, style_rules.json (dibaca)  |  users.json, carts.json,
         orders.json, preferences.json, addresses.json (dibaca & ditulis)
  CSV  : export riwayat pesanan  -> data/exports/orders_<email>.csv
  TXT  : struk pesanan           -> data/receipts/<nomor_order>.txt
"""

import csv
import json
import os
from datetime import datetime

from models import Cart, Order, Product, User, rupiah


# CLASS DataStore = "gudang data". Semua operasi file ada di satu class ini,
# sehingga halaman (pages.py) tidak perlu tahu cara kerja file.
class DataStore:
    # Saat objek dibuat, tentukan lokasi folder data/, data/exports/, dan
    # data/receipts/.
    def __init__(self, base_dir):
        self.data_dir = os.path.join(base_dir, "data")
        self.export_dir = os.path.join(self.data_dir, "exports")
        self.receipt_dir = os.path.join(self.data_dir, "receipts")
        for folder in (self.data_dir, self.export_dir, self.receipt_dir):
            os.makedirs(folder, exist_ok=True)

    # ------------------------------------------------------------------
    # Fungsi dasar baca / tulis JSON
    # ------------------------------------------------------------------
    # Menggabungkan folder data + nama file menjadi path lengkap.
    def _path(self, filename):
        return os.path.join(self.data_dir, filename)

    # FUNGSI DASAR MEMBACA JSON. Langkah: (1) cek apakah file ada; (2) buka
    # lalu json.load; (3) jika file tidak ada atau rusak, kembalikan nilai
    # default (mis. list kosong) agar program tidak crash.
    def _read_json(self, filename, default):
        path = self._path(filename)
        # Langkah 1: file belum ada -> pakai nilai default.
        if not os.path.exists(path):
            return default
        # Langkah 2: coba baca file. try-except menangkap error jika isi file
        # bukan JSON yang valid.
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return default            # file rusak -> pakai nilai awal

    # FUNGSI DASAR MENULIS JSON (tulis aman): data ditulis dulu ke file
    # sementara (.tmp), lalu menggantikan file asli. Jika program mati di
    # tengah proses, file asli tidak rusak.
    def _write_json(self, filename, data):
        path = self._path(filename)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)         # tulis aman (tidak setengah-setengah)

    # ------------------------------------------------------------------
    # Katalog
    # ------------------------------------------------------------------
    # Membaca products.json lalu mengubah tiap dictionary menjadi objek Product
    # (list comprehension).
    def load_products(self):
        rows = self._read_json("products.json", [])
        return [Product.from_dict(r) for r in rows]

    # Membaca aturan rekomendasi Find Your Veil dari style_rules.json. Aturan
    # bisa diubah tanpa mengubah kode program.
    def load_rules(self):
        """Aturan rekomendasi Find Your Veil (data/style_rules.json)."""
        return self._read_json("style_rules.json", {})

    # ------------------------------------------------------------------
    # Pengguna
    # ------------------------------------------------------------------
    # Membaca semua akun dari users.json menjadi list objek User.
    def _load_users(self):
        return [User.from_dict(u) for u in self._read_json("users.json", [])]

    # REGISTER. Langkah: (1) baca semua pengguna; (2) cek email belum dipakai
    # (perulangan); (3) buat User baru (password di-hash); (4) simpan kembali
    # ke users.json.
    def register_user(self, name, email, password):
        """Return (berhasil: bool, pesan: str)."""
        users = self._load_users()
        for u in users:
            if u.email == email.lower():
                return False, "Email sudah terdaftar. Silakan login."
        users.append(User.create(name, email, password))
        self._write_json("users.json", [u.to_dict() for u in users])
        return True, "OK"

    # LOGIN. Pengguna boleh mengisi email ATAU nama lengkap. Dicari di semua
    # pengguna; jika password cocok, kembalikan objek User, jika tidak
    # kembalikan None.
    def authenticate(self, identifier, password):
        """Login memakai email ATAU nama lengkap. Return User / None."""
        ident = identifier.strip().lower()
        for u in self._load_users():
            if ident in (u.email, u.name.lower()) and u.check_password(password):
                return u
        return None

    # ------------------------------------------------------------------
    # Keranjang (disimpan per pengguna)
    # ------------------------------------------------------------------
    # Keranjang disimpan per pengguna di carts.json dengan bentuk {email:
    # [barang, ...]}. Saat login, keranjang milik email itu dibaca kembali.
    def load_cart(self, email):
        data = self._read_json("carts.json", {})
        return Cart.from_list(data.get(email, []))

    # Menyimpan keranjang: baca semua keranjang, ganti milik email ini, lalu
    # tulis ulang ke file.
    def save_cart(self, email, cart):
        data = self._read_json("carts.json", {})
        data[email] = cart.to_list()
        self._write_json("carts.json", data)

    # ------------------------------------------------------------------
    # Pesanan
    # ------------------------------------------------------------------
    # Membaca semua pesanan di orders.json menjadi list objek Order.
    def _all_orders(self):
        return [Order.from_dict(o) for o in self._read_json("orders.json", [])]

    # Mengambil pesanan milik satu pengguna saja (filter), lalu dibalik supaya
    # yang terbaru tampil paling atas.
    def orders_for(self, email):
        mine = [o for o in self._all_orders() if o.email == email]
        mine.reverse()                # terbaru di atas
        return mine

    # MEMBUAT PESANAN BARU. Langkah: (1) buat nomor order unik; (2) buat objek
    # Order; (3) simpan ke orders.json; (4) tulis struk .txt.
    def create_order(self, email, items, shipping, method):
        orders = self._all_orders()
        today = datetime.now()
        prefix = "AV" + today.strftime("%Y%m%d")
        seq = 1
        for o in orders:
            if o.order_id.startswith("#" + prefix):
                seq += 1
        order_id = f"#{prefix}{seq:02d}"
        order = Order(order_id, email, today.strftime("%d %b %Y, %H:%M"),
                      items, shipping, method)
        orders.append(order)
        self._write_json("orders.json", [o.to_dict() for o in orders])
        self.write_receipt(order)
        return order

    # ------------------------------------------------------------------
    # Export CSV & struk TXT
    # ------------------------------------------------------------------
    # EXPORT CSV: menulis riwayat pesanan pengguna ke file .csv (bisa dibuka di
    # Excel). Langkah: buat nama file yang aman, tulis baris judul, lalu tulis
    # satu baris untuk setiap barang (perulangan bersarang).
    def export_orders_csv(self, email):
        """Tulis semua pesanan pengguna ke file CSV, return path file."""
        safe = email.replace("@", "_at_").replace(".", "_")
        path = os.path.join(self.export_dir, f"orders_{safe}.csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Order", "Tanggal", "Produk", "Warna", "Qty",
                             "Harga Satuan", "Subtotal", "Pengiriman", "Total Order"])
            for order in self.orders_for(email):
                for item in order.items:
                    writer.writerow([order.order_id, order.date, item.name,
                                     item.color_name, item.qty, item.unit_price,
                                     item.subtotal, order.method_label,
                                     order.total])
        return path

    # STRUK TXT: menyusun teks struk baris demi baris di list "lines", lalu
    # menuliskannya ke file data/receipts/<nomor order>.txt.
    def write_receipt(self, order):
        """Tulis struk pesanan ke file teks, return path file."""
        name = order.order_id.replace("#", "")
        path = os.path.join(self.receipt_dir, f"{name}.txt")
        lines = ["=" * 44, "           ATELIER VEIL - STRUK", "=" * 44,
                 f"No. Order : {order.order_id}",
                 f"Tanggal   : {order.date}",
                 f"Penerima  : {order.shipping.get('first_name', '')} "
                 f"{order.shipping.get('last_name', '')}",
                 f"Alamat    : {order.shipping.get('address', '')}, "
                 f"{order.shipping.get('house', '')}, "
                 f"{order.shipping.get('city', '')}",
                 "-" * 44]
        for item in order.items:
            lines.append(f"{item.name} ({item.color_name})")
            lines.append(f"   {item.qty} x {rupiah(item.unit_price)}"
                         f"  = {rupiah(item.subtotal)}")
        lines += ["-" * 44,
                  f"Subtotal  : {rupiah(order.subtotal)}",
                  f"Ongkir    : {rupiah(order.shipping_fee)} ({order.method_label})",
                  f"TOTAL     : {rupiah(order.total)}",
                  "=" * 44, "Terima kasih telah berbelanja!"]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path

    # ------------------------------------------------------------------
    # Pilihan terakhir Find Your Veil & alamat tersimpan
    # ------------------------------------------------------------------
    # Pilihan terakhir Find Your Veil (warna outfit, acara, mood) disimpan per
    # pengguna di preferences.json, supaya saat halaman dibuka lagi pilihan
    # terakhir langsung muncul.
    def load_preferences(self, email):
        return self._read_json("preferences.json", {}).get(email, {})

    def save_preferences(self, email, prefs):
        data = self._read_json("preferences.json", {})
        data[email] = prefs
        self._write_json("preferences.json", data)

    # Alamat pengiriman disimpan per pengguna di addresses.json, dipakai untuk
    # mengisi otomatis form checkout.
    def load_address(self, email):
        return self._read_json("addresses.json", {}).get(email, {})

    def save_address(self, email, address):
        data = self._read_json("addresses.json", {})
        data[email] = address
        self._write_json("addresses.json", data)

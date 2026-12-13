# Atelier Veil – Katalog E-Commerce Kerudung (Python + Tkinter)

## Cara menjalankan
1. Python 3.8+ (Tkinter sudah termasuk di Windows/macOS; Linux: `sudo apt install python3-tk`).
2. Buka folder `atelier_veil` di VS Code (File > Open Folder).
3. Buka `main.py` lalu Run, atau ketik: `python main.py`
4. Tidak perlu library tambahan.

## Struktur
- main.py        : titik masuk
- app.py         : class App + NavBar (navigasi)
- pages.py       : satu class per halaman (Login, Register, Home, Shop, Detail,
                   Find Your Veil, Cart, Checkout, Confirm, My Orders)
- recommender.py : mesin rekomendasi Find Your Veil (skor warna + acara + mood)
- models.py      : class Product, CartItem, Cart, User, Order
- storage.py     : class DataStore (JSON, CSV, TXT)
- dialogs.py     : popup bergaya Atelier Veil
- theme.py       : warna, font, widget kustom
- assets/        : gambar dari desain Canva
- data/          : products.json, style_rules.json (aturan rekomendasi, bisa diedit)

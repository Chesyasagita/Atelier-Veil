"""
Atelier Veil - Aplikasi E-Commerce Katalog Kerudung (Tkinter)
Jalankan dengan:  python main.py
"""

from app import App

# Kondisi ini bernilai True hanya jika file ini dijalankan langsung (python main.py). Jika main.py diimpor dari file lain, kode di bawahnya tidak ikut jalan.
if __name__ == "__main__":
    # App() membuat objek jendela utama (menjalankan App.__init__ di app.py).
    # mainloop() memulai "event loop": program berhenti di sini dan terus menunggu aksi pengguna (klik, ketik, tutup jendela) sampai jendela ditutup.
    App().mainloop()

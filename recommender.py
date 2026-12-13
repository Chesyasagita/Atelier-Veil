"""
recommender.py
--------------
Mesin rekomendasi "Find Your Veil" (berbasis aturan, bukan AI).

Setiap warna kerudung diberi skor 0-100 dari tiga komponen:
  1. Warna  (maks 50) : keserasian warna kerudung dengan warna outfit
  2. Acara  (maks 30) : kecocokan jenis kerudung dengan acara
  3. Mood   (maks 20) : kecocokan nada warna (terang/pekat/netral) dengan mood

Tiga produk dengan skor tertinggi menjadi "Your top 3 veil".
Aturan warna & acara dibaca dari data/style_rules.json (bisa diubah tanpa
mengubah kode).
"""

import colorsys


# Langkah awal rekomendasi: mengubah kode warna hex (#C5CC82) menjadi angka HSV
# agar warna bisa "dihitung". Hue = jenis warna (0-360 derajat), Saturation =
# kepekatan, Value = terang/gelap.
def hex_to_hsv(hex_color):
    """'#C5CC82' -> (hue 0-360, saturasi 0-1, value 0-1)."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, sat, val = colorsys.rgb_to_hsv(r, g, b)
    return hue * 360, sat, val


# Mengelompokkan sebuah warna ke "keluarga" warna (pink, hijau, biru, dst)
# memakai if-elif-else berdasarkan nilai HSV. Hasilnya dicocokkan dengan aturan
# keserasian di style_rules.json.
def color_family(hex_color):
    """Kelompokkan warna ke 'keluarga' warna (netral terang, hangat, pink, dst)."""
    hue, sat, val = hex_to_hsv(hex_color)
    if val < 0.38:
        return "neutral_dark"
    elif sat < 0.20:
        return "neutral_light" if val >= 0.6 else "neutral_dark"
    elif hue < 20 or hue >= 340:
        return "pink" if (val >= 0.7 and sat < 0.6) else "red"
    elif hue < 45:
        return "warm"
    elif hue < 65:
        return "yellow" if (val >= 0.8 and sat >= 0.35) else "warm"
    elif hue < 165:
        return "green"
    elif hue < 255:
        return "blue"
    elif hue < 300:
        return "purple"
    else:
        return "pink" if val >= 0.6 else "purple"


# Menghitung skor mood (0 sampai max_points): seberapa cocok sebuah warna
# dengan mood pilihan pengguna. Setiap mood punya rumus sendiri (if-elif-else).
def mood_score(hex_color, mood, max_points):
    """Nilai 0..max_points seberapa pas warna dengan mood yang dipilih."""
    _, sat, val = hex_to_hsv(hex_color)
    if mood == "Soft":                     # terang & lembut
        brightness = min(1.0, max(0.0, (val - 0.4) / 0.5))
        softness = 1.0 - max(0.0, sat - 0.2) / 0.8
        ratio = brightness * softness
    elif mood == "Bold":                   # pekat / jenuh / gelap
        ratio = min(1.0, 0.7 * sat + 0.5 * (1 - val))
    elif mood == "Neutral":                # tidak mencolok
        ratio = 1.0 - min(1.0, sat / 0.5)
    else:
        ratio = 0.0
    return round(max_points * max(0.0, min(1.0, ratio)), 1)


# CLASS Recommendation = pembungkus satu hasil rekomendasi: produk + nomor
# warna terbaik + rincian skor + kalimat alasan.
class Recommendation:
    """Hasil rekomendasi: satu produk + warna terbaiknya."""

    def __init__(self, product, color_index, parts, reason):
        self.product = product
        self.color_index = color_index
        self.parts = parts                      # {"color":..,"occasion":..,"mood":..}
        self.reason = reason

    @property
    def color(self):
        return self.product.colors[self.color_index]

    # score = total tiga komponen (warna + acara + mood) dibulatkan.
    # Ditampilkan sebagai "Match xx%".
    @property
    def score(self):
        return round(sum(self.parts.values()))   # 0-100 -> "Match %"


# CLASS Recommender = "mesin" rekomendasi. Dibuat dengan daftar produk dan
# aturan dari style_rules.json.
class Recommender:
    def __init__(self, products, rules):
        self.products = products
        self.rules = rules
        self.weights = rules["weights"]

    # ---- data untuk GUI
    def outfits(self):
        return self.rules["outfits"]

    def occasions(self):
        return list(self.rules["occasions"].keys())

    def moods(self):
        return self.rules["moods"]

    # ---- perhitungan utama
    # FUNGSI UTAMA REKOMENDASI. Langkah: (1) ambil aturan outfit & acara
    # pilihan pengguna; (2) untuk SETIAP produk dan SETIAP warnanya hitung skor
    # 3 komponen; (3) simpan warna dengan skor terbaik untuk tiap produk; (4)
    # urutkan semua produk berdasarkan skor; (5) ambil 3 teratas.
    def recommend(self, outfit_index, occasion, mood, top_n=3):
        outfit = self.rules["outfits"][outfit_index]
        occasion_rules = self.rules["occasions"][occasion]
        results = []
        for product in self.products:                      # tiap produk
            best = None
            for idx, color in enumerate(product.colors):   # tiap warna produk
                family = color_family(color["hex"])
                parts = {
                    "color": round(self.weights["color"] *
                                   outfit["harmony"].get(family, 0.5), 1),
                    "occasion": min(self.weights["occasion"],
                                    occasion_rules.get(product.category, 0)),
                    "mood": mood_score(color["hex"], mood,
                                       self.weights["mood"]),
                }
                if best is None or sum(parts.values()) > sum(best[1].values()):
                    best = (idx, parts)
            idx, parts = best
            reason = self._reason(product, idx, parts, outfit, occasion, mood)
            results.append(Recommendation(product, idx, parts, reason))
        results.sort(key=lambda r: (-sum(r.parts.values()), r.product.price))
        return results[:top_n]

    # Menyusun alasan singkat: ambil 2 komponen dengan skor relatif tertinggi,
    # lalu ubah menjadi kalimat.
    def _reason(self, product, idx, parts, outfit, occasion, mood):
        """Susun alasan singkat dari 2 komponen dengan skor relatif tertinggi."""
        ratios = {k: parts[k] / self.weights[k] for k in parts}
        top_two = sorted(ratios, key=ratios.get, reverse=True)[:2]
        color_name = product.colors[idx]["name"]
        sentences = []
        for key in top_two:
            if key == "color":
                sentences.append(f"{color_name} pairs well with your "
                                 f"{outfit['name'].lower()} outfit.")
            elif key == "occasion":
                sentences.append(f"{product.category} suits {occasion.lower()} "
                                 f"wear.")
            else:
                sentences.append(f"A {mood.lower()} tone, just as you asked.")
        return " ".join(sentences)

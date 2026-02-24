# Otomatisasi Pengisian Form Website

Proyek ini menyediakan skrip Python berbasis **Playwright** untuk mengisi form website secara otomatis dengan pendekatan yang lebih tahan gagal:

- Mendukung **fallback selector** (beberapa selector untuk satu field).
- Ada **retry** per langkah jika elemen belum siap.
- Mendukung aksi umum: `fill`, `click`, `check`, `select`, `wait`, `press`, `screenshot`.
- Mendukung mode headless maupun visible browser.

## 1) Instalasi

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

## 2) Konfigurasi langkah otomatisasi

Edit `automation_config.json` sesuai website tujuan.

Contoh struktur langkah:

- `action`: jenis aksi (`fill`, `click`, dll).
- `selector` atau `selectors`: CSS/XPath selector.
- `value`: nilai input (untuk `fill` / `select` / `press`).
- `timeout_ms`: timeout spesifik step (opsional).
- `optional`: jika `true`, step gagal akan diabaikan.
- `sleep_after_ms`: jeda setelah step (opsional).

## 3) Menjalankan

```bash
python auto_fill.py --config automation_config.json
```

Opsi umum:

```bash
python auto_fill.py --config automation_config.json --headed --slow-mo 150
```

## 4) Tips debug jika script sering gagal

1. Jalankan dengan `--headed --slow-mo 150` supaya terlihat prosesnya.
2. Tambahkan lebih dari satu selector pada `selectors` untuk elemen yang rawan berubah.
3. Tambah `wait` step sebelum elemen dinamis.
4. Simpan screenshot dengan aksi `screenshot` sebelum step yang sering gagal.
5. Naikkan `retries_per_step` di config.

## 5) Catatan

- Jangan simpan kredensial sensitif langsung di repository publik.
- Untuk data sensitif, pertimbangkan ambil dari environment variable.

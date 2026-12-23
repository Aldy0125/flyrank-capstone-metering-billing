# Pencatatan pemakaian dan tagihan layanan model bahasa

Proyek akhir Aldy Putra Manurung untuk jalur Backend AI Engineering, angkatan Juli 2026. [Repositori proyek](https://github.com/Aldy0125/flyrank-capstone-metering-billing)

Layanan ini menghitung pemakaian API dan token AI secara terpisah untuk tiap pelanggan. Pencatatan dilakukan dalam transaksi basis data. Permintaan yang sama dapat diproses ulang tanpa menggandakan catatan. Biaya dihitung dalam bilangan bulat dengan satuan sepersejuta dolar AS.

Stripe Checkout berjalan dalam mode uji. Layanan memeriksa tanda tangan webhook, mengabaikan kejadian ganda, dan menjaga agar kejadian yang datang terlambat tidak menimpa status langganan terbaru.

## Menyiapkan aplikasi

Gunakan Python 3.13, FastAPI, PostgreSQL 15, SQLAlchemy, Alembic, Stripe Python SDK, Inngest 0.5.20, Docker Compose, dan Pytest.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Siapkan `.env` berdasarkan `.env.example`. Jalankan basis data, terapkan migrasi, lalu buat paket contoh Free dan Pro. Perintah terakhir memeriksa pengaturan yang sudah ada tanpa menimpanya.

```powershell
docker compose up -d db
python -m alembic upgrade head
python -m app.seed
```

## Menjalankan layanan

Jalankan API di terminal pertama.

```powershell
$env:INNGEST_DEV = "1"
python -m uvicorn app.main:app --reload --port 8000
```

Jalankan Inngest di terminal kedua.

```powershell
docker run --rm -p 8288:8288 -p 8289:8289 inngest/inngest inngest dev -u http://host.docker.internal:8000/api/inngest
```

Dasbor Inngest tersedia di http://localhost:8288

Buka [dokumentasi API](http://127.0.0.1:8000/docs). Untuk menjalankan API secara terpisah pada semua antarmuka jaringan, gunakan `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## Rute API

- GET /health
- POST /v1/generate
- GET /v1/usage
- POST /v1/billing/checkout-session
- POST /webhooks/stripe
- POST /v1/usage/reports
- GET /v1/usage/reports/{job_id}

Inngest menyusun laporan pemakaian bulanan di latar belakang. Statusnya dapat berupa `queued`, `running`, `succeeded`, atau `failed`. Setelah tiga percobaan ulang, kegagalan permanen dicatat di `job_failures`.

## Pengujian dan batasan

Jalankan `python -m pytest -q`. Catatan 18 November 2026 menunjukkan 145 tes lulus, 0 gagal, 0 dilewati, dan 2 peringatan.

- `X-Tenant-ID` hanya memilih pelanggan saat pengembangan. Lingkungan produksi memerlukan autentikasi tersendiri.
- Pemrosesan model AI secara langsung, pembayaran sungguhan, pembuatan faktur, perhitungan prorata, dan biaya kelebihan kuota berada di luar cakupan.
- Penerapan di lingkungan produksi belum diverifikasi.

Rincian tersedia di `DESIGN.md`, `EVIDENCE.md`, `BUILDLOG.md`, dan `capstone.yaml`. Lisensi sumber terbuka belum ditetapkan.

# Portal ART Ticketing

Sistem Helpdesk & Manajemen Antrean IT berbasis web yang dirancang untuk transparansi lintas divisi (LPS & Produksi) dengan komunikasi diskusi *real-time*.

## Tech Stack
- **Backend:** Python (FastAPI), SQLAlchemy ORM, WebSockets, Pydantic
- **Frontend:** Vue 3 (Vite), Axios, Nginx
- **Database:** PostgreSQL 15
- **Deployment:** Docker & Docker Compose

## Fitur Utama
- **Autentikasi & Role-Based Access:** Pemisahan hak akses antara Admin IT dan User lintas divisi (LPS & Produksi).
- **Manajemen Antrean Dinamis:** Penomoran urut antrean otomatis dan estimasi posisi antrean sebelum tiket dikirim.
- **Real-Time Updates (WebSockets):** Pembaruan daftar tiket, status (`Open`, `In Progress`, `Closed`), dan ruang chat secara instan tanpa *refresh* halaman.
- **Ruang Diskusi Multimedia & Read Receipts:** Dukungan pengiriman gambar, video, PDF, dan Excel di dalam chat beserta indikator pesan dibaca (*centang dua biru*).
- **Laporan CSV:** Ekspor riwayat tiket selesai berdasarkan rentang tanggal khusus Admin.

## Cara Menjalankan (Docker)
1. Clone repository ini:
   ```bash
   git clone [https://github.com/username-anda/portal-art-ticketing.git](https://github.com/username-anda/portal-art-ticketing.git)
   cd portal-art-ticketing

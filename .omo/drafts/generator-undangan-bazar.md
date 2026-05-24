# Draft: Generator Undangan Bazar

## Requirements (confirmed)
- aplikasi tidak menggunakan framework apa pun; hanya Python
- aplikasi digunakan untuk generate undangan bazar secara otomatis dari template yang sudah disediakan
- pengguna melakukan kustomisasi nama undangan dan nomor surat
- sistem membuat file undangan otomatis berdasarkan data tersebut
- target tahap awal adalah menambah fitur yang lebih bermanfaat, bukan sekadar memahami arsitektur
- template saat ini masih berupa file manual yang disimpan di project
- fitur baru yang diinginkan: pengguna bisa upload template sendiri
- fitur baru yang diinginkan: sistem dapat menentukan bagian template yang akan diotomasi secara dinamis, misalnya tempat, nomor surat, dan nama tujuan
- output akhir idealnya bisa dipilih antara DOCX atau PDF bila memungkinkan
- proyek masih tahap pengembangan dan pengguna menginginkan saran pendekatan yang lebih baik

## Technical Decisions
- target sementara: rencana kerja akan mengacu pada pola aplikasi Python tanpa framework sampai struktur repo terpetakan
- arsitektur terpetakan sebagai aplikasi web Python minimal berbasis Flask dengan backend terpusat di satu file
- kandidat arah solusi: ubah mekanisme replace hardcoded menjadi template berbasis placeholder/field mapping agar upload template baru tetap terkontrol

## Research Findings
- `app.py`: entry point utama; memuat route `/`, `/upload-excel`, `/generate`, `/download-all`, dan `/download/<filename>` serta logika parsing Excel, generate DOCX, dan pembuatan ZIP output
- `templates/index.html`: UI utama untuk input manual nama/nomor surat, upload Excel, edit daftar entri, generate, dan download hasil
- `template undangan bazaar.docx`: template sumber yang dipakai untuk replace nama penerima dan nomor surat
- `requirements.txt`: dependency runtime terdeteksi `flask`, `python-docx`, dan `openpyxl`
- infrastruktur test/lint/type-check belum ada; belum ditemukan file test, config pytest, config lint, atau dokumentasi CLI/README
- aset verifikasi ada: template DOCX/PDF dan contoh hasil generate di folder `output/`

## Open Questions
- pendekatan otomasi template yang diinginkan: placeholder eksplisit, deteksi semi-otomatis dengan konfirmasi user, atau deteksi penuh otomatis?
- sumber data pengisian yang akan dipertahankan untuk fitur baru: input manual, Excel, atau keduanya?
- strategi verifikasi: tambah test infra sekarang atau tunda dan andalkan QA manual pada fase awal?

## Scope Boundaries
- INCLUDE: pemahaman awal aplikasi, alur generate undangan, upload template dinamis, pemetaan field template, opsi output DOCX/PDF, dan kebutuhan perencanaan pekerjaan berikutnya
- EXCLUDE: implementasi kode sampai rencana kerja final dibuat

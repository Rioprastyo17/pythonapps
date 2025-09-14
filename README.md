
# Koleksi Aplikasi Python

Repositori ini berisi kumpulan aplikasi dan skrip Python dengan berbagai fungsi, mulai dari pengolahan dokumen, *web scraping*, hingga pemanfaatan model AI lokal. Sebagian besar aplikasi dilengkapi dengan Antarmuka Grafis (GUI) yang dibangun menggunakan `customtkinter` untuk kemudahan penggunaan.

## Daftar Isi

1.  [Aplikasi GUI (Antarmuka Grafis)](https://www.google.com/search?q=%23aplikasi-gui-antarmuka-grafis)
      * [Pengolah File & Dokumen](https://www.google.com/search?q=%231-pengolah-file--dokumen)
      * [Alat AI & Machine Learning](https://www.google.com/search?q=%232-alat-ai--machine-learning)
      * [Web Scraping & OSINT](https://www.google.com/search?q=%233-web-scraping--osint)
2.  [Skrip Command-Line (CLI)](https://www.google.com/search?q=%23skrip-command-line-cli)

-----

## Aplikasi GUI (Antarmuka Grafis)

Aplikasi-aplikasi ini menyediakan antarmuka yang mudah digunakan untuk berbagai tugas.

### 1\. Pengolah File & Dokumen

| Nama File | Deskripsi Singkat | Teknologi/Library Utama | Ketergantungan Eksternal |
| --- | --- | --- | --- |
| `pdfword.py` | **File Converter Pro**: Aplikasi lengkap untuk mengonversi antar format file: PDF ↔ Word, Excel ↔ Word, DOCX → PDF, Gambar → PDF, PDF → Teks, Excel ↔ CSV. | `customtkinter`, `pandas`, `pdf2docx`, `python-docx`, `Pillow`, `pypdf` | LibreOffice (opsional, untuk konversi DOCX ke PDF yang lebih baik) |
| `kompres.py` | **File Compressor**: Mengompresi ukuran file gambar (JPG, PNG) dengan mengatur kualitas dan mengompresi file PDF. | `customtkinter`, `Pillow` | Ghostscript (`gs`) |
| `removebg.py` | **Background Remover**: Menghapus atau mengganti latar belakang gambar dengan warna solid atau gambar lain. | `customtkinter`, `Pillow`, `rembg` | - |
| `pajak.py` | **Universal Data Extractor**: Mengekstrak data spesifik dari dokumen PDF (terutama yang berbasis gambar) menggunakan OCR berdasarkan pola (regex) yang ditentukan pengguna. | `customtkinter`, `PyMuPDF` (fitz), `pytesseract`, `OpenCV` | Tesseract-OCR |
| `gambartext.py` | **Image to Text OCR**: Melakukan OCR pada sebuah file gambar untuk mengekstrak teks di dalamnya. | `customtkinter`, `pytesseract`, `Pillow`, `OpenCV` | Tesseract-OCR |
| `metadata.py` | **Comprehensive Metadata Extractor**: Mengekstrak dan menampilkan metadata lengkap dari berbagai jenis file (gambar, video, dokumen) secara terstruktur. | `customtkinter`, `Pillow` | FFmpeg (`ffprobe`) |
| `texttojason.py` | **Dataset Converter & Merger**: Mengonversi dataset dari format teks (.txt) dengan pola `USER`/`ASSISTANT` menjadi format JSON. Juga dapat menggabungkan beberapa file JSON menjadi satu. | `tkinter` | - |
| `urltopdf.py` | **URL to PDF Converter**: Mengonversi halaman web dari sebuah URL menjadi dokumen PDF. | `customtkinter`, `pdfkit` | `wkhtmltopdf` |

### 2\. Alat AI & Machine Learning

| Nama File | Deskripsi Singkat | Teknologi/Library Utama | Ketergantungan Eksternal |
| --- | --- | --- | --- |
| `excel.py` | **Excel AI Assistant**: Asisten AI mirip *copilot* untuk file Excel. Memungkinkan pengguna memberikan perintah dalam bahasa natural untuk analisis data, manipulasi, dan visualisasi. | `customtkinter`, `pandas`, `ollama`, `matplotlib` | Ollama (dengan model seperti `phi3:mini`) |
| `appartikelagent.py` | **AI Citation**: Aplikasi RAG (Retrieval-Augmented Generation) sederhana. Pengguna dapat mengunggah PDF, mengajukan pertanyaan, dan mendapatkan jawaban yang bersumber dari dokumen tersebut. | `customtkinter`, `langchain`, `ollama`, `chromadb` | Ollama (dengan model seperti `gemma:2b` dan `nomic-embed-text`) |
| `appujian.py`| **Aplikasi Ujian**: Sistem ujian berbasis GUI dengan fitur login, timer, navigasi soal, dan dukungan untuk soal pilihan ganda serta esai yang dimuat dari file JSON. | `customtkinter` | - |

### 3\. Web Scraping & OSINT

| Nama File | Deskripsi Singkat | Teknologi/Library Utama | Ketergantungan Eksternal |
| --- | --- | --- | --- |
| `osint.py` | **News Metadata Scraper**: Alat OSINT untuk mencari dan mengumpulkan metadata artikel berita dari Bing News berdasarkan kata kunci. | `customtkinter`, `requests`, `BeautifulSoup`, `newspaper3k`, `pandas` | - |
| `tele.py` | **Telegram Media Downloader**: Mengunduh berbagai jenis media (gambar, video, PDF, dll.) dari channel Telegram publik. | `customtkinter`, `telethon` | - |
| `yt.py` | **YouTube Comment Scraper**: Mengambil komentar dari video YouTube dan melakukan analisis sentimen dasar (Positif, Negatif, Netral) pada komentar tersebut. | `customtkinter`, `youtube_comment_downloader`, `textblob`, `pandas` | - |
| `translate.py`| **Shortcut Translator**: Menerjemahkan teks yang disalin ke *clipboard* secara instan dengan menekan *shortcut* `Ctrl+T`. | `customtkinter`, `keyboard`, `pyperclip`, `requests`, `googletrans` | - |

-----

## Skrip Command-Line (CLI)

Skrip-skrip ini dijalankan langsung dari terminal atau *command prompt*.

| Nama File | Deskripsi Singkat | Teknologi/Library Utama | Ketergantungan Eksternal |
| --- | --- | --- | --- |
| `chat.py` | **Local Chatbot**: Chatbot sederhana yang berjalan di terminal, terhubung ke model bahasa lokal melalui Ollama. | `langchain`, `ollama` | Ollama (dengan model seperti `gemma3:1b`) |
| `digitalforensic.py` | **FAISS Vector DB Tester**: Alat untuk menguji dan melakukan pencarian kemiripan (*similarity search*) pada database vektor FAISS yang sudah ada. | `langchain`, `faiss-cpu`, `HuggingFaceEmbeddings` | - |
| `edutext.py` | **Audio to Text Transcriber**: Mentranskripsi semua file audio dalam sebuah folder menjadi teks menggunakan model Whisper dari OpenAI. | `whisper`, `tqdm` | - |
| `drive.py` | **Google Drive Downloader**: Mengunduh file dari tautan Google Drive. | `gdown` | - |
| `ytdownload.py` | **YouTube Video Downloader**: Mengunduh video dari YouTube dengan kualitas terbaik yang tersedia dalam format MP4. | `yt-dlp` | - |
| `scrappingcover.py` | **PDF Cover Extractor**: Mengekstrak halaman pertama dari setiap file PDF dalam sebuah folder dan menyimpannya sebagai gambar sampul (cover) dalam format JPG. | `pdf2image` | Poppler |
| `rename.py` | **File Renamer**: Skrip utilitas sederhana untuk mengganti karakter `_` dengan spasi di semua nama file dalam sebuah folder. | `os` | - |

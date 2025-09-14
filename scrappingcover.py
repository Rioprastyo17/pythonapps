import os
from pdf2image import convert_from_path

# Folder sumber dan tujuan
ebook_folder = "ebook_downloads"
cover_folder = "cover"

# Buat folder cover jika belum ada
os.makedirs(cover_folder, exist_ok=True)

# Loop semua file dalam folder ebook
for filename in os.listdir(ebook_folder):
    if filename.lower().endswith(".pdf"):
        pdf_path = os.path.join(ebook_folder, filename)
        # Nama file tanpa ekstensi
        base_name = os.path.splitext(filename)[0]
        output_path = os.path.join(cover_folder, f"{base_name}.jpg")

        try:
            # Konversi halaman pertama ke gambar
            pages = convert_from_path(pdf_path, first_page=1, last_page=1)
            if pages:
                pages[0].save(output_path, "JPEG")
                print(f"Cover diekstrak: {output_path}")
            else:
                print(f"Tidak ada halaman ditemukan di {filename}")
        except Exception as e:
            print(f"Gagal memproses {filename}: {e}")

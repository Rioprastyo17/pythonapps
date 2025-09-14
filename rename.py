import os

# Folder ebook
ebook_folder = "ebook_downloads"

# Loop semua file dalam folder ebook
for filename in os.listdir(ebook_folder):
    old_path = os.path.join(ebook_folder, filename)
    
    # Lewati jika bukan file
    if not os.path.isfile(old_path):
        continue

    # Cek dan ganti _ dengan spasi
    if "_" in filename:
        new_filename = filename.replace("_", " ")
        new_path = os.path.join(ebook_folder, new_filename)
        
        try:
            os.rename(old_path, new_path)
            print(f"Renamed: {filename} -> {new_filename}")
        except Exception as e:
            print(f"Gagal rename {filename}: {e}")

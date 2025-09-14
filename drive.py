import gdown
import re

def get_google_drive_file_id(url):
    """
    Mengekstrak ID file dari URL Google Drive.
    """
    # Pola regex untuk mencocokkan berbagai format URL Google Drive
    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"/uc\?id=([a-zA-Z0-9_-]+)",
        r"/open\?id=([a-zA-Z0-9_-]+)",
        r"/drive/folders/([a-zA-Z0-9_-]+)"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
            
    return None

def download_file_from_google_drive(url, output=None):
    """
    Mengunduh file dari Google Drive menggunakan URL.
    
    Args:
        url (str): URL file Google Drive yang dapat dibagikan.
        output (str, optional): Nama file keluaran. Jika tidak disediakan,
                                gdown akan menggunakan nama file dari server.
    """
    try:
        file_id = get_google_drive_file_id(url)
        
        if not file_id:
            print("URL Google Drive tidak valid atau format tidak didukung.")
            return

        # Membuat URL unduhan yang lebih andal
        download_url = f'https://drive.google.com/uc?id={file_id}'
        
        print(f"Mengunduh file dari: {url}")
        gdown.download(download_url, output, quiet=False, fuzzy=True)
        print("Pengunduhan selesai.")
        
    except Exception as e:
        print(f"Terjadi kesalahan saat mengunduh file: {e}")

if __name__ == "__main__":
    gdrive_link = input("Masukkan tautan Google Drive: ")
    # Anda bisa menentukan nama file keluaran jika diinginkan
    # output_filename = "nama_file_saya.zip" 
    # download_file_from_google_drive(gdrive_link, output_filename)
    download_file_from_google_drive(gdrive_link)

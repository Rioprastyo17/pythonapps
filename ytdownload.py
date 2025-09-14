import yt_dlp

def unduh_video_yt_dlp():
    """
    Fungsi untuk mengunduh video YouTube menggunakan yt-dlp.
    """
    # Meminta input URL dari pengguna
    url_video = input("Masukkan URL video YouTube yang benar: ")

    # Opsi untuk yt-dlp
    # 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best' -> mengunduh format mp4 terbaik
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': '%(title)s.%(ext)s', # Nama file output akan menjadi judul video
    }

    print("\nMemulai pengunduhan...")

    try:
        # Membuat objek YoutubeDL dan mengunduh video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url_video])
        
        print("\n✅ Pengunduhan selesai!")

    except yt_dlp.utils.DownloadError as e:
        print(f"\n❌ Gagal mengunduh. Pastikan URL Anda benar dan publik.")
        print(f"Detail Kesalahan: {e}")
    except Exception as e:
        print(f"\nTerjadi kesalahan yang tidak terduga: {e}")

if __name__ == "__main__":
    unduh_video_yt_dlp()

import customtkinter as ctk
import tkinter
import os
import json # Tetap diimpor jika ada penggunaan lain, meskipun output utama Excel
import requests
from bs4 import BeautifulSoup
from newspaper import Article, Config as NewspaperConfig
# from dotenv import load_dotenv # Tidak digunakan langsung di GUI, bisa di-setting di environment
import time
import random
import logging
import argparse # Tidak digunakan langsung di GUI, diganti input field
import asyncio
# from tqdm.asyncio import tqdm_asyncio # Diganti dengan progress bar manual
from datetime import datetime
import threading
import pandas as pd # Tambahkan impor pandas untuk Excel

# Load .env jika diperlukan (opsional, bisa juga di-skip jika tidak ada .env)
# load_dotenv()

# Konfigurasi User-Agent dan Newspaper3k (sama seperti skrip asli)
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
]
NP_CONFIG = NewspaperConfig()
NP_CONFIG.request_timeout = 10
NP_CONFIG.keep_article_html = False
NP_CONFIG.memoize_articles = False

# --- Fungsi Inti Scraper (diadaptasi sedikit untuk logging GUI) ---
# Kelas Handler Logging untuk CTkTextbox
class CTkTextboxHandler(logging.Handler):
    def __init__(self, textbox):
        super().__init__()
        self.textbox = textbox
        self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))


    def emit(self, record):
        msg = self.format(record)
        # Pastikan pembaruan GUI dilakukan di thread utama
        if self.textbox.winfo_exists():
            self.textbox.master.after(0, self._insert_text, msg + "\n")

    def _insert_text(self, msg):
        if self.textbox.winfo_exists():
            self.textbox.configure(state="normal")
            self.textbox.insert(tkinter.END, msg)
            self.textbox.see(tkinter.END)
            self.textbox.configure(state="disabled")


# Fungsi scraping URL (sinkron)
def search_news_urls_sync_gui(keyword, total_results, app_logger):
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    links = set()
    max_bing_pages_to_check = (total_results // 10) + 5
    
    app_logger.info(f"Mencari URL berita untuk keyword: '{keyword}' di Bing News...")
    
    for i in range(max_bing_pages_to_check):
        if len(links) >= total_results:
            break
        offset = i * 10
        query = f"https://www.bing.com/news/search?q={keyword.replace(' ', '+')}&first={offset}"
        try:
            response = requests.get(query, headers=headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            found_on_page = 0
            for a in soup.find_all("a", href=True):
                href = a['href']
                if href.startswith("http") and \
                   "bing.com" not in href and \
                   "microsoft.com" not in href and \
                   ".gov" not in href and \
                   len(href) > 30 and \
                   href not in links:
                    links.add(href)
                    found_on_page += 1
                if len(links) >= total_results:
                    break
            app_logger.info(f"Halaman Bing {i+1}: Menemukan {found_on_page} URL baru. Total unik: {len(links)}.")
            if len(links) >= total_results:
                app_logger.info(f"Target {total_results} URL tercapai.")
                break
            time.sleep(random.uniform(0.5, 1.5)) # Jeda lebih pendek untuk GUI
        except requests.RequestException as e:
            app_logger.error(f"Gagal mengambil halaman Bing {query}: {e}")
        except Exception as e:
            app_logger.error(f"Error memproses halaman Bing {query}: {e}")
    return list(links)[:total_results]

# Fungsi ekstraksi metadata (sinkron)
def extract_article_metadata_sync_gui(url, app_logger):
    try:
        article = Article(url, config=NP_CONFIG)
        article.download()
        article.parse()
        publish_date_str = None
        if article.publish_date:
            if isinstance(article.publish_date, datetime):
                publish_date_str = article.publish_date.isoformat()
            else:
                try:
                    publish_date_str = datetime.strptime(str(article.publish_date), '%Y-%m-%d %H:%M:%S').isoformat()
                except ValueError:
                    publish_date_str = str(article.publish_date)
        return {
            "title": article.title if article.title else "N/A",
            "publish_date": publish_date_str,
            "url": url,
            "source": article.source_url if article.source_url else url.split('/')[2] # Fallback source
        }
    except Exception as e:
        app_logger.error(f"❌ Gagal memproses {url}: {e}")
        return None

# Fungsi utama scraper (asinkron) yang diadaptasi untuk GUI
async def run_metadata_scraper_async_gui(app_instance, keyword, total_results, concurrency_limit):
    # Dapatkan logger dari app_instance
    app_logger = app_instance.logger 
    
    urls = search_news_urls_sync_gui(keyword, total_results, app_logger)
    if not urls:
        app_logger.warning("Tidak ada URL berita yang ditemukan.")
        return []

    app_logger.info(f"Menemukan {len(urls)} URL. Memulai ekstraksi metadata secara asinkron...")
    app_instance.after(0, app_instance.update_progress, 0.05) # Progress awal
    
    semaphore = asyncio.Semaphore(concurrency_limit)
    tasks = []
    loop = asyncio.get_event_loop()

    async def process_url_with_semaphore(url):
        async with semaphore:
            article_data = await loop.run_in_executor(None, extract_article_metadata_sync_gui, url, app_logger)
            return article_data

    for url in urls:
        tasks.append(process_url_with_semaphore(url))

    results = []
    num_tasks = len(tasks)
    for i, future in enumerate(asyncio.as_completed(tasks)):
        result = await future
        if result:
            results.append(result)
        # Update progress bar di GUI thread
        progress_percentage = (i + 1) / num_tasks
        app_instance.after(0, app_instance.update_progress, progress_percentage)
        app_instance.after(0, app_instance.update_log, f"Memproses artikel {i+1}/{num_tasks}...")


    app_instance.after(0, app_instance.update_progress, 1.0) # Selesai
    return results

# --- Kelas Aplikasi GUI ---
class NewsScraperApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("News Metadata Scraper")
        self.geometry("800x700")
        ctk.set_appearance_mode("System") # atau "Dark", "Light"
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) # Agar log area bisa expand

        # Variabel
        self.keyword_var = tkinter.StringVar(value="teknologi AI terkini")
        self.jumlah_var = tkinter.StringVar(value="10") # Lebih kecil untuk tes GUI
        self.output_var = tkinter.StringVar(value="news_metadata_gui.xlsx") # Ubah ekstensi default
        self.concurrency_var = tkinter.StringVar(value="5")

        # Frame Input
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.input_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self.input_frame, text="Keyword:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.keyword_entry = ctk.CTkEntry(self.input_frame, textvariable=self.keyword_var)
        self.keyword_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(self.input_frame, text="Jumlah Berita:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.jumlah_entry = ctk.CTkEntry(self.input_frame, textvariable=self.jumlah_var)
        self.jumlah_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        
        ctk.CTkLabel(self.input_frame, text="Nama File Output (.xlsx):").grid(row=2, column=0, padx=5, pady=5, sticky="w") # Perbarui label
        self.output_entry = ctk.CTkEntry(self.input_frame, textvariable=self.output_var)
        self.output_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")

        ctk.CTkLabel(self.input_frame, text="Konkurensi:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        self.concurrency_entry = ctk.CTkEntry(self.input_frame, textvariable=self.concurrency_var)
        self.concurrency_entry.grid(row=3, column=1, padx=5, pady=5, sticky="ew")

        self.start_button = ctk.CTkButton(self.input_frame, text="Mulai Scraping", command=self.start_scraping_ui_thread)
        self.start_button.grid(row=4, column=0, columnspan=2, padx=5, pady=10)

        # Frame Output (Log & Progress)
        self.output_display_frame = ctk.CTkFrame(self)
        self.output_display_frame.grid(row=1, column=0, padx=10, pady=(0,10), sticky="nsew")
        self.output_display_frame.grid_rowconfigure(0, weight=1)
        self.output_display_frame.grid_columnconfigure(0, weight=1)

        self.log_textbox = ctk.CTkTextbox(self.output_display_frame, state="disabled", wrap="word")
        self.log_textbox.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")

        self.progressbar = ctk.CTkProgressBar(self.output_display_frame, orientation="horizontal")
        self.progressbar.set(0)
        self.progressbar.grid(row=1, column=0, padx=5, pady=5, sticky="ew")

        # Setup logging ke Textbox
        self.logger = logging.getLogger("AppScraper")
        self.logger.setLevel(logging.INFO)
        # Hapus handler default jika ada, agar tidak duplikat jika script dijalankan berulang
        if (self.logger.hasHandlers()):
            self.logger.handlers.clear()
            
        self.textbox_handler = CTkTextboxHandler(self.log_textbox)
        self.logger.addHandler(self.textbox_handler)
        
        # Juga log ke console untuk debug (opsional)
        # console_handler = logging.StreamHandler()
        # console_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        # self.logger.addHandler(console_handler)


    def update_log(self, message, level=logging.INFO):
        if level == logging.ERROR:
            self.logger.error(message)
        elif level == logging.WARNING:
            self.logger.warning(message)
        else:
            self.logger.info(message)

    def update_progress(self, value): # value antara 0.0 dan 1.0
        self.progressbar.set(value)

    def start_scraping_ui_thread(self):
        keyword = self.keyword_var.get()
        try:
            jumlah = int(self.jumlah_var.get())
            concurrency = int(self.concurrency_var.get())
        except ValueError:
            tkinter.messagebox.showerror("Input Error", "Jumlah berita dan konkurensi harus berupa angka.")
            return
        
        output_file = self.output_var.get()

        if not keyword:
            tkinter.messagebox.showwarning("Input Kosong", "Keyword tidak boleh kosong.")
            return
        if not output_file:
            tkinter.messagebox.showwarning("Input Kosong", "Nama file output tidak boleh kosong.")
            return
        if not output_file.endswith(".xlsx"):
            output_file += ".xlsx" # Tambahkan ekstensi jika belum ada
            self.output_var.set(output_file)


        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", tkinter.END)
        self.log_textbox.configure(state="disabled")
        
        self.update_log(f"Memulai scraping untuk keyword: '{keyword}', target: {jumlah} berita.")
        self.start_button.configure(state="disabled")
        self.progressbar.set(0)

        # Jalankan proses scraping di thread terpisah
        thread = threading.Thread(target=self.run_scraping_in_background, 
                                  args=(keyword, jumlah, concurrency, output_file), daemon=True)
        thread.start()

    def run_scraping_in_background(self, keyword, jumlah, concurrency, output_file):
        try:
            # Buat event loop baru untuk thread ini jika diperlukan atau dapatkan yang sudah ada
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            results = loop.run_until_complete(
                run_metadata_scraper_async_gui(self, keyword, jumlah, concurrency)
            )
            loop.close()
            
            self.after(0, self.scraping_finished, results, output_file)
        except Exception as e:
            self.after(0, self.update_log, f"❌ Terjadi error pada thread scraping: {e}", logging.ERROR)
            self.after(0, self.start_button.configure, {"state": "normal"}) # Re-enable button on error
            self.after(0, self.update_progress, 0) # Reset progress

    def scraping_finished(self, results, output_file):
        self.start_button.configure(state="normal")
        self.progressbar.set(1) # Selesai
        if results:
            self.save_to_excel_gui(results, output_file) # Panggil fungsi simpan ke Excel
            self.update_log("\nContoh hasil:")
            for i, item in enumerate(results[:3], 1): # Tampilkan 3 hasil pertama di log
                self.update_log(f"\n📰 {i}. {item['title']}")
                self.update_log(f"📅 {item['publish_date']}")
                self.update_log(f"🔗 {item['url']}")
                if item.get('source'):
                     self.update_log(f"🌍 Sumber: {item['source']}")
        else:
            self.update_log("Tidak ada hasil yang didapatkan.")

    def save_to_excel_gui(self, data, filename):
        if not data:
            self.update_log("Tidak ada data untuk disimpan.", logging.WARNING)
            return
        try:
            df = pd.DataFrame(data)
            df.to_excel(filename, index=False, engine='openpyxl') # Membutuhkan openpyxl
            self.update_log(f"✅ Selesai! {len(data)} metadata berita disimpan ke '{filename}'")
            tkinter.messagebox.showinfo("Selesai", f"{len(data)} metadata berita disimpan ke '{filename}'")
        except ImportError:
            self.update_log("Error: Pustaka 'openpyxl' tidak ditemukan. Silakan install dengan 'pip install openpyxl'.", logging.ERROR)
            tkinter.messagebox.showerror("Error Pustaka", "Pustaka 'openpyxl' tidak ditemukan. Silakan install untuk menyimpan ke Excel.")
        except Exception as e: # Tangkap error umum lainnya saat menyimpan
            self.update_log(f"Gagal menyimpan ke file Excel {filename}: {e}", logging.ERROR)
            tkinter.messagebox.showerror("Error Simpan File", f"Gagal menyimpan file Excel: {e}")


if __name__ == "__main__":
    app = NewsScraperApp()
    app.mainloop()
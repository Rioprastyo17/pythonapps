import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
from telethon import TelegramClient
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument
from telethon.tl.custom import Message # untuk type hint
from telethon.errors import (
    SessionPasswordNeededError, PhoneCodeInvalidError, ApiIdInvalidError,
    HashInvalidError, FloodWaitError, PhoneNumberInvalidError,
    PhoneCodeExpiredError # PERBAIKAN: RuntimeError dihapus dari import ini
)
# Kita akan menangkap RuntimeError bawaan Python jika perlu, jadi tidak perlu diimpor dari telethon.errors
import os
import asyncio
import threading
import logging
#api id 23141950
#api hash 6a8f732b553b80d5f2df5bc7b6777599
#channel mybooks4you
# --- Konfigurasi Logging Dasar ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Konfigurasi Awal CustomTkinter ---
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

class TelegramScraperApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("Telegram Channel Media Downloader")
        self.geometry("800x800")

        self.client = None
        self.is_scraping_active = False
        self.scraping_thread = None
        self.current_loop = None

        self.api_id_var = customtkinter.StringVar()
        self.api_hash_var = customtkinter.StringVar()
        self.phone_var = customtkinter.StringVar()
        self.channel_username_var = customtkinter.StringVar()
        self.output_dir_var = customtkinter.StringVar()

        self.download_images_var = customtkinter.BooleanVar(value=True)
        self.download_videos_var = customtkinter.BooleanVar(value=False)
        self.download_pdfs_var = customtkinter.BooleanVar(value=True)
        self.download_other_docs_var = customtkinter.BooleanVar(value=False)
        self.download_audio_var = customtkinter.BooleanVar(value=False)
        self.reverse_download_var = customtkinter.BooleanVar(value=True)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=0)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=0)
        self.grid_rowconfigure(4, weight=1)

        self._create_credentials_frame()
        self._create_download_options_frame()
        self._create_download_order_frame()
        self._create_actions_frame()
        self._create_log_frame()

        self._log_status("Selamat datang! Masukkan kredensial Telegram Anda dan detail channel.")
        self._log_status("PENTING: Saat login pertama kali, kode & password 2FA (jika ada) akan diminta di KONSOL/TERMINAL.")

    def _create_credentials_frame(self):
        cred_frame = customtkinter.CTkFrame(self)
        cred_frame.grid(row=0, column=0, padx=10, pady=(10,5), sticky="ew")
        cred_frame.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(cred_frame, text="API ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        customtkinter.CTkEntry(cred_frame, textvariable=self.api_id_var).grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        customtkinter.CTkLabel(cred_frame, text="API Hash:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        customtkinter.CTkEntry(cred_frame, textvariable=self.api_hash_var, show="*").grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        customtkinter.CTkLabel(cred_frame, text="Nomor Telepon (+kode negara):").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        customtkinter.CTkEntry(cred_frame, textvariable=self.phone_var).grid(row=2, column=1, padx=5, pady=5, sticky="ew")

        customtkinter.CTkLabel(cred_frame, text="Username Channel (e.g., @channelName):").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        customtkinter.CTkEntry(cred_frame, textvariable=self.channel_username_var).grid(row=3, column=1, padx=5, pady=5, sticky="ew")

    def _create_download_options_frame(self):
        options_outer_frame = customtkinter.CTkFrame(self)
        options_outer_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        options_outer_frame.grid_columnconfigure(0, weight=1)

        type_frame = customtkinter.CTkFrame(options_outer_frame)
        type_frame.grid(row=0, column=0, padx=0, pady=(0,5), sticky="ew")

        customtkinter.CTkLabel(type_frame, text="Jenis File untuk Di-download:").grid(row=0, column=0, columnspan=3, padx=5, pady=5, sticky="w")
        customtkinter.CTkCheckBox(type_frame, text="Gambar", variable=self.download_images_var).grid(row=1, column=0, padx=10, pady=5, sticky="w")
        customtkinter.CTkCheckBox(type_frame, text="Video", variable=self.download_videos_var).grid(row=1, column=1, padx=10, pady=5, sticky="w")
        customtkinter.CTkCheckBox(type_frame, text="PDF", variable=self.download_pdfs_var).grid(row=1, column=2, padx=10, pady=5, sticky="w")
        customtkinter.CTkCheckBox(type_frame, text="Dokumen Lain", variable=self.download_other_docs_var).grid(row=2, column=0, padx=10, pady=5, sticky="w")
        customtkinter.CTkCheckBox(type_frame, text="Audio", variable=self.download_audio_var).grid(row=2, column=1, padx=10, pady=5, sticky="w")

        output_dir_frame = customtkinter.CTkFrame(options_outer_frame)
        output_dir_frame.grid(row=1, column=0, padx=0, pady=0, sticky="ew")
        output_dir_frame.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(output_dir_frame, text="Direktori Output:").grid(row=0, column=0, padx=5, pady=10, sticky="w")
        # Menyimpan referensi ke entry direktori output untuk mengupdate nilainya
        self.output_dir_entry_widget = customtkinter.CTkEntry(output_dir_frame, textvariable=self.output_dir_var, state=customtkinter.DISABLED)
        self.output_dir_entry_widget.grid(row=0, column=1, padx=5, pady=10, sticky="ew")
        customtkinter.CTkButton(output_dir_frame, text="Pilih Folder...", command=self._select_output_dir).grid(row=0, column=2, padx=5, pady=10)

    def _create_download_order_frame(self):
        order_frame = customtkinter.CTkFrame(self)
        order_frame.grid(row=2, column=0, padx=10, pady=5, sticky="ew")
        customtkinter.CTkCheckBox(order_frame, text="Download dari pesan terlama (reverse order)", variable=self.reverse_download_var).grid(row=0, column=0, padx=5, pady=5, sticky="w")

    def _create_actions_frame(self):
        actions_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        actions_frame.grid(row=3, column=0, padx=10, pady=10, sticky="ew")
        actions_frame.grid_columnconfigure(0, weight=1)
        actions_frame.grid_columnconfigure(1, weight=0)
        actions_frame.grid_columnconfigure(2, weight=1)

        self.start_button = customtkinter.CTkButton(actions_frame, text="Mulai Download", command=self._start_scraping)
        self.start_button.grid(row=0, column=0, padx=(0,5), pady=10, sticky="e")

        self.stop_button = customtkinter.CTkButton(actions_frame, text="Stop Download", command=self._stop_scraping, state=customtkinter.DISABLED)
        self.stop_button.grid(row=0, column=1, padx=(5,0), pady=10, sticky="w")

    def _create_log_frame(self):
        log_frame_wrapper = customtkinter.CTkFrame(self)
        log_frame_wrapper.grid(row=4, column=0, padx=10, pady=10, sticky="nsew")
        log_frame_wrapper.grid_columnconfigure(0, weight=1)
        log_frame_wrapper.grid_rowconfigure(0, weight=0)
        log_frame_wrapper.grid_rowconfigure(1, weight=1)

        self.progress_bar = customtkinter.CTkProgressBar(log_frame_wrapper, mode="indeterminate")

        self.log_textbox = customtkinter.CTkTextbox(log_frame_wrapper, wrap=tkinter.WORD)
        self.log_textbox.grid(row=1, column=0, sticky="nsew", pady=(5,0))
        self.log_textbox.configure(state=customtkinter.DISABLED)

    def _log_status(self, message):
        if self.log_textbox.winfo_exists():
            self.log_textbox.configure(state=customtkinter.NORMAL)
            self.log_textbox.insert(tkinter.END, f"{message}\n")
            self.log_textbox.see(tkinter.END)
            self.log_textbox.configure(state=customtkinter.DISABLED)
        logger.info(message)

    def _select_output_dir(self):
        dir_path = tkinter.filedialog.askdirectory(title="Pilih Folder Output Utama")
        if dir_path:
            self.output_dir_var.set(dir_path) # Update stringvar
            # Update tampilan entry secara manual karena state-nya DISABLED
            self.output_dir_entry_widget.configure(state=customtkinter.NORMAL)
            self.output_dir_entry_widget.delete(0, customtkinter.END)
            self.output_dir_entry_widget.insert(0, dir_path)
            self.output_dir_entry_widget.configure(state=customtkinter.DISABLED)
            self._log_status(f"Folder output diatur ke: {dir_path}")

    def _validate_inputs(self):
        api_id_str = self.api_id_var.get().strip()
        if not api_id_str or not self.api_hash_var.get().strip():
            tkinter.messagebox.showerror("Input Error", "API ID dan API Hash tidak boleh kosong.")
            return False
        try:
            int(api_id_str)
        except ValueError:
            tkinter.messagebox.showerror("Input Error", "API ID harus berupa angka.")
            return False
        
        if not self.phone_var.get().strip():
            tkinter.messagebox.showerror("Input Error", "Nomor Telepon tidak boleh kosong.")
            return False
        if not self.channel_username_var.get().strip():
            tkinter.messagebox.showerror("Input Error", "Username Channel tidak boleh kosong.")
            return False
        # Periksa apakah output_dir_var punya nilai yang valid (bukan string kosong atau placeholder awal)
        current_output_dir = self.output_dir_var.get().strip()
        if not current_output_dir or current_output_dir == "Lokasi output belum dipilih.": # Tambahkan pengecekan placeholder jika ada
            tkinter.messagebox.showerror("Input Error", "Direktori Output belum dipilih.")
            return False
        if not (self.download_images_var.get() or self.download_videos_var.get() or \
                self.download_pdfs_var.get() or self.download_other_docs_var.get() or \
                self.download_audio_var.get()):
            tkinter.messagebox.showerror("Input Error", "Pilih setidaknya satu jenis file untuk di-download.")
            return False
        return True

    def _toggle_ui_elements(self, is_scraping):
        state = customtkinter.DISABLED if is_scraping else customtkinter.NORMAL
        self.start_button.configure(state=state)
        self.stop_button.configure(state=customtkinter.NORMAL if is_scraping else customtkinter.DISABLED)

        # Credentials frame entries
        self.children['!ctkframe'].winfo_children()[1].configure(state=state) # API ID Entry
        self.children['!ctkframe'].winfo_children()[3].configure(state=state) # API Hash Entry
        self.children['!ctkframe'].winfo_children()[5].configure(state=state) # Phone Entry
        self.children['!ctkframe'].winfo_children()[7].configure(state=state) # Channel Entry

        # Download options checkboxes (dalam type_frame di dalam options_outer_frame)
        type_frame = self.children['!ctkframe2'].winfo_children()[0] # ini adalah type_frame
        for child in type_frame.winfo_children():
            if isinstance(child, customtkinter.CTkCheckBox):
                child.configure(state=state)
        
        # Tombol "Pilih Folder..." (dalam output_dir_frame di dalam options_outer_frame)
        output_dir_frame = self.children['!ctkframe2'].winfo_children()[1] # ini adalah output_dir_frame
        output_dir_frame.winfo_children()[2].configure(state=state) # Tombol Pilih Folder

        # Checkbox reverse order
        self.children['!ctkframe3'].winfo_children()[0].configure(state=state)
        
        if is_scraping:
            self.progress_bar.grid(row=0, column=0, sticky="ew", padx=0, pady=(0,5))
            self.progress_bar.start()
        else:
            self.progress_bar.stop()
            self.progress_bar.grid_forget()

    def _start_scraping(self):
        if not self._validate_inputs():
            return

        self.is_scraping_active = True
        self._toggle_ui_elements(is_scraping=True)
        self._log_status("Memulai proses download...")

        self.scraping_thread = threading.Thread(target=self._scraping_thread_target, daemon=True)
        self.scraping_thread.start()

    def _stop_scraping(self):
        if self.is_scraping_active:
            self.is_scraping_active = False
            self._log_status("Mengirim sinyal stop... Menunggu proses saat ini selesai (jika ada).")
            self.stop_button.configure(state=customtkinter.DISABLED)

    def _scraping_thread_target(self):
        self.current_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.current_loop)
        try:
            self.current_loop.run_until_complete(self._async_scraper_logic())
        except Exception as e:
            self.after(0, self._log_status, f"Error kritis di thread scraping: {e}")
            logger.exception("Critical error in scraping thread")
        finally:
            if self.client and self.client.is_connected():
                if self.current_loop and not self.current_loop.is_closed() and self.current_loop.is_running():
                    self.current_loop.run_until_complete(self.client.disconnect())
            if self.current_loop and not self.current_loop.is_closed():
                self.current_loop.close()
            self.after(0, self._scraping_finished_gui_update)

    async def _async_scraper_logic(self):
        api_id = int(self.api_id_var.get())
        api_hash = self.api_hash_var.get()
        phone = self.phone_var.get()
        channel_username = self.channel_username_var.get()
        output_dir = self.output_dir_var.get()
        reverse_order = self.reverse_download_var.get()

        session_name = os.path.join(output_dir, f"telegram_session_{phone.replace('+', '')}")

        self.client = TelegramClient(session_name, api_id, api_hash,
                                     device_model="Desktop Scraper GUI", app_version="1.1")

        self.after(0, self._log_status, "Menghubungkan ke Telegram...")
        self.after(0, self._log_status, "PERIKSA KONSOL jika diminta kode login atau password 2FA.")

        try:
            await self.client.connect()
            if not await self.client.is_user_authorized():
                self.after(0, self._log_status, f"Mencoba login untuk {phone}...")
                try:
                    await self.client.start(phone=phone)
                # Menangkap RuntimeError bawaan Python secara terpisah jika diperlukan,
                # atau biarkan Exception umum menangkapnya.
                except (PhoneNumberInvalidError, PhoneCodeInvalidError, PhoneCodeExpiredError,
                          SessionPasswordNeededError, ApiIdInvalidError, HashInvalidError) as telethon_err:
                    self.after(0, self._log_status, f"Login gagal (Telethon Error): {telethon_err}")
                    logger.error(f"Login gagal (Telethon Error) untuk {phone}: {telethon_err}")
                    return
                except RuntimeError as rt_err: # Menangkap RuntimeError bawaan Python
                    self.after(0, self._log_status, f"Login gagal (Runtime Error): {rt_err}")
                    logger.error(f"Login gagal (Runtime Error) untuk {phone}: {rt_err}")
                    return
                except FloodWaitError as e:
                    self.after(0, self._log_status, f"Terlalu banyak percobaan login. Tunggu {e.seconds} detik.")
                    return

            self.after(0, self._log_status, "Login berhasil!")
            self.after(0, self._log_status, f"Mengakses channel: {channel_username}")
            try:
                channel_entity = await self.client.get_entity(channel_username)
                self.after(0, self._log_status, f"Channel ditemukan: '{channel_entity.title}'")
            except ValueError:
                self.after(0, self._log_status, f"Channel '{channel_username}' tidak valid atau tidak ditemukan.")
                return
            except Exception as e:
                self.after(0, self._log_status, f"Error saat mengakses channel '{channel_username}': {e}")
                return

            img_dir = os.path.join(output_dir, "Images")
            vid_dir = os.path.join(output_dir, "Videos")
            pdf_dir = os.path.join(output_dir, "PDFs")
            doc_dir = os.path.join(output_dir, "Other_Documents")
            aud_dir = os.path.join(output_dir, "Audio")
            
            if self.download_images_var.get(): os.makedirs(img_dir, exist_ok=True)
            if self.download_videos_var.get(): os.makedirs(vid_dir, exist_ok=True)
            if self.download_pdfs_var.get(): os.makedirs(pdf_dir, exist_ok=True)
            if self.download_other_docs_var.get(): os.makedirs(doc_dir, exist_ok=True)
            if self.download_audio_var.get(): os.makedirs(aud_dir, exist_ok=True)

            self.after(0, self._log_status, f"Memulai download (Urutan: {'Terlama dulu' if reverse_order else 'Terbaru dulu'})...")
            message_count = 0
            download_count = 0

            async for message in self.client.iter_messages(channel_entity, reverse=reverse_order, limit=None):
                if not self.is_scraping_active:
                    self.after(0, self._log_status, "Proses download dihentikan oleh pengguna.")
                    break
                
                message_count += 1
                if message_count % 50 == 0:
                    self.after(0, self._log_status, f"Memeriksa pesan ke-{message_count}...")

                file_path = None
                file_name_log = f"file_{message.id}"
                media_category_log = "File"

                if self.download_images_var.get() and message.photo:
                    file_name_log = f"image_{message.date.strftime('%Y%m%d')}_{message.id}.jpg"
                    file_path = os.path.join(img_dir, file_name_log)
                    media_category_log = "Gambar"
                elif self.download_videos_var.get() and message.video:
                    attributes = message.video.attributes
                    mime_type = message.video.mime_type
                    ext = mime_type.split('/')[-1] if mime_type and "/" in mime_type else "mp4"
                    file_name_from_attr = next((attr.file_name for attr in attributes if hasattr(attr, 'file_name')), None)
                    file_name_log = file_name_from_attr or f"video_{message.date.strftime('%Y%m%d')}_{message.id}.{ext}"
                    file_path = os.path.join(vid_dir, file_name_log)
                    media_category_log = "Video"
                elif message.document:
                    doc = message.document
                    doc_attrs = doc.attributes
                    doc_mime_type = doc.mime_type.lower() if doc.mime_type else ""
                    original_name_from_attr = next((attr.file_name for attr in doc_attrs if hasattr(attr, 'file_name')), None)
                    if not original_name_from_attr:
                        ext = doc_mime_type.split('/')[-1] if doc_mime_type and "/" in doc_mime_type else "dat"
                        original_name_from_attr = f"doc_{message.date.strftime('%Y%m%d')}_{message.id}.{ext}"
                    file_name_log = original_name_from_attr
                    is_pdf_doc = (doc_mime_type == 'application/pdf') or file_name_log.lower().endswith(".pdf")
                    is_image_doc = doc_mime_type.startswith("image/")
                    is_video_doc = doc_mime_type.startswith("video/")
                    is_audio_doc = doc_mime_type.startswith("audio/")

                    if self.download_pdfs_var.get() and is_pdf_doc:
                        file_path = os.path.join(pdf_dir, file_name_log)
                        media_category_log = "PDF"
                    elif self.download_images_var.get() and is_image_doc and not message.photo:
                        file_path = os.path.join(img_dir, file_name_log)
                        media_category_log = "Gambar (dari Dokumen)"
                    elif self.download_videos_var.get() and is_video_doc and not message.video:
                        file_path = os.path.join(vid_dir, file_name_log)
                        media_category_log = "Video (dari Dokumen)"
                    elif self.download_audio_var.get() and is_audio_doc:
                        file_path = os.path.join(aud_dir, file_name_log)
                        media_category_log = "Audio"
                    elif self.download_other_docs_var.get() and not (is_pdf_doc or is_image_doc or is_video_doc or is_audio_doc):
                        file_path = os.path.join(doc_dir, file_name_log)
                        media_category_log = "Dokumen Lain"
                
                if file_path:
                    if not os.path.exists(file_path):
                        self.after(0, self._log_status, f"⬇️ Downloading {media_category_log}: {file_name_log}")
                        try:
                            await self.client.download_media(message.media, file=file_path)
                            self.after(0, self._log_status, f"✅ Selesai: {file_name_log}")
                            download_count +=1
                        except FloodWaitError as download_flood_err:
                            self.after(0, self._log_status, f"⏳ Flood wait saat download {file_name_log}. Menunggu {download_flood_err.seconds} detik...")
                            if not self.is_scraping_active: break
                            await asyncio.sleep(download_flood_err.seconds)
                            self.after(0, self._log_status, f"⚠️ Download {file_name_log} dilewati karena flood wait. Coba lagi nanti.")
                        except Exception as download_err:
                            self.after(0, self._log_status, f"❌ Gagal download {file_name_log}: {download_err}")
                            if os.path.exists(file_path):
                                try: os.remove(file_path)
                                except OSError: pass
                    else:
                        self.after(0, self._log_status, f"☑️ Sudah ada ({media_category_log}): {file_name_log}, dilewati.")
                await asyncio.sleep(0.01)

            self.after(0, self._log_status, f"\n🎉 Pengecekan {message_count} pesan selesai. Total {download_count} file baru diunduh.")

        except FloodWaitError as e:
            self.after(0, self._log_status, f"Flood wait dari Telegram: Tunggu {e.seconds} detik. Proses dihentikan.")
        except Exception as e:
            self.after(0, self._log_status, f"Terjadi error umum saat scraping: {e}")
            logger.exception("Error during scraping process")
        finally:
            if self.client and self.client.is_connected():
                self.after(0, self._log_status, "Memutuskan koneksi dari Telegram...")
                await self.client.disconnect()
            self.after(0, self._log_status, "Proses download selesai atau dihentikan sepenuhnya.")

    def _scraping_finished_gui_update(self):
        self._toggle_ui_elements(is_scraping=False)

    def on_closing(self):
        if self.is_scraping_active:
            self._log_status("Aplikasi ditutup, menghentikan proses download...")
            self.is_scraping_active = False
            if self.scraping_thread and self.scraping_thread.is_alive():
                self.scraping_thread.join(timeout=5)
        self.destroy()

if __name__ == "__main__":
    app = TelegramScraperApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
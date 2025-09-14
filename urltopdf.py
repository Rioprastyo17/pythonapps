import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
import pdfkit
import os
import threading
import re # Untuk sanitasi nama file

# --- Konfigurasi Awal CustomTkinter ---
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

# Opsional: Konfigurasi path ke wkhtmltopdf jika tidak ada di PATH sistem
# Sesuaikan path ini dengan lokasi instalasi wkhtmltopdf di komputer Anda.
PDFKIT_CONFIG = None
# Contoh untuk Windows:
# path_wkhtmltopdf_exe = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe'
# Contoh untuk Linux (biasanya tidak perlu jika terinstal via apt dan ada di PATH):
# path_wkhtmltopdf_exe = '/usr/bin/wkhtmltopdf'
#
# if os.path.exists(path_wkhtmltopdf_exe):
#     try:
#         PDFKIT_CONFIG = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf_exe)
#         print(f"Menggunakan konfigurasi wkhtmltopdf: {path_wkhtmltopdf_exe}")
#     except OSError:
#         print(f"Path wkhtmltopdf '{path_wkhtmltopdf_exe}' tidak valid. Mencoba PATH sistem.")
# else:
#     print("Path wkhtmltopdf tidak dikonfigurasi. Bergantung pada PATH sistem.")


class URLToPDFApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("Konverter URL ke PDF")
        self.geometry("700x500") # LebarxTinggi

        # --- Variabel GUI ---
        self.url_var = customtkinter.StringVar()
        self.filename_suggestion_var = customtkinter.StringVar(value="dokumen_hasil_konversi")
        self.output_path_var = customtkinter.StringVar() # Path lengkap file output PDF

        # --- Layout Utama ---
        self.grid_columnconfigure(0, weight=1) # Kolom utama
        self.grid_rowconfigure(0, weight=0) # Frame input
        self.grid_rowconfigure(1, weight=0) # Frame output
        self.grid_rowconfigure(2, weight=0) # Frame tombol aksi
        self.grid_rowconfigure(3, weight=0) # Progress bar
        self.grid_rowconfigure(4, weight=1) # Textbox log

        self._create_input_frame()
        self._create_output_frame()
        self._create_action_buttons_frame()
        
        # --- Progress Bar (awalnya disembunyikan) ---
        self.progress_bar = customtkinter.CTkProgressBar(self, mode="indeterminate")
        # self.progress_bar.grid(row=3, ...) akan dipanggil saat proses

        self._create_log_textbox()

        self._log_status("Selamat datang! Masukkan URL dan tentukan nama file output.")
        self._log_status("PENTING: Aplikasi ini membutuhkan 'wkhtmltopdf' terinstal di sistem Anda dan dapat diakses melalui PATH.")
        if PDFKIT_CONFIG:
             self._log_status(f"Menggunakan wkhtmltopdf dari path: {PDFKIT_CONFIG.wkhtmltopdf.decode()}") # decode to string
        else:
             self._log_status("wkhtmltopdf akan dicari dari PATH sistem.")


    def _create_input_frame(self):
        input_frame = customtkinter.CTkFrame(self)
        input_frame.grid(row=0, column=0, padx=20, pady=(20,10), sticky="ew")
        input_frame.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(input_frame, text="URL Halaman Web:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.url_entry = customtkinter.CTkEntry(input_frame, textvariable=self.url_var, placeholder_text="https://www.example.com")
        self.url_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")

        customtkinter.CTkLabel(input_frame, text="Nama File Disarankan (tanpa .pdf):").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        self.filename_suggestion_entry = customtkinter.CTkEntry(input_frame, textvariable=self.filename_suggestion_var)
        self.filename_suggestion_entry.grid(row=1, column=1, padx=10, pady=10, sticky="ew")

    def _create_output_frame(self):
        output_frame = customtkinter.CTkFrame(self)
        output_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        output_frame.grid_columnconfigure(1, weight=1)

        self.save_as_button = customtkinter.CTkButton(output_frame, text="Simpan PDF Sebagai...", command=self._select_output_file)
        self.save_as_button.grid(row=0, column=0, padx=10, pady=10)

        self.output_path_label = customtkinter.CTkLabel(output_frame, textvariable=self.output_path_var, wraplength=450, anchor="w", text="Lokasi output belum dipilih")
        self.output_path_label.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.output_path_var.set("Lokasi output belum dipilih.") # Initial text

    def _create_action_buttons_frame(self):
        action_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        action_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1) # Untuk menengahkan tombol

        self.convert_button = customtkinter.CTkButton(action_frame, text="Konversi ke PDF", command=self._start_conversion_process)
        self.convert_button.grid(row=0, column=0, padx=10, pady=10) # sticky="ew" if you want full width

    def _create_log_textbox(self):
        self.log_textbox = customtkinter.CTkTextbox(self, height=150, wrap=tkinter.WORD)
        self.log_textbox.grid(row=4, column=0, padx=20, pady=(10,20), sticky="nsew")
        self.log_textbox.configure(state=customtkinter.DISABLED)

    def _log_status(self, message):
        if self.log_textbox.winfo_exists():
            self.log_textbox.configure(state=customtkinter.NORMAL)
            self.log_textbox.insert(tkinter.END, f"{message}\n")
            self.log_textbox.see(tkinter.END)
            self.log_textbox.configure(state=customtkinter.DISABLED)
        print(message) # Juga log ke konsol

    def _select_output_file(self):
        suggested_name = self.filename_suggestion_var.get().strip()
        # Sanitasi nama file dasar
        safe_suggested_name = re.sub(r'[^\w\s-]', '', suggested_name).strip()
        safe_suggested_name = re.sub(r'[-\s]+', '_', safe_suggested_name)
        if not safe_suggested_name:
            safe_suggested_name = "output_pdf"
        
        initial_filename = f"{safe_suggested_name}.pdf"

        filepath = tkinter.filedialog.asksaveasfilename(
            title="Simpan File PDF Sebagai...",
            initialfile=initial_filename,
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if filepath:
            self.output_path_var.set(filepath)
            self._log_status(f"File output akan disimpan sebagai: {filepath}")
        else:
            # self.output_path_var.set("Pemilihan output dibatalkan.") # Bisa juga dikosongkan
            self._log_status("Pemilihan lokasi output dibatalkan.")


    def _validate_inputs(self):
        url = self.url_var.get().strip()
        output_path = self.output_path_var.get().strip()

        if not url or not (url.startswith('http://') or url.startswith('https://')):
            tkinter.messagebox.showerror("Input Error", "URL tidak valid. Harap masukkan URL yang dimulai dengan http:// atau https://.")
            self._log_status("Error: URL tidak valid.")
            return False
        
        if not output_path or output_path == "Lokasi output belum dipilih.":
            tkinter.messagebox.showerror("Input Error", "Lokasi file output PDF belum ditentukan. Gunakan tombol 'Simpan PDF Sebagai...'.")
            self._log_status("Error: Lokasi output belum dipilih.")
            return False
        return True

    def _toggle_ui_elements(self, is_converting):
        """Mengaktifkan atau menonaktifkan elemen UI selama konversi."""
        if is_converting:
            self.convert_button.configure(state=customtkinter.DISABLED, text="Mengkonversi...")
            self.save_as_button.configure(state=customtkinter.DISABLED)
            self.url_entry.configure(state=customtkinter.DISABLED)
            self.filename_suggestion_entry.configure(state=customtkinter.DISABLED)
            self.progress_bar.grid(row=3, column=0, padx=20, pady=(5,5), sticky="ew")
            self.progress_bar.start()
        else:
            self.convert_button.configure(state=customtkinter.NORMAL, text="Konversi ke PDF")
            self.save_as_button.configure(state=customtkinter.NORMAL)
            self.url_entry.configure(state=customtkinter.NORMAL)
            self.filename_suggestion_entry.configure(state=customtkinter.NORMAL)
            self.progress_bar.stop()
            self.progress_bar.grid_forget()


    def _start_conversion_process(self):
        if not self._validate_inputs():
            return

        url_to_convert = self.url_var.get().strip()
        final_output_path = self.output_path_var.get().strip()
        
        self._toggle_ui_elements(is_converting=True)
        self._log_status(f"Memulai konversi URL: {url_to_convert}...")

        # Jalankan konversi di thread terpisah
        conversion_thread = threading.Thread(
            target=self._perform_conversion_in_thread,
            args=(url_to_convert, final_output_path),
            daemon=True
        )
        conversion_thread.start()

    def _perform_conversion_in_thread(self, url, output_path):
        try:
            options = {
                'quiet': '', # Mengurangi output dari wkhtmltopdf di konsol
                'enable-local-file-access': None # Opsional: memungkinkan akses file lokal jika URL merujuk ke sana
            }
            # Gunakan PDFKIT_CONFIG jika sudah diatur, jika tidak, pdfkit akan mencari di PATH
            pdfkit.from_url(url, output_path, configuration=PDFKIT_CONFIG, options=options)
            self.after(0, self._log_status, f"✅ Berhasil! File PDF disimpan sebagai: {output_path}")
            self.after(0, tkinter.messagebox.showinfo, "Sukses", f"File PDF berhasil disimpan di:\n{output_path}")
        
        except Exception as e:
            error_message = f"❌ Gagal konversi URL ke PDF: {str(e)}"
            if "No wkhtmltopdf executable found" in str(e) or \
               "Command not found" in str(e) or \
               ("such file or directory" in str(e).lower() and "wkhtmltopdf" in str(e).lower()):
                error_message += ("\n\nGAGAL MENEMUKAN wkhtmltopdf. "
                                  "Pastikan wkhtmltopdf sudah terinstal dengan benar dan "
                                  "dapat diakses melalui PATH sistem Anda, atau konfigurasikan path-nya di awal skrip.")
            self.after(0, self._log_status, error_message)
            self.after(0, tkinter.messagebox.showerror, "Error Konversi", error_message)
        finally:
            # Kembalikan UI ke state normal setelah selesai atau gagal
            self.after(0, self._toggle_ui_elements, False)


    def on_closing(self):
        # Tambahkan logika jika ada proses yang perlu dihentikan sebelum menutup
        if self.convert_button.cget("state") == customtkinter.DISABLED: # Sedang konversi
             if tkinter.messagebox.askyesno("Konfirmasi Keluar", "Proses konversi sedang berjalan. Apakah Anda yakin ingin keluar?"):
                # Di sini bisa ditambahkan logic untuk menghentikan thread jika memungkinkan (kompleks)
                # Untuk saat ini, kita hanya izinkan keluar. Thread daemon akan berhenti saat program utama keluar.
                self.destroy()
        else:
            self.destroy()


if __name__ == "__main__":
    app = URLToPDFApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
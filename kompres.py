import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
import os
from PIL import Image
import subprocess
import threading # Untuk menjalankan proses di background

# --- Konfigurasi Awal CustomTkinter ---
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

class FileCompressorApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("Aplikasi Kompresor File")
        self.geometry("700x550")

        # --- Path Variables ---
        self.input_image_path = customtkinter.StringVar()
        self.output_image_path = customtkinter.StringVar()
        self.input_pdf_path = customtkinter.StringVar()
        self.output_pdf_path = customtkinter.StringVar()

        # --- Main Layout ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0) # Tabs
        self.grid_rowconfigure(1, weight=0) # Progress bar
        self.grid_rowconfigure(2, weight=1) # Status Textbox

        # --- Tab View ---
        self.tab_view = customtkinter.CTkTabview(self, width=250)
        self.tab_view.grid(row=0, column=0, padx=20, pady=(10,5), sticky="nsew")
        self.tab_view.add("Kompres Gambar")
        self.tab_view.add("Kompres PDF")

        self._create_image_compression_tab(self.tab_view.tab("Kompres Gambar"))
        self._create_pdf_compression_tab(self.tab_view.tab("Kompres PDF"))

        # --- Progress Bar ---
        self.progress_bar = customtkinter.CTkProgressBar(self, mode="indeterminate")
        # Akan ditampilkan saat proses berjalan

        # --- Status Textbox ---
        self.status_textbox = customtkinter.CTkTextbox(self, height=150)
        self.status_textbox.grid(row=2, column=0, padx=20, pady=(5,20), sticky="nsew")
        self._log_status("Selamat datang di Aplikasi Kompresor File!")
        self._log_status("PENTING: Untuk kompresi PDF, pastikan Ghostscript (gs) sudah terinstal dan ada di PATH sistem Anda.")

    def _create_image_compression_tab(self, tab):
        tab.grid_columnconfigure(1, weight=1)

        # Input File
        customtkinter.CTkLabel(tab, text="File Gambar Input:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        customtkinter.CTkEntry(tab, textvariable=self.input_image_path, width=300).grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        customtkinter.CTkButton(tab, text="Pilih...", command=lambda: self._select_file(
            self.input_image_path, "Pilih Gambar", [("Gambar JPEG", "*.jpg;*.jpeg"), ("Gambar PNG", "*.png"), ("Semua File", "*.*")]
        )).grid(row=0, column=2, padx=10, pady=10)

        # Output File
        customtkinter.CTkLabel(tab, text="File Gambar Output:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        customtkinter.CTkEntry(tab, textvariable=self.output_image_path, width=300).grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        customtkinter.CTkButton(tab, text="Simpan Sebagai...", command=lambda: self._save_file(
            self.output_image_path, self.input_image_path, "Simpan Gambar Terkompres", [("Gambar JPEG", "*.jpg"), ("Gambar PNG", "*.png")], "_compressed"
        )).grid(row=1, column=2, padx=10, pady=10)

        # Kualitas
        customtkinter.CTkLabel(tab, text="Kualitas (1-100):").grid(row=2, column=0, padx=10, pady=10, sticky="w")
        self.quality_slider_var = customtkinter.IntVar(value=60)
        self.quality_slider = customtkinter.CTkSlider(tab, from_=1, to=100, number_of_steps=99, variable=self.quality_slider_var, command=self._update_quality_label)
        self.quality_slider.grid(row=2, column=1, padx=10, pady=10, sticky="ew")
        self.quality_label = customtkinter.CTkLabel(tab, text=f"{self.quality_slider_var.get()}")
        self.quality_label.grid(row=2, column=2, padx=10, pady=10, sticky="w")


        # Tombol Kompres
        self.compress_image_button = customtkinter.CTkButton(tab, text="Kompres Gambar", command=self._start_image_compression)
        self.compress_image_button.grid(row=3, column=0, columnspan=3, padx=10, pady=20)

    def _update_quality_label(self, value):
        self.quality_label.configure(text=f"{int(value)}")

    def _create_pdf_compression_tab(self, tab):
        tab.grid_columnconfigure(1, weight=1)

        # Input File
        customtkinter.CTkLabel(tab, text="File PDF Input:").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        customtkinter.CTkEntry(tab, textvariable=self.input_pdf_path, width=300).grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        customtkinter.CTkButton(tab, text="Pilih...", command=lambda: self._select_file(
            self.input_pdf_path, "Pilih PDF", [("File PDF", "*.pdf"), ("Semua File", "*.*")]
        )).grid(row=0, column=2, padx=10, pady=10)

        # Output File
        customtkinter.CTkLabel(tab, text="File PDF Output:").grid(row=1, column=0, padx=10, pady=10, sticky="w")
        customtkinter.CTkEntry(tab, textvariable=self.output_pdf_path, width=300).grid(row=1, column=1, padx=10, pady=10, sticky="ew")
        customtkinter.CTkButton(tab, text="Simpan Sebagai...", command=lambda: self._save_file(
            self.output_pdf_path, self.input_pdf_path, "Simpan PDF Terkompres", [("File PDF", "*.pdf")], "_compressed"
        )).grid(row=1, column=2, padx=10, pady=10)

        # Tombol Kompres
        self.compress_pdf_button = customtkinter.CTkButton(tab, text="Kompres PDF", command=self._start_pdf_compression)
        self.compress_pdf_button.grid(row=2, column=0, columnspan=3, padx=10, pady=20)

    def _log_status(self, message):
        self.status_textbox.insert(tkinter.END, message + "\n")
        self.status_textbox.see(tkinter.END) # Auto-scroll
        self.update_idletasks()

    def _select_file(self, path_var, title, filetypes):
        filepath = tkinter.filedialog.askopenfilename(title=title, filetypes=filetypes)
        if filepath:
            path_var.set(filepath)
            # Suggest output path
            if path_var == self.input_image_path:
                self._suggest_output_path(self.output_image_path, filepath, filetypes[0][1].split(';')[0].replace('*',''), "_compressed")
            elif path_var == self.input_pdf_path:
                self._suggest_output_path(self.output_pdf_path, filepath, ".pdf", "_compressed")


    def _save_file(self, path_var, input_path_var, title, filetypes, suffix):
        initial_dir = ""
        initial_file = ""
        input_path = input_path_var.get()

        if input_path:
            initial_dir = os.path.dirname(input_path)
            base, ext = os.path.splitext(os.path.basename(input_path))
            # Ensure the suggested extension matches the first filetype
            suggested_ext = filetypes[0][1].split(';')[0].replace('*', '') # e.g. .jpg or .pdf
            initial_file = f"{base}{suffix}{suggested_ext}"
        
        filepath = tkinter.filedialog.asksaveasfilename(
            title=title,
            filetypes=filetypes,
            defaultextension=filetypes[0][1].split(';')[0].replace('*', ''), # e.g. .jpg or .pdf
            initialdir=initial_dir if initial_dir else os.getcwd(),
            initialfile=initial_file if initial_file else f"output{suffix}{filetypes[0][1].split(';')[0].replace('*', '')}"
        )
        if filepath:
            path_var.set(filepath)

    def _suggest_output_path(self, output_path_var, input_filepath, default_ext, suffix):
        if input_filepath:
            directory = os.path.dirname(input_filepath)
            base, input_ext = os.path.splitext(os.path.basename(input_filepath))
            # Use default_ext if it's for image (could be jpg from png or vice versa), otherwise use input_ext for PDF
            output_filename = f"{base}{suffix}{default_ext if default_ext else input_ext}"
            output_path_var.set(os.path.join(directory, output_filename))


    def _toggle_buttons_and_progress(self, enable, is_pdf_tab=False):
        if enable:
            self.compress_image_button.configure(state=customtkinter.NORMAL)
            self.compress_pdf_button.configure(state=customtkinter.NORMAL)
            self.progress_bar.grid_forget() # Hide progress bar
            self.progress_bar.stop()
        else:
            self.compress_image_button.configure(state=customtkinter.DISABLED)
            self.compress_pdf_button.configure(state=customtkinter.DISABLED)
            self.progress_bar.grid(row=1, column=0, padx=20, pady=(5,5), sticky="ew")
            self.progress_bar.start()


    # --- Image Compression Logic ---
    def _start_image_compression(self):
        input_p = self.input_image_path.get()
        output_p = self.output_image_path.get()
        quality = self.quality_slider_var.get()

        if not input_p or not output_p:
            tkinter.messagebox.showerror("Error", "Silakan pilih file input dan output untuk gambar.")
            return

        self._toggle_buttons_and_progress(False)
        self._log_status(f"Memulai kompresi gambar: {input_p}...")
        
        # Run in a thread
        thread = threading.Thread(target=self._actual_compress_image, args=(input_p, output_p, quality))
        thread.daemon = True # Allows main program to exit even if threads are running
        thread.start()

    def _actual_compress_image(self, input_path, output_path, quality):
        try:
            img = Image.open(input_path)
            # Pastikan direktori output ada
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Convert to RGB if PNG with RGBA to save as JPG
            if output_path.lower().endswith(".jpg") or output_path.lower().endswith(".jpeg"):
                if img.mode == 'RGBA' or img.mode == 'P': # P is for palette-based like GIF, some PNGs
                    img = img.convert('RGB')
            
            img.save(output_path, optimize=True, quality=quality)
            self.after(0, self._log_status, f"✅ Gambar berhasil dikompres ke: {output_path}")
        except FileNotFoundError:
            self.after(0, self._log_status, f"❌ Gagal: File input tidak ditemukan - {input_path}")
            self.after(0, tkinter.messagebox.showerror, "Error", f"File input tidak ditemukan: {input_path}")
        except Exception as e:
            self.after(0, self._log_status, f"❌ Gagal kompres gambar: {e}")
            self.after(0, tkinter.messagebox.showerror, "Error Kompresi", f"Gagal kompres gambar: {e}")
        finally:
            self.after(0, self._toggle_buttons_and_progress, True)


    # --- PDF Compression Logic ---
    def _start_pdf_compression(self):
        input_p = self.input_pdf_path.get()
        output_p = self.output_pdf_path.get()

        if not input_p or not output_p:
            tkinter.messagebox.showerror("Error", "Silakan pilih file input dan output untuk PDF.")
            return
        
        self._toggle_buttons_and_progress(False, is_pdf_tab=True)
        self._log_status(f"Memulai kompresi PDF: {input_p}...")
        
        # Run in a thread
        thread = threading.Thread(target=self._actual_compress_pdf, args=(input_p, output_p))
        thread.daemon = True
        thread.start()

    def _actual_compress_pdf(self, input_path, output_path):
        try:
            # Pastikan direktori output ada
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Periksa apakah Ghostscript ada
            try:
                subprocess.run(["gs", "--version"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            except (FileNotFoundError, subprocess.CalledProcessError):
                 self.after(0, self._log_status, "❌ Error: Ghostscript (gs) tidak ditemukan. Pastikan sudah terinstal dan ada di PATH.")
                 self.after(0, tkinter.messagebox.showerror, "Error Ghostscript", "Ghostscript (gs) tidak ditemukan. Pastikan sudah terinstal dan ada di PATH sistem Anda.")
                 return # Jangan lanjutkan jika gs tidak ada

            command = [
                "gs",
                "-sDEVICE=pdfwrite",
                "-dCompatibilityLevel=1.4",
                "-dPDFSETTINGS=/screen", # Pilihan: /ebook, /printer, /prepress, /default
                "-dNOPAUSE",
                "-dQUIET",
                "-dBATCH",
                f"-sOutputFile={output_path}",
                input_path
            ]
            subprocess.run(command, check=True)
            self.after(0, self._log_status, f"✅ PDF berhasil dikompres ke: {output_path}")
        except subprocess.CalledProcessError as e:
            self.after(0, self._log_status, f"❌ Gagal kompres PDF (Ghostscript error): {e}")
            self.after(0, tkinter.messagebox.showerror, "Error Ghostscript", f"Proses Ghostscript gagal: {e}")
        except FileNotFoundError: # Untuk kasus gs tidak ada di PATH
            self.after(0, self._log_status, "❌ Error: Ghostscript (gs) tidak ditemukan. Pastikan sudah terinstal dan ada di PATH.")
            self.after(0, tkinter.messagebox.showerror, "Error Ghostscript", "Ghostscript (gs) tidak ditemukan. Pastikan sudah terinstal dan ada di PATH sistem Anda.")
        except Exception as e:
            self.after(0, self._log_status, f"❌ Gagal kompres PDF: {e}")
            self.after(0, tkinter.messagebox.showerror, "Error Kompresi", f"Gagal kompres PDF: {e}")
        finally:
            self.after(0, self._toggle_buttons_and_progress, True, is_pdf_tab=True)


if __name__ == "__main__":
    app = FileCompressorApp()
    app.mainloop()
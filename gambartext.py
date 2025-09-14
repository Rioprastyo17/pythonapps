import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
import pytesseract
import cv2
from PIL import Image, ImageTk # Untuk menampilkan gambar (opsional)

# Jika Tesseract tidak ada di PATH Anda, uncomment dan set path di bawah ini
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe' # Contoh untuk Windows
# pytesseract.pytesseract.tesseract_cmd = r'/usr/bin/tesseract' # Contoh untuk Linux

customtkinter.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
customtkinter.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"


class ImageToTextApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        # Configure window
        self.title("Image to Text OCR")
        self.geometry(f"{800}x{600}")

        # Configure grid layout (2x2 content area + 1 row for image display)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=0) # Row for controls
        self.grid_rowconfigure(1, weight=0) # Row for image display (optional)
        self.grid_rowconfigure(2, weight=1) # Row for textbox

        self.image_path = None
        self.selected_image_pil = None # Untuk menyimpan PIL image untuk display

        # --- Top Frame for Controls ---
        self.controls_frame = customtkinter.CTkFrame(self)
        self.controls_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="ew")
        self.controls_frame.grid_columnconfigure(0, weight=0) # Select button
        self.controls_frame.grid_columnconfigure(1, weight=1) # Path label
        self.controls_frame.grid_columnconfigure(2, weight=0) # Language menu
        self.controls_frame.grid_columnconfigure(3, weight=0) # Process button

        # Select Image Button
        self.select_image_button = customtkinter.CTkButton(self.controls_frame, text="Pilih Gambar", command=self.select_image_event)
        self.select_image_button.grid(row=0, column=0, padx=(10,5), pady=10)

        # Image Path Label
        self.image_path_label = customtkinter.CTkLabel(self.controls_frame, text="Belum ada gambar dipilih", anchor="w")
        self.image_path_label.grid(row=0, column=1, padx=5, pady=10, sticky="ew")

        # Language Option Menu
        self.language_label = customtkinter.CTkLabel(self.controls_frame, text="Bahasa OCR:")
        self.language_label.grid(row=0, column=2, padx=(10,5), pady=10)
        self.language_options = ["Indonesia (ind)", "Inggris (eng)"]
        self.language_var = customtkinter.StringVar(value=self.language_options[0])
        self.language_menu = customtkinter.CTkOptionMenu(self.controls_frame, variable=self.language_var, values=self.language_options)
        self.language_menu.grid(row=0, column=3, padx=(0,5), pady=10)
        
        # Process Button
        self.process_button = customtkinter.CTkButton(self.controls_frame, text="Proses ke Teks", command=self.process_image_event)
        self.process_button.grid(row=0, column=4, padx=(5,10), pady=10)

        # --- Image Display Frame (Opsional) ---
        self.image_display_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        self.image_display_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        # Anda bisa menambahkan CTkLabel di sini untuk menampilkan gambar jika diinginkan
        # Misalnya: self.image_label = customtkinter.CTkLabel(self.image_display_frame, text="")
        # self.image_label.pack(pady=10)
        # Untuk sekarang, frame ini kosong, bisa diisi nanti jika ingin display gambar

        # --- Textbox for OCR Result ---
        self.textbox = customtkinter.CTkTextbox(self, width=250)
        self.textbox.grid(row=2, column=0, columnspan=2, padx=20, pady=(10, 20), sticky="nsew")
        self.textbox.insert("0.0", "Hasil OCR akan ditampilkan di sini...\n")

    def select_image_event(self):
        filetypes = (
            ('File Gambar', '*.png *.jpg *.jpeg *.bmp *.tiff'),
            ('Semua File', '*.*')
        )
        filepath = tkinter.filedialog.askopenfilename(title="Pilih file gambar", filetypes=filetypes)
        if filepath:
            self.image_path = filepath
            self.image_path_label.configure(text=filepath)
            self.textbox.delete("0.0", "end") # Hapus teks lama
            self.textbox.insert("0.0", f"Gambar dipilih: {filepath}\nSilakan klik 'Proses ke Teks'.\n")
            
            # Opsional: Muat dan tampilkan gambar
            try:
                # Hapus image label lama jika ada
                for widget in self.image_display_frame.winfo_children():
                    widget.destroy()

                self.selected_image_pil = Image.open(filepath)
                # Resize gambar agar pas di display (contoh: lebar maks 300px)
                max_width = 300
                img_width, img_height = self.selected_image_pil.size
                if img_width > max_width:
                    ratio = max_width / img_width
                    new_height = int(img_height * ratio)
                    self.selected_image_pil = self.selected_image_pil.resize((max_width, new_height), Image.LANCZOS)

                ctk_image = customtkinter.CTkImage(light_image=self.selected_image_pil,
                                                   dark_image=self.selected_image_pil,
                                                   size=self.selected_image_pil.size)
                
                image_label = customtkinter.CTkLabel(self.image_display_frame, image=ctk_image, text="")
                image_label.pack(pady=10)

            except Exception as e:
                self.textbox.insert("end", f"\nError saat menampilkan gambar: {e}\n")
                print(f"Error displaying image: {e}")
        else:
            self.image_path_label.configure(text="Belum ada gambar dipilih")
            self.image_path = None

    def process_image_event(self):
        if not self.image_path:
            tkinter.messagebox.showerror("Error", "Silakan pilih gambar terlebih dahulu!")
            return

        self.textbox.delete("0.0", "end")
        self.textbox.insert("0.0", f"Memproses gambar: {self.image_path}...\n")
        self.update_idletasks() # Update GUI sebelum proses berat

        try:
            # Baca gambar
            image = cv2.imread(self.image_path)
            if image is None:
                tkinter.messagebox.showerror("Error", f"Tidak dapat membaca file gambar: {self.image_path}")
                self.textbox.insert("end", "Gagal membaca file gambar.\n")
                return

            # Ubah ke grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Terapkan threshold
            gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
            
            # Dapatkan kode bahasa dari pilihan menu
            selected_lang_option = self.language_var.get() # e.g., "Indonesia (ind)"
            lang_code = selected_lang_option.split('(')[-1].replace(')', '') # e.g., "ind"

            # Gunakan pytesseract untuk ekstraksi teks
            self.textbox.insert("end", f"Ekstraksi teks dengan bahasa: {lang_code}...\n")
            self.update_idletasks()

            text = pytesseract.image_to_string(gray, lang=lang_code)

            self.textbox.insert("end", "\n=== Hasil OCR ===\n")
            self.textbox.insert("end", text)
            if not text.strip():
                self.textbox.insert("end", "\n(Tidak ada teks terdeteksi atau teks kosong)")

        except pytesseract.TesseractNotFoundError:
            tkinter.messagebox.showerror("Error Tesseract",
                                         "Tesseract tidak ditemukan. Pastikan Tesseract OCR sudah terinstal dan ada di PATH sistem Anda, atau konfigurasikan path-nya dalam skrip.")
            self.textbox.insert("end", "\nError: Tesseract tidak ditemukan. Periksa instalasi Anda.\n")
        except Exception as e:
            tkinter.messagebox.showerror("Error Pemrosesan", f"Terjadi error saat pemrosesan: {e}")
            self.textbox.insert("end", f"\nError: {e}\n")
            print(f"Processing error: {e}")

if __name__ == "__main__":
    app = ImageToTextApp()
    app.mainloop()
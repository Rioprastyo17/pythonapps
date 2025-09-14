import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
import pytesseract
import cv2
import numpy as np
import threading
import re
import os
import json
from datetime import datetime
import pandas as pd
import fitz  # PyMuPDF

# --- Konfigurasi Awal ---
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

class UniversalDataExtractorApp(customtkinter.CTk):
    """
    Aplikasi Universal Data Extractor - Ekstrak data spesifik dari PDF berdasarkan pola yang dicari
    """
    def __init__(self):
        super().__init__()

        self.title("Universal Data Extractor - Cari & Ekstrak Data Spesifik")
        self.geometry("850x700")
        self.minsize(750, 600)

        # --- Variabel ---
        self.pdf_path_var = customtkinter.StringVar(value="Belum ada file PDF yang dipilih")
        self.full_pdf_path = None
        self.search_patterns = []  # Pola pencarian
        self.extracted_data = []   # Data hasil ekstraksi
        
        # --- Konfigurasi Layout ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1) # Baris untuk content_frame (hasil/log)

        # --- Bangun UI ---
        self._create_widgets()
        self._show_examples()

    def _create_widgets(self):
        """Membuat semua widget UI"""
        self._create_file_frame()
        self._create_pattern_frame()
        self._create_action_frame()
        self._create_progress_bar()
        self._create_result_tabs()

    def _create_file_frame(self):
        """Frame untuk input file PDF"""
        frame = customtkinter.CTkFrame(self)
        frame.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

        # Pilih PDF
        select_button = customtkinter.CTkButton(frame, text="📁 Pilih PDF", 
                                               command=self._select_pdf_file, width=100,
                                               font=("Arial", 11))
        select_button.grid(row=0, column=0, padx=5, pady=5)

        path_label = customtkinter.CTkLabel(frame, textvariable=self.pdf_path_var, 
                                          anchor="w", font=("Arial", 10))
        path_label.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # Konfigurasi OCR
        config_frame = customtkinter.CTkFrame(frame, fg_color="transparent")
        config_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=2)
        config_frame.grid_columnconfigure((1,3,5), weight=1)

        customtkinter.CTkLabel(config_frame, text="Bahasa:", font=("Arial", 9)).grid(row=0, column=0, padx=2)
        self.ocr_lang_var = customtkinter.StringVar(value="ind+eng")
        lang_combo = customtkinter.CTkComboBox(config_frame, values=["ind+eng", "eng", "ind"], 
                                              variable=self.ocr_lang_var, width=70, font=("Arial", 9))
        lang_combo.grid(row=0, column=1, padx=2)

        customtkinter.CTkLabel(config_frame, text="DPI:", font=("Arial", 9)).grid(row=0, column=2, padx=2)
        self.dpi_var = customtkinter.StringVar(value="300")
        dpi_entry = customtkinter.CTkEntry(config_frame, textvariable=self.dpi_var, width=40, font=("Arial", 9))
        dpi_entry.grid(row=0, column=3, padx=2)

        customtkinter.CTkLabel(config_frame, text="PSM:", font=("Arial", 9)).grid(row=0, column=4, padx=2)
        self.psm_var = customtkinter.StringVar(value="6")
        psm_combo = customtkinter.CTkComboBox(config_frame, values=["1", "3", "6", "11"], 
                                             variable=self.psm_var, width=40, font=("Arial", 9))
        psm_combo.grid(row=0, column=5, padx=2)

    def _create_pattern_frame(self):
        """Frame untuk input pola pencarian"""
        frame = customtkinter.CTkFrame(self)
        frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)

        title_label = customtkinter.CTkLabel(frame, text="🎯 Pola Pencarian Data", 
                                            font=customtkinter.CTkFont(weight="bold", size=12))
        title_label.grid(row=0, column=0, columnspan=2, pady=3)

        # Input pola
        pattern_frame = customtkinter.CTkFrame(frame, fg_color="transparent")
        pattern_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=5, pady=2)
        pattern_frame.grid_columnconfigure(0, weight=1)

        self.pattern_entry = customtkinter.CTkEntry(pattern_frame, 
                                                   placeholder_text="Contoh: 'Nomor Induk PPPK', 'NIP :', 'No\\. Invoice'",
                                                   font=("Arial", 10))
        self.pattern_entry.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self.pattern_entry.bind("<Return>", lambda e: self._add_pattern())

        add_btn = customtkinter.CTkButton(pattern_frame, text="➕ Tambah", width=70, 
                                         command=self._add_pattern, font=("Arial", 9))
        add_btn.grid(row=0, column=1)

        # Daftar pola dengan scroll
        patterns_frame = customtkinter.CTkFrame(frame, fg_color="transparent")
        patterns_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=5, pady=3)
        patterns_frame.grid_columnconfigure(0, weight=1)

        self.patterns_container = customtkinter.CTkScrollableFrame(patterns_frame, height=60)
        self.patterns_container.grid(row=0, column=0, sticky="ew")
        self.patterns_container.grid_columnconfigure(0, weight=1)
        self.pattern_widgets = []

        # Contoh pola
        examples_frame = customtkinter.CTkFrame(frame, fg_color="transparent")
        examples_frame.grid(row=3, column=0, columnspan=2, pady=3)

        customtkinter.CTkLabel(examples_frame, text="💡 Contoh:", font=("Arial", 9)).pack(side="left", padx=2)
        
        example_patterns = [
            ("PPPK", "Nomor Induk PPPK"),
            ("NIP", "NIP[\\s:]*"),
            ("Invoice", "No\\. Invoice")
        ]

        for i, (short, pattern) in enumerate(example_patterns[:2]):
            btn = customtkinter.CTkButton(examples_frame, text=short, width=60, height=20,
                                         command=lambda p=pattern: self._add_example_pattern(p),
                                         font=("Arial", 8))
            btn.pack(side="left", padx=2)

    def _add_pattern(self):
        """Menambah pola pencarian"""
        pattern = self.pattern_entry.get().strip()
        if pattern:
            self._add_pattern_widget(pattern)
            self.pattern_entry.delete(0, "end")

    def _add_example_pattern(self, pattern):
        """Menambah pola contoh"""
        self._add_pattern_widget(pattern)

    def _add_pattern_widget(self, pattern):
        """Menambah widget pola"""
        row_frame = customtkinter.CTkFrame(self.patterns_container, fg_color="transparent")
        row_frame.grid_columnconfigure(0, weight=1)
        row_index = len(self.pattern_widgets)

        # Label pola
        pattern_label = customtkinter.CTkLabel(row_frame, text=pattern, anchor="w", font=("Arial", 9))
        pattern_label.grid(row=0, column=0, padx=3, pady=1, sticky="ew")

        # Tombol hapus
        delete_btn = customtkinter.CTkButton(row_frame, text="❌", width=20, height=18,
                                           command=lambda: self._remove_pattern_widget(row_index),
                                           font=("Arial", 7))
        delete_btn.grid(row=0, column=1, padx=2, pady=1)

        row_frame.grid(row=row_index, column=0, sticky="ew", pady=1)
        self.pattern_widgets.append({
            'frame': row_frame,
            'pattern': pattern,
            'label': pattern_label
        })
        self.search_patterns.append(pattern)

    def _remove_pattern_widget(self, index):
        """Menghapus widget pola"""
        if 0 <= index < len(self.pattern_widgets):
            self.pattern_widgets[index]['frame'].destroy()
            del self.pattern_widgets[index]
            # Perlu menghapus dari akhir ke awal untuk menghindari index shifting
            # atau gunakan cara yang lebih aman seperti ini:
            if index < len(self.search_patterns):
                 del self.search_patterns[index]

    def _create_action_frame(self):
        """Frame untuk tombol aksi"""
        frame = customtkinter.CTkFrame(self)
        frame.grid(row=2, column=0, padx=10, pady=5, sticky="ew")
        frame.grid_columnconfigure((0,1,2), weight=1)

        # Tombol aksi utama
        self.extract_button = customtkinter.CTkButton(frame, text="🔍 Ekstrak Data", 
                                                     command=self._start_extraction,
                                                     height=30, font=customtkinter.CTkFont(weight="bold", size=11))
        self.extract_button.grid(row=0, column=0, padx=3, pady=5, sticky="ew")

        self.save_btn = customtkinter.CTkButton(frame, text="💾 Simpan", 
                                               command=self._save_results, width=70,
                                               font=("Arial", 10))
        self.save_btn.grid(row=0, column=1, padx=3, pady=5)
        self.save_btn.configure(state="disabled") # Awalnya disabled

        self.clear_btn = customtkinter.CTkButton(frame, text="🗑️ Clear", 
                                                command=self._clear_all, width=70,
                                                font=("Arial", 10), fg_color="red")
        self.clear_btn.grid(row=0, column=2, padx=3, pady=5)

        # Opsi
        options_frame = customtkinter.CTkFrame(frame, fg_color="transparent")
        options_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        options_frame.grid_columnconfigure((0,1,2), weight=1)

        self.extract_all_var = customtkinter.BooleanVar(value=True)
        customtkinter.CTkCheckBox(options_frame, text="Semua Halaman", variable=self.extract_all_var,
                                 font=("Arial", 9)).grid(row=0, column=0, padx=10)

        self.case_sensitive_var = customtkinter.BooleanVar(value=False)
        customtkinter.CTkCheckBox(options_frame, text="Case Sensitive", variable=self.case_sensitive_var,
                                 font=("Arial", 9)).grid(row=0, column=1, padx=10)
        
        # Opsi orientasi data
        self.data_orientation_var = customtkinter.StringVar(value="kolom")
        orientation_frame = customtkinter.CTkFrame(options_frame, fg_color="transparent")
        orientation_frame.grid(row=0, column=2, padx=10)
        customtkinter.CTkLabel(orientation_frame, text="Orientasi Data:", font=("Arial", 9)).pack(side="left")
        orientation_combo = customtkinter.CTkComboBox(
            orientation_frame, 
            values=["kolom", "baris"], 
            variable=self.data_orientation_var, 
            width=80, 
            font=("Arial", 9),
            dropdown_font=("Arial", 9)
        )
        orientation_combo.pack(side="left", padx=(5,0))

    def _create_progress_bar(self):
        """Progress bar"""
        self.progress_bar = customtkinter.CTkProgressBar(self)
        self.progress_bar.grid_remove() # Awalnya disembunyikan

    def _create_result_tabs(self):
        """Frame dengan tab untuk hasil dan log"""
        # Frame utama untuk tab
        self.tab_frame_container = customtkinter.CTkFrame(self)
        self.tab_frame_container.grid(row=3, column=0, padx=10, pady=5, sticky="nsew")
        self.tab_frame_container.grid_columnconfigure(0, weight=1)
        self.tab_frame_container.grid_rowconfigure(1, weight=1)

        # Tab control
        tab_frame = customtkinter.CTkFrame(self.tab_frame_container, fg_color="transparent")
        tab_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=2)
        tab_frame.grid_columnconfigure((0,1), weight=1)

        self.tab_buttons = {}
        self.current_tab = "result"
        
        # Tombol tab
        result_btn = customtkinter.CTkButton(tab_frame, text="📊 Hasil", width=60, height=22,
                                           command=lambda: self._switch_tab("result"),
                                           font=("Arial", 9))
        result_btn.grid(row=0, column=0, padx=2)
        self.tab_buttons["result"] = result_btn

        log_btn = customtkinter.CTkButton(tab_frame, text="📝 Log", width=60, height=22,
                                         command=lambda: self._switch_tab("log"),
                                         font=("Arial", 9))
        log_btn.grid(row=0, column=1, padx=2)
        self.tab_buttons["log"] = log_btn

        # Content area
        self.content_frame = customtkinter.CTkFrame(self.tab_frame_container, fg_color="transparent")
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=2)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Result textbox
        self.result_textbox = customtkinter.CTkTextbox(self.content_frame, wrap=tkinter.WORD, font=("Consolas", 9))
        self.result_textbox.grid(row=0, column=0, sticky="nsew")
        self.result_textbox.configure(state="disabled")

        # Log textbox (hidden initially)
        self.log_textbox = customtkinter.CTkTextbox(self.content_frame, wrap=tkinter.WORD, font=("Consolas", 9))
        self.log_textbox.grid(row=0, column=0, sticky="nsew")
        self.log_textbox.configure(state="disabled")
        self.log_textbox.grid_remove()

    def _switch_tab(self, tab_id):
        """Switch antar tab"""
        # Hide all
        self.result_textbox.grid_remove()
        self.log_textbox.grid_remove()
        
        # Show selected
        if tab_id == "result":
            self.result_textbox.grid()
        elif tab_id == "log":
            self.log_textbox.grid()
            
        self.current_tab = tab_id

    def _show_examples(self):
        """Menampilkan contoh penggunaan"""
        examples = """
🎯 CONTOH PENGGUNAAN:

1. Pilih file PDF yang ingin diekstrak
2. Tambahkan pola pencarian:
   • "Nomor Induk PPPK" - untuk mencari teks tersebut
   • "NIP[\\s:]*" - untuk mencari NIP dengan format fleksibel
   • "No\\. Invoice" - untuk mencari nomor invoice
3. Pilih orientasi data (kolom/baris)
4. Klik "Ekstrak Data"
5. Lihat hasil di tab "Hasil"
6. Simpan ke Excel/CSV jika perlu

💡 TIPS:
• Gunakan regex untuk pola kompleks
• Tambahkan beberapa pola untuk ekstraksi multi-data
• Case sensitive untuk pencarian yang tepat
• Gunakan orientasi "kolom" untuk data vertikal, "baris" untuk data horizontal
        """
        self._log_message(examples)

    def _select_pdf_file(self):
        """Pilih file PDF"""
        filepath = tkinter.filedialog.askopenfilename(
            title="Pilih File PDF",
            filetypes=[("PDF Files", "*.pdf")]
        )
        if filepath:
            self.full_pdf_path = filepath
            self.pdf_path_var.set(os.path.basename(filepath))
            self._log_message(f"📄 PDF dipilih: {os.path.basename(filepath)}")

    def _log_message(self, message):
        """Tambah pesan ke log"""
        self.log_textbox.configure(state="normal")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_textbox.insert("end", f"[{timestamp}] {message}\n")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")
        # Jika tab log aktif, pastikan scroll ke bawah
        if self.current_tab == "log":
             self.log_textbox.see("end")

    def _update_result_display(self, text):
        """Update tampilan hasil"""
        if self.current_tab == "result":
            self.result_textbox.configure(state="normal")
            self.result_textbox.delete("1.0", "end")
            self.result_textbox.insert("1.0", text)
            self.result_textbox.configure(state="disabled")

    def _toggle_ui(self, is_processing):
        """Toggle UI saat proses berjalan"""
        state = "disabled" if is_processing else "normal"
        self.extract_button.configure(state=state)
        
        # Tombol simpan diaktifkan hanya jika ada data
        save_state = "normal" if (not is_processing and self.extracted_data) else "disabled"
        self.save_btn.configure(state=save_state)
        
        self.clear_btn.configure(state=state)
        
        if is_processing:
            self.extract_button.configure(text="⏳ Memproses...", fg_color="#FF8C00")  # Orange color
            self.progress_bar.grid() # Tampilkan progress bar
            self.progress_bar.set(0)
        else:
            self.extract_button.configure(text="🔍 Ekstrak Data", fg_color=customtkinter.ThemeManager.theme["CTkButton"]["fg_color"]) # Reset ke default
            self.progress_bar.grid_remove() # Sembunyikan progress bar

    def _start_extraction(self):
        """Mulai proses ekstraksi"""
        if not self.full_pdf_path:
            tkinter.messagebox.showerror("Error", "Silakan pilih file PDF terlebih dahulu.")
            return

        if not self.search_patterns:
            tkinter.messagebox.showwarning("Peringatan", "Silakan tambahkan pola pencarian.")
            return

        self._toggle_ui(is_processing=True)
        self.extracted_data = []

        extraction_thread = threading.Thread(
            target=self._perform_extraction,
            daemon=True
        )
        extraction_thread.start()

    def _perform_extraction(self):
        """Proses ekstraksi data dari PDF"""
        try:
            self._log_message("🔄 Memulai ekstraksi data...")
            
            pdf_document = fitz.open(self.full_pdf_path)
            num_pages = len(pdf_document)
            self._log_message(f"📄 Membuka PDF ({num_pages} halaman)")

            all_results = []
            case_sensitive = self.case_sensitive_var.get()

            # Proses setiap halaman
            for page_num in range(num_pages):
                current_page = page_num + 1
                self._log_message(f"--- 📄 Halaman {current_page}/{num_pages} ---")
                
                # Update progress bar
                progress = current_page / num_pages
                self.after(0, self.progress_bar.set, progress)

                page = pdf_document.load_page(page_num)

                # Konversi ke gambar
                try:
                    dpi = int(self.dpi_var.get())
                except ValueError:
                    dpi = 300
                
                pix = page.get_pixmap(dpi=dpi)
                img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                
                if img_np.shape[2] == 4:
                    img_cv = cv2.cvtColor(img_np, cv2.COLOR_BGRA2BGR)
                else:
                    img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

                # Pra-pemrosesan
                gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                _, processed_img = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

                # OCR
                try:
                    psm = int(self.psm_var.get())
                except ValueError:
                    psm = 6
                
                ocr_config = f'--psm {psm}'
                full_text = pytesseract.image_to_string(processed_img, 
                                                       lang=self.ocr_lang_var.get(), 
                                                       config=ocr_config)

                # Ekstraksi berdasarkan pola
                page_results = {"Halaman": current_page, "File": os.path.basename(self.full_pdf_path)}
                
                for pattern in self.search_patterns:
                    extracted_data = self._extract_by_pattern(pattern, full_text, case_sensitive)
                    if extracted_data and extracted_data != "Tidak ditemukan":
                        # Gunakan nama pola sebagai key (bersihkan karakter khusus)
                        clean_key = re.sub(r'[^\w\s]', '_', pattern)[:20]  # Batasi panjang
                        page_results[clean_key] = extracted_data

                if len(page_results) > 2:  # Ada data selain halaman dan file
                    all_results.append(page_results)
                    self._log_message(f"✅ Halaman {current_page}: {len(page_results)-2} data ditemukan")

            pdf_document.close()
            self.extracted_data = all_results
            
            # Tampilkan hasil
            self._display_results()
            
            self._log_message(f"✅ Ekstraksi selesai! {len(all_results)} halaman dengan data ditemukan.")
            
        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            error_message = f"❌ GAGAL: {str(e)}"
            self.after(0, self._log_message, error_message)
            self.after(0, self._log_message, f"Details: {error_traceback}")
            self.after(0, tkinter.messagebox.showerror, "Error", error_message)
        finally:
            self.after(0, self._toggle_ui, False)

    def _extract_by_pattern(self, pattern, text, case_sensitive=False):
        """Ekstrak data berdasarkan pola regex"""
        try:
            # Bangun regex pattern
            flags = 0 if case_sensitive else re.IGNORECASE
            
            # Cari baris yang mengandung pattern
            lines = text.split('\n')
            results = []
            
            for line in lines:
                line = line.strip()
                if re.search(pattern, line, flags):
                    # Ekstrak data setelah pattern (jika ada)
                    extracted = self._extract_data_after_pattern(pattern, line, flags)
                    if extracted:
                        results.append(extracted)
                    else:
                        # Jika tidak bisa ekstrak, ambil seluruh baris
                        results.append(line)
            
            return results if results else "Tidak ditemukan"
            
        except Exception as e:
            return f"Error: {str(e)}"

    def _extract_data_after_pattern(self, pattern, line, flags):
        """Ekstrak data setelah pola ditemukan"""
        try:
            # Cari posisi pattern dalam line
            match = re.search(pattern, line, flags)
            if match:
                # Ambil teks setelah pattern
                start_pos = match.end()
                remaining_text = line[start_pos:].strip()
                
                # Bersihkan karakter umum
                remaining_text = re.sub(r'^[:\s]*', '', remaining_text)  # Hapus : dan spasi di awal
                remaining_text = re.sub(r'[\r\n]+$', '', remaining_text)  # Hapus newline di akhir
                
                # Jika ada data setelah pattern, kembalikan
                if remaining_text:
                    # Coba ekstrak data spesifik (angka, NIP, dll)
                    specific_data = self._extract_specific_data(remaining_text)
                    return specific_data if specific_data else remaining_text
                    
            return None
        except Exception as e:
            # Opsional: log error spesifik ekstraksi
            # self._log_message(f"Debug: Error in _extract_data_after_pattern: {e}")
            return None

    def _extract_specific_data(self, text):
        """Ekstrak data spesifik seperti NIP, nomor, dll"""
        # Pola untuk NIP/NIK/PPPK ID (angka panjang)
        nip_pattern = r'\b\d{16,18}\b'
        nip_match = re.search(nip_pattern, text)
        if nip_match:
            return nip_match.group()
            
        # Pola untuk nomor dengan format tertentu
        formatted_number = r'\b[A-Z0-9]+[-/][A-Z0-9]+[-/][A-Z0-9]+\b'
        formatted_match = re.search(formatted_number, text, re.IGNORECASE)
        if formatted_match:
            return formatted_match.group()
            
        return None

    def _display_results(self):
        """Tampilkan hasil ekstraksi dalam format kolom atau baris"""
        orientation = self.data_orientation_var.get()
        
        if not self.extracted_data:
            result_text = "❌ Tidak ada data yang ditemukan sesuai pola pencarian."
        else:
            if orientation == "kolom":
                result_text = self._display_results_column()
            else:  # baris
                result_text = self._display_results_row()
        
        self.after(0, self._update_result_display, result_text)

    def _display_results_column(self):
        """Tampilkan hasil ekstraksi dalam format kolom (vertikal)"""
        result_text = "📊 HASIL EKSTRAKSI DATA (FORMAT KOLOM):\n" + "="*60 + "\n\n"
        
        # Buat dictionary untuk menyimpan data per pola
        pattern_data = {}
        
        # Kumpulkan semua data berdasarkan pola
        for page_data in self.extracted_data:
            for key, value in page_data.items():
                if key not in ["Halaman", "File"]:
                    if key not in pattern_data:
                        pattern_data[key] = []
                    if isinstance(value, list):
                        pattern_data[key].extend(value)
                    else:
                        pattern_data[key].append(str(value)) # Pastikan string
        
        # Tampilkan data dalam format kolom
        for pattern_name, data_list in pattern_data.items():
            result_text += f"📋 {pattern_name}:\n"
            result_text += "-" * 40 + "\n"
            for i, data in enumerate(data_list, 1):
                result_text += f"{i:2d}. {data}\n"
            result_text += "\n"
        
        # Tampilkan statistik
        result_text += "="*60 + "\n"
        result_text += "📈 STATISTIK:\n"
        for pattern_name, data_list in pattern_data.items():
            result_text += f"• {pattern_name}: {len(data_list)} data ditemukan\n"
        result_text += f"• Total halaman diproses: {len(self.extracted_data)}\n"
        
        return result_text

    def _display_results_row(self):
        """Tampilkan hasil ekstraksi dalam format baris (horizontal)"""
        result_text = "📊 HASIL EKSTRAKSI DATA (FORMAT BARIS):\n" + "="*80 + "\n\n"
        
        # Header
        headers = ["Halaman", "File"]
        pattern_names = []
        
        # Kumpulkan semua nama pola
        for page_data in self.extracted_data:
            for key in page_data.keys():
                if key not in headers and key not in pattern_names:
                    pattern_names.append(key)
        
        headers.extend(pattern_names)
        
        # Buat format string untuk header
        header_line = " | ".join(f"{h:<15}" for h in headers[:2])  # Halaman, File
        header_line += " | " + " | ".join(f"{h:<20}" for h in headers[2:])  # Pola
        result_text += header_line + "\n"
        result_text += "-" * len(header_line) + "\n"
        
        # Isi data
        for page_data in self.extracted_data:
            row_data = []
            for header in headers:
                value = page_data.get(header, "")
                if isinstance(value, list):
                    # Gabungkan list menjadi string
                    value = "; ".join(str(v) for v in value)
                row_data.append(str(value)[:15] if header in ["Halaman", "File"] else str(value)[:20])
            
            # Buat format string untuk baris
            row_line = " | ".join(f"{row_data[i]:<15}" for i in range(2))  # Halaman, File
            row_line += " | " + " | ".join(f"{row_data[i]:<20}" for i in range(2, len(row_data)))  # Pola
            result_text += row_line + "\n"
        
        # Tampilkan statistik
        result_text += "\n" + "="*80 + "\n"
        result_text += "📈 STATISTIK:\n"
        
        # Hitung jumlah data per pola
        pattern_counts = {}
        for page_data in self.extracted_data:
            for key, value in page_data.items():
                if key not in ["Halaman", "File"]:
                    if key not in pattern_counts:
                        pattern_counts[key] = 0
                    if isinstance(value, list):
                        pattern_counts[key] += len(value)
                    else:
                        pattern_counts[key] += 1
                        
        for pattern_name, count in pattern_counts.items():
            result_text += f"• {pattern_name}: {count} data ditemukan\n"
        result_text += f"• Total halaman diproses: {len(self.extracted_data)}\n"
        
        return result_text

    def _save_results(self):
        """Simpan hasil ekstraksi"""
        if not self.extracted_data:
            tkinter.messagebox.showwarning("Peringatan", "Tidak ada data untuk disimpan.")
            return

        try:
            orientation = self.data_orientation_var.get()
            
            if orientation == "kolom":
                # Format data untuk Excel/CSV - satu kolom per pola pencarian
                formatted_data = []
                
                # Buat dictionary untuk menyimpan data per pola
                pattern_data = {}
                
                # Kumpulkan semua data berdasarkan pola
                for page_data in self.extracted_data:
                    for key, value in page_data.items():
                        if key not in ["Halaman", "File"]:
                            if key not in pattern_data:
                                pattern_data[key] = []
                            if isinstance(value, list):
                                # Flatten list jika diperlukan
                                for item in value:
                                    pattern_data[key].append(str(item)) # Pastikan string
                            else:
                                pattern_data[key].append(str(value)) # Pastikan string
                
                # Tentukan panjang maksimum untuk padding
                max_length = max(len(data_list) for data_list in pattern_data.values()) if pattern_data else 0
                
                # Buat baris data
                for i in range(max_length):
                    row = {}
                    for pattern_name, data_list in pattern_data.items():
                        if i < len(data_list):
                            row[pattern_name] = data_list[i]
                        else:
                            row[pattern_name] = ""
                    formatted_data.append(row)
                
                df = pd.DataFrame(formatted_data)
                
            else:  # baris
                # Format data untuk Excel/CSV - satu baris per halaman
                formatted_data = []
                
                for page_data in self.extracted_data:
                    row = {}
                    for key, value in page_data.items():
                        if isinstance(value, list):
                            # Gabungkan list menjadi string
                            row[key] = "; ".join(str(v) for v in value)
                        else:
                            row[key] = str(value)
                    formatted_data.append(row)
                
                df = pd.DataFrame(formatted_data)
            
            # Nama file default
            base_name = os.path.splitext(os.path.basename(self.full_pdf_path))[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"{base_name}_ekstrak_{timestamp}"

            save_path = tkinter.filedialog.asksaveasfilename(
                title="Simpan Hasil Ekstraksi",
                initialfile=default_filename,
                defaultextension=".xlsx",
                filetypes=[
                    ("Excel Files", "*.xlsx"), 
                    ("CSV Files", "*.csv"), 
                    ("JSON Files", "*.json")
                ]
            )

            if save_path:
                ext = os.path.splitext(save_path)[1].lower()
                
                if ext == '.xlsx':
                    df.to_excel(save_path, index=False)
                elif ext == '.csv':
                    df.to_csv(save_path, index=False, encoding='utf-8')
                elif ext == '.json':
                    df.to_json(save_path, orient='records', indent=2, force_ascii=False)
                
                self._log_message(f"✅ Data disimpan ke: {save_path}")
                tkinter.messagebox.showinfo("Sukses", f"Data berhasil disimpan!\n{save_path}")
                
        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            error_message = f"❌ Gagal menyimpan: {str(e)}"
            self._log_message(error_message)
            self._log_message(f"Details: {error_traceback}")
            tkinter.messagebox.showerror("Error", error_message)

    def _clear_all(self):
        """Bersihkan semua data"""
        if tkinter.messagebox.askyesno("Konfirmasi", "Bersihkan semua data?"):
            # Bersihkan pola
            for widget in self.pattern_widgets[:]:
                widget['frame'].destroy()
            self.pattern_widgets.clear()
            self.search_patterns.clear()
            
            # Reset file
            self.full_pdf_path = None
            self.pdf_path_var.set("Belum ada file PDF yang dipilih")
            
            # Bersihkan hasil
            self.extracted_data = []
            self._update_result_display("")
            
            # Bersihkan log
            self.log_textbox.configure(state="normal")
            self.log_textbox.delete("1.0", "end")
            self.log_textbox.configure(state="disabled")
            
            self._log_message("🗑️ Semua data telah dibersihkan")
            self._show_examples() # Tampilkan contoh lagi

if __name__ == "__main__":
    app = UniversalDataExtractorApp()
    app.mainloop()

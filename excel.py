import customtkinter as ctk
from tkinter import filedialog, messagebox
import pandas as pd
import ollama
import threading
import io
import json
import os
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import ast
import sys
import traceback
# --- Konfigurasi Dasar ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ExcelAIApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        # --- Konfigurasi Window Utama ---
        self.title("Excel AI Assistant Pro (Copilot-like)")
        self.geometry("1200x850")
        self.minsize(1000, 700)
        # --- Variabel Internal ---
        self.dataframe = None
        self.file_path = ""
        self.model_name = 'phi3:mini'
        self.history = []  # Riwayat perintah dan hasil
        self.undo_stack = []  # Untuk undo
        self.current_view = "overview"  # "overview", "details", "visual"
        self.analysis_cache = {}  # Untuk menyimpan hasil analisis
        self.chat_history = []  # Untuk chat history
        self.is_chat_mode = False
        self.ai_request_cancelled = False  # Untuk cancel request
        self.ai_request_active = False  # Untuk tracking request aktif
        self.ai_timeout = 180  # Default 3 menit, bisa diatur
        self.debug_mode = False  # Mode debugging
        # --- Layout Utama menggunakan .grid() ---
        self.grid_columnconfigure(0, weight=1)
        # Gunakan weight=0 untuk semua baris kecuali yang membutuhkan ekspansi (content)
        # Ini membantu kontrol posisi widget yang lebih pasti
        self.grid_rowconfigure(0, weight=0) # Top Frame
        self.grid_rowconfigure(1, weight=0) # Prompt Frame
        self.grid_rowconfigure(2, weight=1) # Visual/Content Frame (ekspansi vertikal)
        self.grid_rowconfigure(3, weight=0) # Console Frame
        self.grid_rowconfigure(4, weight=0) # Chat Frame (tidak ekspansi otomatis)
        self.grid_rowconfigure(5, weight=0) # Status Bar
        # --- Frame untuk Kontrol Atas ---
        self.top_frame = ctk.CTkFrame(self)
        self.top_frame.grid(row=0, column=0, padx=10, pady=10, sticky="ew")
        self.top_frame.grid_columnconfigure(1, weight=1)
        self.load_button = ctk.CTkButton(self.top_frame, text="1. Muat File Excel", command=self.load_excel)
        self.load_button.grid(row=0, column=0, padx=10, pady=10)
        self.file_label = ctk.CTkLabel(self.top_frame, text="File belum dimuat", anchor="w")
        self.file_label.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.save_button = ctk.CTkButton(self.top_frame, text="4. Simpan Hasil", command=self.save_excel, state="disabled")
        self.save_button.grid(row=0, column=2, padx=10, pady=10)
        self.undo_button = ctk.CTkButton(self.top_frame, text="↩️ Undo", command=self.undo_action, state="disabled")
        self.undo_button.grid(row=0, column=3, padx=10, pady=10)
        self.clear_button = ctk.CTkButton(self.top_frame, text="🗑️ Bersihkan", command=self.clear_all, state="disabled")
        self.clear_button.grid(row=0, column=4, padx=10, pady=10)
        self.model_selector = ctk.CTkComboBox(self.top_frame, values=["phi3:mini", "llama2", "mistral", "gemma:2b"])
        self.model_selector.set(self.model_name)
        self.model_selector.grid(row=0, column=5, padx=10, pady=10)
        self.model_selector.bind("<<ComboboxSelected>>", self.change_model)
        # --- Frame untuk Input Perintah ---
        self.prompt_frame = ctk.CTkFrame(self)
        self.prompt_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        self.prompt_frame.grid_columnconfigure(0, weight=1)
        self.prompt_label = ctk.CTkLabel(self.prompt_frame, text="2. Masukkan Perintah Anda:")
        self.prompt_label.grid(row=0, column=0, columnspan=6, padx=10, pady=(10, 0), sticky="w")
        self.prompt_entry = ctk.CTkEntry(self.prompt_frame, placeholder_text="Contoh: Hitung total penjualan")
        self.prompt_entry.grid(row=1, column=0, padx=10, pady=10, sticky="ew")
        self.prompt_entry.bind("<Return>", lambda event: self.start_execution_thread())
        self.execute_button = ctk.CTkButton(self.prompt_frame, text="3. Jalankan", command=self.start_execution_thread, state="disabled")
        self.execute_button.grid(row=1, column=1, padx=10, pady=10)
        # GANTI teks tombol untuk kejelasan fungsi chat
        self.chat_button = ctk.CTkButton(self.prompt_frame, text="💬 Tanya Data", command=self.toggle_chat_mode, state="disabled")
        self.chat_button.grid(row=1, column=2, padx=10, pady=10)
        self.cancel_button = ctk.CTkButton(self.prompt_frame, text="⏹️ Batal", command=self.cancel_ai_request, state="disabled")
        self.cancel_button.grid(row=1, column=3, padx=10, pady=10)
        # Tombol debug
        self.debug_button = ctk.CTkButton(self.prompt_frame, text="🐛 Debug", command=self.toggle_debug_mode, width=60)
        self.debug_button.grid(row=1, column=4, padx=10, pady=10)
        # Tombol settings untuk timeout
        self.settings_button = ctk.CTkButton(self.prompt_frame, text="⚙️", width=30, command=self.open_settings)
        self.settings_button.grid(row=1, column=5, padx=10, pady=10)
        # --- Frame untuk Visualisasi dan Info ---
        self.visual_frame = ctk.CTkFrame(self)
        self.visual_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.visual_frame.grid_columnconfigure(0, weight=1)
        self.visual_frame.grid_rowconfigure(1, weight=1)
        self.view_tabs = ctk.CTkSegmentedButton(self.visual_frame, values=["Overview", "Details", "Visual"], command=self.change_view)
        self.view_tabs.set("Overview")
        self.view_tabs.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        # Frame untuk konten data (akan berubah sesuai view)
        self.content_frame = ctk.CTkFrame(self.visual_frame)
        self.content_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)
        # Inisialisasi komponen tampilan
        self.data_display = None
        self.plot_frame = None
        self.current_content_widget = None
        # --- Frame untuk Console Output ---
        self.console_frame = ctk.CTkFrame(self)
        self.console_frame.grid(row=3, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.console_frame.grid_rowconfigure(0, weight=1)
        self.console_frame.grid_columnconfigure(0, weight=1)
        self.console_output = ctk.CTkTextbox(self.console_frame, wrap="word")
        self.console_output.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.log_to_console("Selamat datang di Excel AI Assistant Pro!\n1. Muat file Excel Anda untuk memulai.")
        # --- Frame untuk Chat History (Fitur Chatbot Terpisah) ---
        # Frame ini secara khusus didedikasikan untuk interaksi percakapan tentang data
        self.chat_frame = ctk.CTkFrame(self)
        # Inisialisasi dengan grid() tetap, tapi sembunyikan
        self.chat_frame.grid(row=4, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.chat_frame.grid_columnconfigure(0, weight=1)
        self.chat_frame.grid_rowconfigure(0, weight=1)
        self.chat_frame.grid_remove()  # Tersembunyi secara default
        # Menampilkan riwayat percakapan
        self.chat_history_text = ctk.CTkTextbox(self.chat_frame, wrap="word")
        self.chat_history_text.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.chat_history_text.configure(state="disabled")
        # Input untuk pesan chat
        self.chat_input = ctk.CTkEntry(self.chat_frame, placeholder_text="Tanyakan sesuatu tentang data Anda...")
        self.chat_input.grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        self.chat_input.bind("<Return>", lambda event: self.send_chat_message())
        self.send_chat_btn = ctk.CTkButton(self.chat_frame, text="Kirim", command=self.send_chat_message)
        self.send_chat_btn.grid(row=1, column=1, padx=5, pady=5)
        # --- Status Bar ---
        self.status_bar = ctk.CTkLabel(self, text="Siap", anchor="w")
        self.status_bar.grid(row=5, column=0, padx=10, pady=5, sticky="ew")
        # Load session history jika ada
        self.load_session_history()
        # Timer untuk update status
        self.progress_dots = 0
        self.progress_timer = None
        # Load settings
        self.load_settings()

    def toggle_debug_mode(self):
        """Toggle mode debugging"""
        self.debug_mode = not self.debug_mode
        if self.debug_mode:
            self.debug_button.configure(fg_color="red")
            self.log_to_console("Mode DEBUG diaktifkan")
        else:
            self.debug_button.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])
            self.log_to_console("Mode DEBUG dinonaktifkan")

    def open_settings(self):
        """Buka dialog settings"""
        settings_window = ctk.CTkToplevel(self)
        settings_window.title("Pengaturan")
        settings_window.geometry("300x250")
        settings_window.resizable(False, False)
        # Center window
        settings_window.transient(self)
        # Tunda grab_set hingga window benar-benar siap
        def set_modal():
            try:
                settings_window.grab_set()
            except Exception as e:
                pass  # Abaikan error grab jika terjadi
        # Jadwalkan grab_set setelah window siap
        self.after(100, set_modal)
        # Timeout setting
        ctk.CTkLabel(settings_window, text="Timeout AI (detik):").pack(pady=10)
        timeout_var = ctk.StringVar(value=str(self.ai_timeout))
        timeout_entry = ctk.CTkEntry(settings_window, textvariable=timeout_var)
        timeout_entry.pack(pady=5)
        # Debug mode setting
        debug_var = ctk.BooleanVar(value=self.debug_mode)
        debug_checkbox = ctk.CTkCheckBox(settings_window, text="Mode Debug Otomatis", variable=debug_var)
        debug_checkbox.pack(pady=10)
        def save_settings():
            try:
                new_timeout = int(timeout_var.get())
                if new_timeout > 0:
                    self.ai_timeout = new_timeout
                    self.debug_mode = debug_var.get()
                    self.save_settings()
                    settings_window.destroy()
                    self.log_to_console(f"Timeout diatur ke {new_timeout} detik")
                    if self.debug_mode:
                        self.debug_button.configure(fg_color="red")
                    else:
                        self.debug_button.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])
                else:
                    messagebox.showerror("Error", "Timeout harus lebih besar dari 0")
            except ValueError:
                messagebox.showerror("Error", "Masukkan angka yang valid")
        ctk.CTkButton(settings_window, text="Simpan", command=save_settings).pack(pady=20)

    def save_settings(self):
        """Simpan settings ke file"""
        try:
            settings = {
                "ai_timeout": self.ai_timeout,
                "model_name": self.model_name,
                "debug_mode": self.debug_mode
            }
            with open("app_settings.json", "w") as f:
                json.dump(settings, f)
        except Exception as e:
            self.log_to_console(f"Error menyimpan settings: {e}")

    def load_settings(self):
        """Load settings dari file"""
        try:
            if os.path.exists("app_settings.json"):
                with open("app_settings.json", "r") as f:
                    settings = json.load(f)
                    self.ai_timeout = settings.get("ai_timeout", 180)
                    self.model_name = settings.get("model_name", "phi3:mini")
                    self.debug_mode = settings.get("debug_mode", False)
                    self.model_selector.set(self.model_name)
                    if self.debug_mode:
                        self.debug_button.configure(fg_color="red")
        except Exception as e:
            self.log_to_console(f"Error memuat settings: {e}")

    def start_progress_indicator(self):
        """Mulai indikator progress animasi"""
        self.progress_dots = 0
        self.update_progress_indicator()

    def update_progress_indicator(self):
        """Update indikator progress dengan animasi titik"""
        if self.ai_request_active:
            dots = "." * (self.progress_dots % 4)
            self.status_bar.configure(text=f"Memproses{dots}")
            self.progress_dots += 1
            self.progress_timer = self.after(500, self.update_progress_indicator)

    def stop_progress_indicator(self):
        """Hentikan indikator progress"""
        if self.progress_timer:
            self.after_cancel(self.progress_timer)
            self.progress_timer = None

    def change_model(self, event=None):
        """Ubah model AI yang digunakan"""
        self.model_name = self.model_selector.get()
        self.save_settings()
        self.log_to_console(f"Model AI diubah menjadi: {self.model_name}")

    def log_to_console(self, message):
        """Fungsi helper untuk menulis log ke textbox di GUI."""
        try:
            self.console_output.insert("end", f"{message}\n")
            self.console_output.see("end")
            self.console_output.yview_moveto(1.0)
            self.update_idletasks()
        except Exception as e:
            # Abaikan error jika widget sudah dihancurkan
            pass

    def update_status(self, message):
        """Update status bar."""
        try:
            self.status_bar.configure(text=message)
            self.update_idletasks()
        except Exception as e:
            # Abaikan error jika widget sudah dihancurkan
            pass

    def load_session_history(self):
        """Load session history dari file"""
        try:
            if os.path.exists("session_history.json"):
                with open("session_history.json", "r") as f:
                    data = json.load(f)
                    self.history = data.get("commands", [])
                    self.chat_history = data.get("chats", [])
                    self.log_to_console("Riwayat sesi sebelumnya telah dimuat")
        except Exception as e:
            self.log_to_console(f"Gagal memuat riwayat: {e}")

    def save_session_history(self):
        """Simpan session history ke file"""
        try:
            data = {
                "commands": self.history,
                "chats": self.chat_history,
                "timestamp": datetime.now().isoformat()
            }
            with open("session_history.json", "w") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            self.log_to_console(f"Gagal menyimpan riwayat: {e}")

    def load_excel(self):
        """Membuka file dialog untuk memilih dan memuat file Excel."""
        self.file_path = filedialog.askopenfilename(
            title="Pilih File Excel",
            filetypes=(("Excel Files", "*.xlsx *.xls"), ("All files", "*.*"))
        )
        if not self.file_path:
            return
        try:
            self.update_status("Membaca file...")
            self.log_to_console(f"Membaca file: {self.file_path}...")
            self.dataframe = pd.read_excel(self.file_path)
            self.file_label.configure(text=self.file_path.split('/')[-1])
            self.log_to_console("File berhasil dimuat. Data siap dianalisis.")
            self.log_to_console(f"Ukuran Data: {self.dataframe.shape[0]} baris × {self.dataframe.shape[1]} kolom")
            # Tampilkan info kolom numerik untuk referensi
            numeric_cols = self.dataframe.select_dtypes(include=['number']).columns.tolist()
            if numeric_cols:
                self.log_to_console(f"Kolom numerik yang ditemukan: {numeric_cols}")
            self.execute_button.configure(state="normal")
            self.save_button.configure(state="normal")
            self.clear_button.configure(state="normal")
            self.chat_button.configure(state="normal")
            self.undo_button.configure(state="disabled")
            self.refresh_data_display()
            self.update_status("File berhasil dimuat")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat file:\n{e}")
            self.log_to_console(f"Error: Gagal memuat file. {e}")
            self.update_status("Gagal memuat file")

    def clear_content_frame(self):
        """Bersihkan content frame dengan aman"""
        try:
            # Hapus widget yang ada dengan aman
            for widget in list(self.content_frame.winfo_children()):
                if widget != self.view_tabs and hasattr(widget, 'destroy'):
                    try:
                        widget.destroy()
                    except:
                        pass
        except:
            pass

    def refresh_data_display(self):
        """Refresh tampilan data berdasarkan view yang dipilih."""
        if self.dataframe is None:
            return
        # Bersihkan frame konten dengan aman
        self.clear_content_frame()
        if self.current_view == "overview":
            self.data_display = ctk.CTkTextbox(self.content_frame, wrap="word")
            self.data_display.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
            try:
                self.data_display.delete("1.0", "end")
                self.data_display.insert("1.0", "=== OVERVIEW ===\n")
                self.data_display.insert("end", f"Ukuran Data: {self.dataframe.shape[0]} baris × {self.dataframe.shape[1]} kolom\n")
                # Informasi kolom
                self.data_display.insert("end", "=== INFORMASI KOLOM ===\n")
                for col in self.dataframe.columns:
                    dtype = str(self.dataframe[col].dtype)
                    null_count = self.dataframe[col].isnull().sum()
                    self.data_display.insert("end", f"- {col}: {dtype} ({null_count} nilai kosong)\n")
                self.data_display.insert("end", "\n=== DATA PREVIEW ===\n")
                self.data_display.insert("end", self.dataframe.head().to_string())
            except Exception as e:
                self.log_to_console(f"Error menampilkan overview: {e}")
        elif self.current_view == "details":
            self.data_display = ctk.CTkTextbox(self.content_frame, wrap="word")
            self.data_display.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
            try:
                self.data_display.delete("1.0", "end")
                self.data_display.insert("1.0", "=== DETAIL ANALYSIS ===\n")
                # Statistik deskriptif
                numeric_cols = self.dataframe.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    self.data_display.insert("end", "\n=== STATISTIK NUMERIK ===\n")
                    self.data_display.insert("end", self.dataframe[numeric_cols].describe().to_string())
                # Informasi data kategorikal
                cat_cols = self.dataframe.select_dtypes(include=['object']).columns
                if len(cat_cols) > 0:
                    self.data_display.insert("end", "\n=== DATA KATEGORIKAL ===\n")
                    for col in cat_cols[:3]:  # Batasi hanya 3 kolom
                        self.data_display.insert("end", f"\n{col}:\n")
                        self.data_display.insert("end", self.dataframe[col].value_counts().head().to_string())
                # Preview data
                self.data_display.insert("end", "\n=== DATA PREVIEW ===\n")
                self.data_display.insert("end", self.dataframe.head().to_string())
            except Exception as e:
                self.log_to_console(f"Error menampilkan details: {e}")
        elif self.current_view == "visual":
            self.plot_frame = ctk.CTkFrame(self.content_frame)
            self.plot_frame.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
            self.plot_frame.grid_columnconfigure(0, weight=1)
            self.plot_frame.grid_rowconfigure(0, weight=1)
            # Buat visualisasi sederhana
            self.create_visualization()

    def create_visualization(self):
        """Buat visualisasi data"""
        try:
            # Bersihkan frame plot
            for widget in self.plot_frame.winfo_children():
                try:
                    widget.destroy()
                except:
                    pass
            if self.dataframe is None or self.dataframe.empty:
                label = ctk.CTkLabel(self.plot_frame, text="Tidak ada data untuk divisualisasikan")
                label.pack(expand=True)
                return
            # Buat figure matplotlib
            fig = plt.Figure(figsize=(10, 6))
            ax = fig.add_subplot(111)
            # Pilih jenis visualisasi berdasarkan data
            numeric_cols = self.dataframe.select_dtypes(include=['number']).columns
            if len(numeric_cols) >= 2:
                # Scatter plot untuk 2 kolom numerik pertama
                x_col, y_col = numeric_cols[0], numeric_cols[1]
                ax.scatter(self.dataframe[x_col], self.dataframe[y_col], alpha=0.6)
                ax.set_xlabel(x_col)
                ax.set_ylabel(y_col)
                ax.set_title(f'Scatter Plot: {x_col} vs {y_col}')
            elif len(numeric_cols) == 1:
                # Histogram untuk 1 kolom numerik
                col = numeric_cols[0]
                ax.hist(self.dataframe[col].dropna(), bins=20, alpha=0.7)
                ax.set_xlabel(col)
                ax.set_ylabel('Frekuensi')
                ax.set_title(f'Histogram: {col}')
            else:
                # Bar chart untuk data kategorikal
                cat_cols = self.dataframe.select_dtypes(include=['object']).columns
                if len(cat_cols) > 0:
                    col = cat_cols[0]
                    value_counts = self.dataframe[col].value_counts().head(10)
                    ax.bar(range(len(value_counts)), value_counts.values)
                    ax.set_xlabel(col)
                    ax.set_ylabel('Jumlah')
                    ax.set_title(f'Bar Chart: {col}')
                    ax.set_xticks(range(len(value_counts)))
                    ax.set_xticklabels(value_counts.index, rotation=45, ha='right')
                else:
                    ax.text(0.5, 0.5, 'Tidak ada data yang bisa divisualisasikan',
                           ha='center', va='center', transform=ax.transAxes)
            # Tampilkan plot di Tkinter
            canvas = FigureCanvasTkAgg(fig, self.plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
        except Exception as e:
            self.log_to_console(f"Error membuat visualisasi: {e}")

    def change_view(self, view):
        """Ubah tampilan data."""
        self.current_view = view.lower()
        self.refresh_data_display()

    # --- FUNGSI TERKAIT FITUR CHATBOT TERPISAH ---
    def toggle_chat_mode(self):
        """
        Toggle antara mode chat (khusus percakapan tentang data) dan mode normal (input perintah eksekusi).
        Ini adalah fitur terpisah untuk berinteraksi dengan AI secara percakapan tentang data Excel.
        """
        if self.chat_frame.winfo_viewable():
            # Keluar dari mode chat - SEMBUNYIKAN
            self.chat_frame.grid_remove()
            self.chat_button.configure(text="💬 Tanya Data") # Kembalikan teks tombol
            self.is_chat_mode = False
            self.log_to_console("Keluar dari mode chat. Kembali ke mode eksekusi perintah.")
        else:
            # Masuk ke mode chat - TAMPILKAN
            self.chat_frame.grid() # Gunakan grid() untuk menampilkan
            self.chat_button.configure(text="📝 Mode Perintah") # Ubah teks tombol
            self.is_chat_mode = True
            self.refresh_chat_history()
            self.log_to_console("Masuk ke mode chat. Tanyakan hal-hal tentang data Anda.")

    def send_chat_message(self):
        """Kirim pesan chat ke AI."""
        message = self.chat_input.get()
        if not message.strip():
            return
        self.chat_input.delete(0, "end")
        # Tambahkan ke history
        self.chat_history.append({"role": "user", "content": message})
        self.refresh_chat_history()
        # Kirim ke AI
        self.update_status("Mengirim ke AI (Chat)...")
        thread = threading.Thread(target=self.process_chat_message, args=(message,))
        thread.daemon = True
        thread.start()

    def process_chat_message(self, message):
        """
        Proses pesan chat di thread terpisah.
        Ini adalah inti dari fitur chatbot terpisah.
        AI difokuskan untuk memberikan jawaban analitis terhadap data, bukan menghasilkan kode.
        """
        try:
            # Buat prompt khusus untuk analisis percakapan data
            # OPTIMALKAN prompt untuk memandu AI agar tidak menghasilkan kode
            prompt = f"""
            Anda adalah asisten AI yang sangat ahli dalam analisis data Excel.
            Tugas Anda HANYA untuk menjawab pertanyaan pengguna tentang data yang disediakan dengan jelas dan informatif.
            JANGAN pernah menghasilkan atau menyarankan kode Python apapun.
            JANGAN gunakan format markdown untuk kode (seperti ```python atau ```).
            Data yang tersedia (10 baris pertama):
            {self.dataframe.head(10).to_string(index=False)}
            Nama Kolom: {list(self.dataframe.columns)}
            Statistik Deskriptif (Numerik):
            {self.dataframe.describe().to_string() if not self.dataframe.select_dtypes(include=['number']).empty else 'Tidak ada kolom numerik'}
            Pertanyaan Pengguna: "{message}"
            Jawaban Anda (hanya teks, jelas, informatif, dan langsung menjawab pertanyaan):
            """
            self.log_to_console(f"Chat: {message}")
            # Timeout handling dengan threading - lebih lama untuk chat
            start_time = time.time()
            timeout = max(120, self.ai_timeout)  # Minimal 120 detik untuk chat, bisa disesuaikan
            self.ai_request_active = True
            self.start_progress_indicator()
            response = None
            error_occurred = False
            def ai_request():
                nonlocal response, error_occurred
                try:
                    response = ollama.chat(
                        model=self.model_name, # Gunakan model yang sama atau bisa dikonfigurasi terpisah
                        messages=[{'role': 'user', 'content': prompt}]
                    )
                except Exception as e:
                    error_occurred = True
                    self.log_to_console(f"Error dalam chat: {e}")
                finally:
                    self.ai_request_active = False
                    self.stop_progress_indicator()
            # Jalankan request di thread terpisah
            ai_thread = threading.Thread(target=ai_request)
            ai_thread.daemon = True
            ai_thread.start()
            # Tunggu dengan timeout
            while ai_thread.is_alive() and (time.time() - start_time) < timeout:
                time.sleep(0.1)
            if ai_thread.is_alive():
                self.log_to_console(f"Error: Request ke AI timeout ({timeout} detik)")
                self.update_status("Timeout - Chat")
                self.ai_request_active = False
                self.stop_progress_indicator()
                return
            if error_occurred or response is None:
                self.update_status("Error chat")
                self.ai_request_active = False
                self.stop_progress_indicator()
                return
            ai_response = response['message']['content']
            self.chat_history.append({"role": "assistant", "content": ai_response})
            self.refresh_chat_history()
            self.log_to_console(f"AI (Chat): {ai_response}") # Log khusus untuk respons chat
            self.update_status("Siap")
            self.ai_request_active = False
            self.stop_progress_indicator()
        except Exception as e:
            self.log_to_console(f"Error dalam chat: {e}")
            self.update_status("Error chat")
            self.ai_request_active = False
            self.stop_progress_indicator()

    def refresh_chat_history(self):
        """Refresh tampilan chat history."""
        try:
            self.chat_history_text.configure(state="normal")
            self.chat_history_text.delete("1.0", "end")
            for msg in self.chat_history:
                role = msg["role"]
                content = msg["content"]
                self.chat_history_text.insert("end", f"{role.upper()}: {content}\n")
            self.chat_history_text.configure(state="disabled")
            self.chat_history_text.see("end")
        except Exception as e:
            pass # Abaikan error saat refresh

    # --- FUNGSI TERKAIT EKSEKUSI DAN LOGIKA UTAMA ---
    # --- MODIFIKASI: HAPUS KEAMANAN ---
    # Fungsi ini sekarang hanya memeriksa sintaksis dasar, bukan kata kunci berbahaya
    def validate_ai_code(self, code):
        """Validasi kode dari AI untuk sintaksis saja (keamanan dihapus)"""
        # --- MODIFIKASI: HAPUS KEAMANAN ---
        # Daftar kata kunci yang berbahaya DIHAPUS
        # dangerous_keywords = [
        #     'import os', 'import sys', 'import subprocess', '__', 'exec', 'eval',
        #     'open(', 'file(', 'input(', 'raw_input(', 'globals(', 'locals(',
        #     'os.', 'sys.', 'subprocess.', 'shutil.', 'socket.', 'popen',
        #     'system(', 'popen(', '__import__', 'compile', 'getattr', 'setattr',
        #     'delattr', 'hasattr', '__builtins__', '__name__', '__file__',
        #     'execfile', 'reload', '__loader__', '__spec__', '__cached__'
        # ]
        # code_lower = code.lower()
        # for keyword in dangerous_keywords:
        #     if keyword in code_lower:
        #         raise Exception(f"Kode tidak aman: mengandung '{keyword}'")
        
        # Coba parse kode untuk memastikan sintaksis valid
        try:
            ast.parse(code)
        except SyntaxError as e:
            raise Exception(f"Kesalahan sintaksis: {e}")
        return True

    def clean_ai_code(self, code):
        """Membersihkan dan memvalidasi kode dari AI"""
        # Membersihkan karakter yang tidak diinginkan
        code = code.replace("```python", "").replace("```", "").strip()
        # Hapus karakter kontrol yang tidak valid
        code = ''.join(char for char in code if ord(char) >= 32 or char in '\n\t')
        # Pastikan kode tidak kosong
        if not code.strip():
            raise Exception("Kode dari AI kosong atau tidak valid")
        return code

    def validate_output(self, result_df, original_df, operation_type=""):
        """Validasi hasil output untuk memastikan masuk akal"""
        try:
            if result_df is None:
                return False, "Hasil eksekusi menghasilkan None"
            if not isinstance(result_df, pd.DataFrame):
                return False, f"Hasil bukan DataFrame, melainkan {type(result_df)}"
            # Untuk operasi agregasi, hasil biasanya berbeda ukuran
            if "hitung" in operation_type.lower() or "total" in operation_type.lower():
                # Izinkan hasil agregasi
                return True, "OK"
            # Untuk operasi manipulasi data, cek perubahan yang masuk akal
            if len(result_df) != len(original_df):
                # Perubahan jumlah baris - mungkin karena filter/drop
                if abs(len(result_df) - len(original_df)) > len(original_df) * 0.9:
                    return False, f"Perubahan jumlah baris terlalu drastis: {len(original_df)} -> {len(result_df)}"
            return True, "OK"
        except Exception as e:
            return False, f"Error validasi: {str(e)}"

    # --- MODIFIKASI: HAPUS KEAMANAN ---
    # Fungsi ini diubah untuk menggunakan `exec` langsung tanpa sandbox yang ketat
    def safe_exec(self, code, df):
        """Eksekusi kode dengan sandbox yang dikurangi (keamanan dihapus)"""
        try:
            # Bersihkan kode terlebih dahulu
            cleaned_code = self.clean_ai_code(code)
            if self.debug_mode:
                self.log_to_console(f"DEBUG - Kode yang akan dieksekusi:\n---\n{cleaned_code}\n---")
            
            # --- MODIFIKASI: HAPUS KEAMANAN ---
            # Validasi kode untuk sintaksis saja (bukan keamanan)
            self.validate_ai_code(cleaned_code) 
            
            # --- MODIFIKASI: HAPUS KEAMANAN ---
            # Lingkungan eksekusi yang lebih luas (tidak aman)
            # Buat salinan dataframe untuk manipulasi
            df_copy = df.copy() 
            
            # Lingkungan global dan lokal untuk exec
            # Ini memberikan akses ke lebih banyak fungsi dan modul
            exec_globals = {
                '__builtins__': __builtins__, # Akses penuh ke built-ins (BERBAHAYA)
                'pd': pd, # Akses ke pandas
                'plt': plt, # Akses ke matplotlib.pyplot (jika diperlukan)
                # Anda bisa menambahkan modul lain di sini jika AI membutuhkannya
            }
            exec_locals = {
                'df': df_copy # DataFrame yang akan dimanipulasi
            }

            # Simpan ukuran original untuk validasi
            original_shape = df.shape
            
            # --- MODIFIKASI: HAPUS KEAMANAN ---
            # Eksekusi kode langsung tanpa pembatasan ketat
            exec(cleaned_code, exec_globals, exec_locals)
            
            # Kembalikan dataframe yang telah dimodifikasi
            # Periksa apakah 'df' di locals berubah atau tidak
            # Jika tidak, asumsikan hasil ada di 'df' itu sendiri atau variabel baru
            result_df = exec_locals.get('df', df_copy) 
            
            # Validasi hasil
            operation_type = self.prompt_entry.get().strip()
            is_valid, validation_msg = self.validate_output(result_df, df, operation_type)
            if not is_valid:
                raise Exception(f"Hasil tidak valid: {validation_msg}")
            
            if self.debug_mode:
                self.log_to_console(f"DEBUG - Hasil eksekusi: {result_df.shape} shape")
                if hasattr(result_df, 'head'):
                    self.log_to_console(f"DEBUG - Preview hasil:\n{result_df.head().to_string()}")
            
            return result_df
        except SyntaxError as e:
            error_msg = f"Kesalahan sintaksis pada baris {e.lineno}: {e.msg}"
            raise Exception(error_msg)
        except Exception as e:
            # Log traceback untuk debugging
            tb_str = traceback.format_exc()
            if self.debug_mode:
                self.log_to_console(f"DEBUG - Traceback: {tb_str}")
            raise Exception(f"Eksekusi kode gagal: {str(e)}")

    def suggest_alternative_approach(self, user_command):
        """Sarankan pendekatan alternatif untuk perintah yang umum"""
        command_lower = user_command.lower()
        suggestions = {
            "hitung total": "Coba: 'Berapa total penjualan keseluruhan?'",
            "total penjualan": "Coba: 'Hitung jumlah semua nilai penjualan'",
            "rata-rata": "Coba: 'Berapa rata-rata penjualan per transaksi?'",
            "jumlah": "Coba: 'Berapa jumlah total dari kolom penjualan?'",
            "max": "Coba: 'Berapa nilai penjualan tertinggi?'",
            "min": "Coba: 'Berapa nilai penjualan terendah?'"
        }
        for key, suggestion in suggestions.items():
            if key in command_lower:
                return suggestion
        return "Coba gunakan perintah yang lebih spesifik dengan menyebut nama kolom"

    def cancel_ai_request(self):
        """Cancel AI request yang sedang berjalan"""
        self.ai_request_cancelled = True
        self.ai_request_active = False
        self.stop_progress_indicator()
        self.update_status("Request dibatalkan")
        self.log_to_console("Request ke AI dibatalkan oleh pengguna")
        self.execute_button.configure(state="normal", text="3. Jalankan")
        self.cancel_button.configure(state="disabled")

    def start_execution_thread(self):
        """Memulai proses AI di thread terpisah agar GUI tidak freeze."""
        if not self.prompt_entry.get().strip():
            messagebox.showwarning("Peringatan", "Kolom perintah tidak boleh kosong.")
            return
        # Reset flag cancel
        self.ai_request_cancelled = False
        self.ai_request_active = True
        # Simpan status sebelum eksekusi
        if self.dataframe is not None:
            self.undo_stack.append(self.dataframe.copy())
            self.undo_button.configure(state="normal")
        # Menonaktifkan tombol selama proses berjalan
        self.execute_button.configure(state="disabled", text="Memproses...")
        self.cancel_button.configure(state="normal")
        # Mulai indikator progress
        self.start_progress_indicator()
        # Membuat dan menjalankan thread baru
        thread = threading.Thread(target=self.execute_ai_logic)
        thread.daemon = True
        thread.start()

    def execute_ai_logic(self):
        """Logika utama untuk berinteraksi dengan AI. Berjalan di background thread."""
        try:
            user_command = self.prompt_entry.get().strip()
            self.log_to_console(f"Perintah diterima: '{user_command}'")
            self.update_status("Menghubungkan ke AI...")
            # --- Deteksi Perintah Visualisasi ---
            visualization_keywords = ["plot", "grafik", "chart", "visualisasi", "tampilkan grafik"]
            is_visualization_request = any(keyword in user_command.lower() for keyword in visualization_keywords)
            if is_visualization_request:
                self.log_to_console("Perintah terdeteksi sebagai permintaan visualisasi.")
                self.handle_visualization_request(user_command)
                return # Keluar dari execute_ai_logic utama
            # --- Membuat Prompt Cerdas (untuk manipulasi data) ---
            self.log_to_console("Mempersiapkan prompt untuk AI...")
            # Menangkap info data
            buffer = io.StringIO()
            self.dataframe.info(buf=buffer)
            column_info = buffer.getvalue()
            # Identifikasi kolom numerik untuk referensi
            numeric_cols = self.dataframe.select_dtypes(include=['number']).columns.tolist()
            categorical_cols = self.dataframe.select_dtypes(include=['object']).columns.tolist()
            prompt = f"""
Anda adalah asisten AI ahli dalam manipulasi data menggunakan pandas.
DataFrame 'df' memiliki kolom: {list(self.dataframe.columns)}.
Preview \n{self.dataframe.head().to_string()}
INFORMASI PENTING KOLUMN:
- Kolom numerik: {numeric_cols}
- Kolom kategorikal: {categorical_cols}
Tugas: Terjemahkan perintah pengguna menjadi satu blok kode Python yang lengkap dan aman.
Gunakan hanya fungsi pandas.
Output harus berupa blok kode Python tanpa penjelasan tambahan.
CONTOH PERINTAH DAN OUTPUT:
Perintah: "hitung total penjualan"
Output:
total_penjualan = df['jumlah'].sum()  # GANTI 'jumlah' dengan kolom numerik yang sesuai
print(f"Total penjualan: {{total_penjualan}}")
df_result = pd.DataFrame({{'total_penjualan': [total_penjualan]}})
df = df_result
Perintah: "rata-rata penjualan per kategori"
Output:
rata_rata = df.groupby('kategori')['jumlah'].mean()  # GANTI nama kolom sesuai data
df_result = rata_rata.reset_index()
df_result.columns = ['kategori', 'rata_rata_penjualan']
df = df_result
PERATURAN PENTING:
1. Hanya gunakan fungsi pandas yang valid
2. Jangan gunakan fungsi yang tidak ada di pandas
3. Pastikan sintaksis Python benar
4. Jangan gunakan library selain pandas
5. Output hanya berupa kode Python, tidak ada teks tambahan
6. Pastikan kode dapat dieksekusi tanpa error
7. Gunakan nama kolom yang SESUAI dengan data di atas
8. Untuk operasi agregasi, buat DataFrame hasil baru
9. Tampilkan hasil dengan print() jika perlu
10. JANGAN gunakan plt atau matplotlib.pyplot di dalam kode
Perintah: "{user_command}"
"""
            # --- Mengirim Prompt ke Ollama dengan timeout yang dikonfigurasi ---
            self.log_to_console(f"Mengirim permintaan ke model AI '{self.model_name}'...")
            self.log_to_console(f"Timeout diatur ke {self.ai_timeout} detik")
            self.update_status("Mengirim ke AI...")
            # --- Timeout Handling dan Retry (Modifikasi Utama 1) ---
            max_retries = 2 # Jumlah maksimum percobaan perbaikan
            current_retry = 0
            generated_code = None
            error_feedback = ""
            response = None
            error_occurred = False
            while current_retry <= max_retries:
                try:
                    if current_retry == 0:
                        # Prompt awal
                        prompt_to_send = prompt
                        self.log_to_console(f"Mengirim permintaan ke model AI '{self.model_name}'...")
                    else:
                        # Prompt perbaikan
                        self.log_to_console(f"Meminta perbaikan (percobaan {current_retry})...")
                        prompt_to_send = f"""
                        Anda sebelumnya diminta untuk menerjemahkan perintah berikut:
                        "{user_command}"
                        Anda memberikan kode Python berikut:
                        ---
                        {generated_code}
                        ---
                        Namun, kode tersebut gagal saat dieksekusi dengan error berikut:
                        ---
                        {error_feedback}
                        ---
                        Tugas: Perbaiki kode Python di atas agar dapat dieksekusi tanpa error.
                        Pastikan untuk:
                        1. Menggunakan nama kolom yang SESUAI dengan data yang tersedia.
                        2. Hanya menggunakan fungsi pandas yang valid.
                        3. Menghasilkan kode Python yang lengkap dan aman.
                        4. Output hanya berupa kode Python, tidak ada teks tambahan.
                        Perintah: "{user_command}"
                        """
                        self.log_to_console(f"Prompt Perbaikan:\n{prompt_to_send}")
                    self.update_status("Mengirim ke AI...")
                    # --- Timeout Handling (seperti sebelumnya) ---
                    start_time = time.time()
                    timeout = self.ai_timeout
                    response = None
                    error_occurred = False
                    def ai_request():
                        nonlocal response, error_occurred
                        try:
                            # Gunakan prompt_to_send
                            response = ollama.chat(model=self.model_name, messages=[{'role': 'user', 'content': prompt_to_send}])
                        except Exception as e:
                            error_occurred = True
                            self.log_to_console(f"Error AI request: {e}")
                        finally:
                            self.ai_request_active = False
                            self.stop_progress_indicator()
                    ai_thread = threading.Thread(target=ai_request)
                    ai_thread.daemon = True
                    ai_thread.start()
                    while ai_thread.is_alive() and (time.time() - start_time) < timeout and not self.ai_request_cancelled:
                        time.sleep(0.1)
                    if self.ai_request_cancelled:
                        self.log_to_console("Request dibatalkan oleh pengguna")
                        if self.undo_stack:
                            self.dataframe = self.undo_stack[-1]
                        return
                    if ai_thread.is_alive():
                        self.log_to_console(f"Error: Request ke AI timeout ({timeout} detik)")
                        self.update_status("Timeout - Eksekusi")
                        if self.undo_stack:
                            self.dataframe = self.undo_stack[-1]
                        return
                    if error_occurred or response is None:
                        self.log_to_console("Error: Gagal mendapatkan response dari AI")
                        self.update_status("Error AI")
                        if self.undo_stack:
                            self.dataframe = self.undo_stack[-1]
                        return
                    # Dapatkan kode dari respons AI
                    generated_code = response['message']['content']
                    self.log_to_console(f"AI Menghasilkan Kode (Percobaan {current_retry}):\n---\n{generated_code}\n---")
                    # --- Mengeksekusi Kode ---
                    self.log_to_console("Mengeksekusi kode...")
                    self.update_status("Mengeksekusi kode...")
                    # Eksekusi kode dengan sandbox (yang keamanannya telah dikurangi)
                    new_df = self.safe_exec(generated_code, self.dataframe) # Ini bisa melempar exception
                    # Jika berhasil sampai sini, artinya eksekusi sukses
                    self.dataframe = new_df
                    self.log_to_console("Eksekusi berhasil! DataFrame telah diperbarui.")
                    self.log_to_console(f"Preview Data Baru:\n{self.dataframe.head().to_string()}")
                    # Simpan ke history (hanya jika sukses)
                    self.history.append({
                        "timestamp": datetime.now().isoformat(),
                        "command": user_command,
                        "code": generated_code,
                        "result": "success",
                        "attempts": current_retry + 1 # Catat jumlah percobaan
                    })
                    self.save_session_history()
                    break # Keluar dari loop jika berhasil
                except Exception as e:
                    error_msg = str(e)
                    self.log_to_console(f"TERJADI ERROR pada percobaan {current_retry + 1}: {error_msg}")
                    error_feedback = error_msg # Simpan error untuk feedback ke AI
                    # Simpan ke history (catat error)
                    self.history.append({
                        "timestamp": datetime.now().isoformat(),
                        "command": user_command,
                        "code": generated_code,
                        "result": "error",
                        "error": error_msg,
                        "attempt": current_retry + 1
                    })
                    if current_retry < max_retries:
                        self.log_to_console("Meminta perbaikan dari AI...")
                        current_retry += 1
                        # Reset flag untuk percobaan berikutnya
                        self.ai_request_active = True
                        self.start_progress_indicator()
                        continue # Lanjut ke iterasi berikutnya (minta perbaikan)
                    else:
                        # Sudah mencapai batas maksimum percobaan
                        self.log_to_console("Gagal setelah beberapa percobaan. Mengembalikan ke versi sebelumnya...")
                        # Tampilkan error yang lebih user-friendly
                        user_msg = f"Terjadi kesalahan setelah beberapa percobaan: {error_msg}"
                        if "sintaksis" in error_msg.lower():
                             user_msg = f"Kesalahan sintaksis dalam kode dari AI setelah beberapa percobaan. Silakan coba perintah yang berbeda."
                             suggestion = self.suggest_alternative_approach(user_command)
                             self.log_to_console(f"Saran: {suggestion}")
                        elif "tidak aman" in error_msg.lower():
                             user_msg = f"Kode dari AI mengandung perintah yang tidak aman."
                        elif "tidak valid" in error_msg.lower():
                             user_msg = f"Hasil eksekusi tidak sesuai harapan setelah beberapa percobaan. {error_msg}"
                        messagebox.showerror("Error Eksekusi", user_msg)
                        # Kembalikan ke versi sebelumnya
                        if self.undo_stack:
                            self.dataframe = self.undo_stack[-1]
                        break # Keluar dari loop karena sudah maksimal retry
        except Exception as e:
            error_msg = str(e)
            self.log_to_console(f"TERJADI ERROR: {error_msg}")
            self.log_to_console("Mengembalikan ke versi sebelumnya...")
            # Tampilkan error yang lebih user-friendly
            if "sintaksis" in error_msg.lower():
                user_msg = f"Kesalahan sintaksis dalam kode dari AI. Silakan coba perintah yang berbeda."
                suggestion = self.suggest_alternative_approach(user_command)
                self.log_to_console(f"Saran: {suggestion}")
            elif "tidak aman" in error_msg.lower():
                user_msg = f"Kode dari AI mengandung perintah yang tidak aman."
            elif "tidak valid" in error_msg.lower():
                user_msg = f"Hasil eksekusi tidak sesuai harapan. {error_msg}"
            else:
                user_msg = f"Terjadi kesalahan: {error_msg}"
            messagebox.showerror("Error Eksekusi", user_msg)
            # Kembalikan ke versi sebelumnya
            if self.undo_stack:
                self.dataframe = self.undo_stack[-1]
        finally:
            # Bagian ini selalu dijalankan di akhir setiap iterasi/keseluruhan
            if current_retry > max_retries or not error_occurred: # Hanya reset UI jika benar-benar selesai atau sukses
                 self.execute_button.configure(state="normal", text="3. Jalankan")
                 self.cancel_button.configure(state="disabled")
                 self.ai_request_active = False
                 self.stop_progress_indicator()
                 self.refresh_data_display()
                 self.update_status("Siap")

    # --- FUNGSI VISUALISASI TERPISAH (Modifikasi Utama 2) ---
    def handle_visualization_request(self, user_command):
        """Menangani permintaan visualisasi khusus."""
        try:
            self.log_to_console("Menangani permintaan visualisasi...")
            self.update_status("Menghubungkan ke AI (Visualisasi)...")
            # Siapkan prompt untuk visualisasi
            # (Mirip dengan prompt data, tapi fokus pada plotting)
            numeric_cols = self.dataframe.select_dtypes(include=['number']).columns.tolist()
            categorical_cols = self.dataframe.select_dtypes(include=['object', 'category']).columns.tolist()
            prompt = f"""
            Anda adalah ahli dalam membuat visualisasi data menggunakan Python matplotlib dan pandas.
            DataFrame 'df' memiliki kolom: {list(self.dataframe.columns)}.
            Tipe data Kolom:
            - Numerik: {numeric_cols}
            - Kategorikal: {categorical_cols}
            Preview Data:
            {self.dataframe.head().to_string()}
            Tugas: Buat script Python lengkap yang menggunakan matplotlib untuk membuat visualisasi berdasarkan permintaan pengguna.
            Panduan:
            1. Gunakan hanya matplotlib.pyplot (plt) dan pandas.
            2. Jangan tampilkan plot dengan plt.show(). Kita akan menampilkannya di GUI.
            3. Buat figure dan axis menggunakan plt.subplots().
            4. Simpan figure ke dalam variabel bernama 'fig'. Contoh: fig, ax = plt.subplots()
            5. Output hanya berupa kode Python, tidak ada teks tambahan.
            6. Pastikan kode dapat dieksekusi tanpa error.
            7. Gunakan nama kolom yang SESUAI dengan data di atas.
            8. Pilih jenis plot yang paling sesuai (bar, line, scatter, histogram, dll).
            9. Tambahkan label sumbu dan judul yang informatif.
            CONTOH PERINTAH DAN OUTPUT:
            Perintah: "Buat histogram untuk kolom harga"
            Output:
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(8, 6))
            ax.hist(df['harga'], bins=20, color='skyblue', edgecolor='black')
            ax.set_xlabel('Harga')
            ax.set_ylabel('Frekuensi')
            ax.set_title('Distribusi Harga')
            Perintah: "Tampilkan scatter plot antara jumlah dan harga"
            Output:
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(8, 6))
            ax.scatter(df['jumlah'], df['harga'], alpha=0.7)
            ax.set_xlabel('Jumlah')
            ax.set_ylabel('Harga')
            ax.set_title('Hubungan antara Jumlah dan Harga')
            Perintah: "Buat grafik batang untuk total penjualan per kategori"
            Output:
            import matplotlib.pyplot as plt
            penjualan_per_kategori = df.groupby('kategori')['penjualan'].sum()
            fig, ax = plt.subplots(figsize=(10, 6))
            bars = ax.bar(penjualan_per_kategori.index, penjualan_per_kategori.values, color='lightcoral')
            ax.set_xlabel('Kategori')
            ax.set_ylabel('Total Penjualan')
            ax.set_title('Total Penjualan per Kategori')
            ax.tick_params(axis='x', rotation=45) # Rotasi label jika perlu
            Perintah Pengguna: "{user_command}"
            """
            self.log_to_console("Mempersiapkan prompt visualisasi untuk AI...")
            # --- Kirim ke AI (dengan timeout) ---
            self.log_to_console(f"Mengirim permintaan visualisasi ke model AI '{self.model_name}'...")
            self.log_to_console(f"Timeout diatur ke {self.ai_timeout} detik")
            self.update_status("Mengirim ke AI (Visualisasi)...")
            start_time = time.time()
            timeout = self.ai_timeout
            response = None
            error_occurred = False
            def ai_request():
                nonlocal response, error_occurred
                try:
                    response = ollama.chat(model=self.model_name, messages=[{'role': 'user', 'content': prompt}])
                except Exception as e:
                    error_occurred = True
                    self.log_to_console(f"Error AI request (Visualisasi): {e}")
                finally:
                    self.ai_request_active = False
                    self.stop_progress_indicator()
            ai_thread = threading.Thread(target=ai_request)
            ai_thread.daemon = True
            ai_thread.start()
            while ai_thread.is_alive() and (time.time() - start_time) < timeout and not self.ai_request_cancelled:
                time.sleep(0.1)
            if self.ai_request_cancelled:
                self.log_to_console("Request visualisasi dibatalkan oleh pengguna")
                return
            if ai_thread.is_alive():
                self.log_to_console(f"Error: Request visualisasi ke AI timeout ({timeout} detik)")
                self.update_status("Timeout - Visualisasi")
                return
            if error_occurred or response is None:
                self.log_to_console("Error: Gagal mendapatkan response visualisasi dari AI")
                self.update_status("Error AI (Visualisasi)")
                return
            generated_code = response['message']['content']
            self.log_to_console(f"AI Menghasilkan Kode Visualisasi:\n---\n{generated_code}\n---")
            # --- Validasi dan Eksekusi Kode Visualisasi ---
            # (Perlu validasi khusus untuk matplotlib, mungkin memeriksa import dan penggunaan plt.subplots)
            # Bersihkan kode
            cleaned_code = self.clean_ai_code(generated_code)
             # --- MODIFIKASI: HAPUS KEAMANAN ---
             # Validasi dasar DIPERLEMAH (bisa diperluas)
            # dangerous_keywords = ['import os', 'import sys', 'import subprocess', '__', 'exec', 'eval', 'open(', 'file(']
            # code_lower = cleaned_code.lower()
            # for keyword in dangerous_keywords:
            #      if keyword in code_lower:
            #          raise Exception(f"Kode visualisasi tidak aman: mengandung '{keyword}'")
            
            # --- MODIFIKASI: HAPUS KEAMANAN ---
            # Buat lingkungan eksekusi yang lebih luas untuk visualisasi
            # Kita butuh matplotlib dan pandas
            import matplotlib
            matplotlib.use('Agg') # Gunakan backend non-interactive
            import matplotlib.pyplot as plt
            # Lingkungan global dan lokal yang lebih luas (BERBAHAYA)
            exec_globals = {
                '__builtins__': __builtins__, # Akses penuh (BERBAHAYA)
                'pd': pd, # Akses ke pandas
                'plt': plt, # Akses ke matplotlib.pyplot
                # Tambahkan modul lain jika AI membutuhkannya
            }
            exec_locals = {
                'df': self.dataframe.copy(), # DataFrame untuk visualisasi
                # 'plt': plt, # Tidak perlu didefinisikan ulang di locals jika sudah di globals
            }
            
            # Eksekusi kode
            self.log_to_console("Mengeksekusi kode visualisasi...")
            self.update_status("Mengeksekusi kode visualisasi...")
            # --- MODIFIKASI: HAPUS KEAMANAN ---
            exec(cleaned_code, exec_globals, exec_locals) # Eksekusi langsung
            
            # Dapatkan figure yang dihasilkan
            fig = exec_locals.get('fig')
            if fig is None:
                 raise Exception("Kode visualisasi tidak menghasilkan variabel 'fig'")
            # Tampilkan di GUI (misalnya, ganti konten tab 'Visual')
            self.change_view("visual") # Pindah ke tab visual
            self.display_generated_plot(fig) # Fungsi baru untuk menampilkan plot
            self.log_to_console("Visualisasi berhasil dibuat!")
            self.update_status("Visualisasi selesai")
        except Exception as e:
             error_msg = str(e)
             self.log_to_console(f"TERJADI ERROR dalam visualisasi: {error_msg}")
             messagebox.showerror("Error Visualisasi", f"Gagal membuat visualisasi: {error_msg}")
             self.update_status("Error Visualisasi")
        finally:
             self.execute_button.configure(state="normal", text="3. Jalankan")
             self.cancel_button.configure(state="disabled")
             self.ai_request_active = False
             self.stop_progress_indicator()
             # Jangan refresh_data_display() secara otomatis di sini, biarkan display_generated_plot yang mengurusnya
             # self.refresh_data_display()
             # self.update_status("Siap") # Status sudah diupdate di atas

    def display_generated_plot(self, fig):
        """Menampilkan figure matplotlib yang dihasilkan di tab Visual."""
        try:
            # Bersihkan frame plot yang ada
            if self.plot_frame and self.plot_frame.winfo_exists():
                for widget in self.plot_frame.winfo_children():
                    try:
                        widget.destroy()
                    except:
                        pass
            else:
                 # Jika belum ada atau sudah dihancurkan, buat baru
                 self.plot_frame = ctk.CTkFrame(self.content_frame)
                 self.plot_frame.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
                 self.plot_frame.grid_columnconfigure(0, weight=1)
                 self.plot_frame.grid_rowconfigure(0, weight=1)
            # Tampilkan plot di Tkinter
            canvas = FigureCanvasTkAgg(fig, self.plot_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            plt.close(fig) # Tutup figure untuk membebaskan memori
        except Exception as e:
             self.log_to_console(f"Error menampilkan plot: {e}")

    def undo_action(self):
        """Membatalkan perubahan terakhir."""
        if self.undo_stack:
            self.dataframe = self.undo_stack.pop()
            self.refresh_data_display()
            self.log_to_console("Aksi dibatalkan")
            if not self.undo_stack:
                self.undo_button.configure(state="disabled")
        else:
            self.log_to_console("Tidak ada aksi untuk dibatalkan")

    def clear_all(self):
        """Membersihkan semua data."""
        if messagebox.askyesno("Konfirmasi", "Apakah Anda yakin ingin membersihkan semua data?"):
            self.dataframe = None
            self.file_path = ""
            self.file_label.configure(text="File belum dimuat")
            # Bersihkan tampilan dengan aman
            self.clear_content_frame()
            # Buat ulang data_display
            self.data_display = ctk.CTkTextbox(self.content_frame, wrap="word")
            self.data_display.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
            try:
                self.data_display.delete("1.0", "end")
            except:
                pass
            self.history.clear()
            self.undo_stack.clear()
            self.chat_history.clear()
            self.refresh_chat_history()
            self.save_button.configure(state="disabled")
            self.clear_button.configure(state="disabled")
            self.chat_button.configure(state="disabled")
            self.undo_button.configure(state="disabled")
            self.execute_button.configure(state="disabled")
            self.log_to_console("Semua data telah dibersihkan")
            self.update_status("Siap")

    def save_excel(self):
        """Menyimpan DataFrame saat ini ke file Excel baru."""
        if self.dataframe is None:
            messagebox.showwarning("Peringatan", "Tidak ada data untuk disimpan.")
            return
        save_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=(("Excel Files", "*.xlsx"), ("All files", "*.*")),
            title="Simpan File Sebagai"
        )
        if not save_path:
            return
        try:
            self.dataframe.to_excel(save_path, index=False)
            messagebox.showinfo("Sukses", f"File berhasil disimpan di:\n{save_path}")
            self.log_to_console(f"Data berhasil disimpan ke {save_path}")
            self.update_status("File disimpan")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal menyimpan file:\n{e}")
            self.log_to_console(f"Error: Gagal menyimpan file. {e}")

    def on_closing(self):
        """Fungsi yang dipanggil saat aplikasi ditutup"""
        try:
            self.save_session_history()
            self.save_settings()
        except:
            pass
        self.destroy()

if __name__ == "__main__":
    app = ExcelAIApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()


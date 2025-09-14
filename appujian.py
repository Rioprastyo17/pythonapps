import customtkinter as ctk
import tkinter
import tkinter.messagebox as tkmb
import json
import os
import subprocess
import platform
import threading 
import time
# from reportlab.lib.pagesizes import A4 # Dihapus karena PDF tidak digunakan
# from reportlab.pdfgen import canvas # Dihapus karena PDF tidak digunakan
from datetime import datetime
from PIL import Image 
import difflib # Untuk placeholder penilaian esai

# --- Konfigurasi Global ---
ctk.set_appearance_mode("Light")  
ctk.set_default_color_theme("blue") 

# --- Definisi Warna ---
COLOR_HEADER_BG = "#2C3E50" 
COLOR_TEXT_LIGHT = "#FFFFFF"
COLOR_TEXT_DARK = "#333333"
COLOR_MAIN_CONTENT_BG = "#F0F0F0" 
COLOR_SIDEBAR_BG = "#FFFFFF"
COLOR_ACCENT_BLUE = "#3498DB"
COLOR_GREEN_ANSWERED = "#2ECC71"
COLOR_ORANGE_RAGU = "#F39C12"
COLOR_GREY_UNANSWERED = "#BDC3C7" 
COLOR_RED_STOP = "#E74C3C"
COLOR_BUTTON_TEXT = "#FFFFFF"

# --- Fungsi Utilitas ---
def buka_media(path):
    if os.path.exists(path):
        try:
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.call(["open", path])
            else:
                subprocess.call(["xdg-open", path])
        except Exception as e:
            tkmb.showerror("Error Membuka Media", f"Tidak dapat membuka file: {path}\nError: {e}")
    else:
        tkmb.showerror("Error", f"File media tidak ditemukan di: {path}")

def mulai_timer(parent_widget, durasi_detik, label_timer_widget, on_timeout_callback):
    sisa_waktu_data = {'value': durasi_detik, 'after_id': None}
    parent_widget.timer_data_ref = sisa_waktu_data

    def update_countdown():
        if not label_timer_widget.winfo_exists():
            if parent_widget.timer_data_ref['after_id'] is not None and hasattr(parent_widget, 'after_cancel'):
                try:
                    parent_widget.after_cancel(parent_widget.timer_data_ref['after_id'])
                except tkinter.TclError: 
                    pass
                parent_widget.timer_data_ref['after_id'] = None
            return

        current_app_instance = app_instance 
        if current_app_instance and hasattr(current_app_instance, 'ujian_selesai_flag') and current_app_instance.ujian_selesai_flag:
            if parent_widget.timer_data_ref['after_id'] is not None and hasattr(parent_widget, 'after_cancel'):
                try:
                    parent_widget.after_cancel(parent_widget.timer_data_ref['after_id'])
                except tkinter.TclError:
                    pass
                parent_widget.timer_data_ref['after_id'] = None
            return

        if parent_widget.timer_data_ref['value'] > 0:
            jam = parent_widget.timer_data_ref['value'] // 3600
            menit = (parent_widget.timer_data_ref['value'] % 3600) // 60
            detik = parent_widget.timer_data_ref['value'] % 60
            label_timer_widget.configure(text=f"{jam:02d}:{menit:02d}:{detik:02d}")
            parent_widget.timer_data_ref['value'] -= 1
            if hasattr(parent_widget, 'after'):
                parent_widget.timer_data_ref['after_id'] = parent_widget.after(1000, update_countdown)
        else:
            label_timer_widget.configure(text="00:00:00")
            if not (current_app_instance and hasattr(current_app_instance, 'ujian_selesai_flag') and current_app_instance.ujian_selesai_flag):
                on_timeout_callback()
            parent_widget.timer_data_ref['after_id'] = None 
    
    update_countdown()

# Fungsi simpan_jawaban_pdf dihapus

# --- Fungsi Placeholder Penilaian Esai ---
def nilai_esai_placeholder(jawaban_siswa, kunci_jawaban_esai, bobot_maksimal):
    """
    Placeholder untuk penilaian esai. 
    Menggunakan SequenceMatcher untuk kemiripan string dasar.
    Untuk implementasi FAISS yang sebenarnya, Anda perlu:
    1. Menginstal pustaka: pip install faiss-cpu sentence-transformers
    2. Menggunakan model sentence-transformers untuk mendapatkan embedding dari jawaban_siswa dan kunci_jawaban_esai.
    3. Menghitung cosine similarity antara embedding tersebut.
    4. Mengonversi similarity menjadi skor (misalnya, similarity * bobot_maksimal).
    """
    if not jawaban_siswa or not kunci_jawaban_esai:
        return 0
    
    # Menggunakan SequenceMatcher untuk kemiripan dasar
    similarity = difflib.SequenceMatcher(None, str(jawaban_siswa).lower(), str(kunci_jawaban_esai).lower()).ratio()
    
    # Konversi similarity (0-1) menjadi skor berdasarkan bobot_maksimal
    # Ini adalah contoh sederhana, bisa disesuaikan
    skor = similarity * bobot_maksimal
    return round(skor, 2)


# --- Kelas Halaman Login ---
class LoginPage(ctk.CTk):
    def __init__(self):
        super().__init__()
        global app_instance 
        app_instance = self 

        self.title("Login Aplikasi Ujian")
        self.geometry("450x400")
        self.resizable(False, False)
        self.center_window()

        self.main_frame = ctk.CTkFrame(self, corner_radius=10)
        self.main_frame.pack(padx=20, pady=20, fill="both", expand=True)

        self.label_title = ctk.CTkLabel(self.main_frame, text="Selamat Datang", font=ctk.CTkFont(size=28, weight="bold"))
        self.label_title.pack(pady=(30, 10))
        
        self.label_subtitle = ctk.CTkLabel(self.main_frame, text="Silakan login untuk memulai ujian.", font=ctk.CTkFont(size=14))
        self.label_subtitle.pack(pady=(0, 30))

        self.entry_username = ctk.CTkEntry(self.main_frame, placeholder_text="Username", width=280, height=40, font=ctk.CTkFont(size=14))
        self.entry_username.pack(pady=10)

        self.entry_password = ctk.CTkEntry(self.main_frame, placeholder_text="Password", show="*", width=280, height=40, font=ctk.CTkFont(size=14))
        self.entry_password.pack(pady=10)
        self.entry_password.bind("<Return>", self.validasi_login_event)

        self.button_login = ctk.CTkButton(self.main_frame, text="Login", command=self.validasi_login, width=280, height=40, font=ctk.CTkFont(size=16, weight="bold"))
        self.button_login.pack(pady=(20, 30))
        
        self.bind("<Return>", self.validasi_login_event) 

    def center_window(self):
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

    def validasi_login_event(self, event=None):
        self.validasi_login()

    def validasi_login(self):
        username = self.entry_username.get()
        password = self.entry_password.get()
        if username == "siswa" and password == "1234": 
            self.destroy()
            UjianPage(username)
        elif not username or not password:
            tkmb.showwarning("Login Gagal", "Username dan Password tidak boleh kosong.")
        else:
            tkmb.showerror("Login Gagal", "Username atau Password salah.")

# --- Kelas Halaman Ujian ---
class UjianPage(ctk.CTk):
    def __init__(self, username):
        super().__init__()
        global app_instance
        app_instance = self 

        self.username = username
        self.title(f"Aplikasi Ujian - {username}")
        self.geometry("1200x750") 
        self.minsize(1000, 700) 
        self.center_window()

        self.ujian_selesai_flag = False
        self.current_question_index = 0
        self.all_questions = [] 
        self.question_states = [] 
        self.radio_button_vars = {} 
        self.essay_textboxes = {} 
        self.timer_data_ref = None 
        self.kunci_jawaban_data = None # Untuk menyimpan data kunci jawaban

        self.user_icon_path = "assets/user_icon.png" 
        self.logout_icon_path = "assets/logout_icon.png"

        self._load_kunci_jawaban() # Muat kunci jawaban di awal
        self._load_questions()
        self._initialize_question_states()
        self._create_widgets()
        
        if self.all_questions and self.kunci_jawaban_data: # Pastikan kunci jawaban juga termuat
            self._display_question(self.current_question_index)
            self._update_navigation_grid()
        else:
            if not self.all_questions:
                tkmb.showerror("Error Soal", "Tidak ada soal yang berhasil dimuat.")
            if not self.kunci_jawaban_data:
                 tkmb.showerror("Error Kunci Jawaban", "File 'kunci_jawaban.json' tidak ditemukan atau error.")
            self.after(100, self.destroy) 
            return

        durasi_total_detik = 30 * 60 # 30 menit 
        mulai_timer(self, durasi_total_detik, self.timer_label, self._selesai_ujian_otomatis) 
        
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _load_kunci_jawaban(self):
        try:
            with open("kunci_jawaban.json", 'r', encoding='utf-8') as f:
                self.kunci_jawaban_data = json.load(f)
        except FileNotFoundError:
            self.kunci_jawaban_data = None # Akan ditangani di __init__
            # tkmb.showerror("Error", "File 'kunci_jawaban.json' tidak ditemukan.")
        except json.JSONDecodeError:
            self.kunci_jawaban_data = None
            # tkmb.showerror("Error", "Format JSON pada file 'kunci_jawaban.json' salah.")


    def center_window(self):
        self.update_idletasks()

    def _cancel_timer_if_exists(self):
        if self.timer_data_ref and self.timer_data_ref.get('after_id'):
            try:
                self.after_cancel(self.timer_data_ref['after_id'])
                self.timer_data_ref['after_id'] = None 
            except tkinter.TclError:
                pass 


    def _load_questions(self):
        def load_from_json(filepath, tipe_soal):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    soal_data = json.load(f)
                    for s in soal_data:
                        s['tipe'] = tipe_soal 
                    return soal_data
            except FileNotFoundError:
                # tkmb.showwarning("File Tidak Ditemukan", f"File soal '{filepath}' tidak ditemukan.")
                return []
            except json.JSONDecodeError:
                # tkmb.showerror("Error JSON", f"Format JSON pada file '{filepath}' salah.")
                return []

        soal_pilihan = load_from_json("soal_pilihan.json", "pilihan")
        soal_esai = load_from_json("soal_esai.json", "esai")
        self.all_questions = soal_pilihan + soal_esai


    def _initialize_question_states(self):
        self.question_states = []
        for i, q in enumerate(self.all_questions):
            self.question_states.append({
                'id_soal_asli': q['id'], 
                'pertanyaan': q['pertanyaan'],
                'opsi': q.get('opsi'), 
                'media': q.get('media'),
                'tipe': q['tipe'],
                'user_answer': None,
                'is_ragu': False,
                'is_answered': False 
            })

    def _create_widgets(self):
        # --- Header ---
        self.header_frame = ctk.CTkFrame(self, height=60, fg_color=COLOR_HEADER_BG, corner_radius=0)
        self.header_frame.pack(fill="x", side="top")

        self.header_label_siswa = ctk.CTkLabel(self.header_frame, text="SISWA", font=ctk.CTkFont(size=20, weight="bold"), text_color=COLOR_TEXT_LIGHT)
        self.header_label_siswa.pack(side="left", padx=20, pady=10)

        self.user_info_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        self.user_info_frame.pack(side="right", padx=20, pady=5)
        
        try:
            user_icon_img = ctk.CTkImage(Image.open(self.user_icon_path), size=(24, 24)) if os.path.exists(self.user_icon_path) else None
        except: user_icon_img = None 
        
        self.user_icon_label = ctk.CTkLabel(self.user_info_frame, image=user_icon_img, text="" if user_icon_img else "�") 
        self.user_icon_label.pack(side="left", padx=(0,5))

        self.welcome_label = ctk.CTkLabel(self.user_info_frame, text=f"Selamat datang, {self.username}", font=ctk.CTkFont(size=12), text_color=COLOR_TEXT_LIGHT)
        self.welcome_label.pack(side="left", padx=(0,10))
        
        try:
            logout_icon_img = ctk.CTkImage(Image.open(self.logout_icon_path), size=(16,16)) if os.path.exists(self.logout_icon_path) else None
        except: logout_icon_img = None

        self.logout_button = ctk.CTkButton(self.user_info_frame, text="Logout", image=logout_icon_img, compound="left",
                                           command=self._logout, width=80, height=30,
                                           fg_color="#D32F2F", hover_color="#C62828", text_color=COLOR_TEXT_LIGHT,
                                           font=ctk.CTkFont(size=12))
        self.logout_button.pack(side="left")

        self.main_area_frame = ctk.CTkFrame(self, fg_color=COLOR_MAIN_CONTENT_BG, corner_radius=0)
        self.main_area_frame.pack(fill="both", expand=True)

        self.sidebar_frame = ctk.CTkFrame(self.main_area_frame, width=280, fg_color=COLOR_SIDEBAR_BG, corner_radius=0) 
        self.sidebar_frame.pack(side="right", fill="y", padx=(0,10), pady=10)
        self.sidebar_frame.pack_propagate(False) 

        self.nomor_soal_label = ctk.CTkLabel(self.sidebar_frame, text="NOMOR SOAL", font=ctk.CTkFont(size=16, weight="bold"), text_color=COLOR_TEXT_DARK)
        self.nomor_soal_label.pack(pady=15)

        self.nav_grid_frame = ctk.CTkScrollableFrame(self.sidebar_frame, fg_color="transparent", height=350) 
        self.nav_grid_frame.pack(fill="x", expand=False, padx=15)
        
        self.nav_buttons = []
        cols = 5 
        for i in range(len(self.all_questions)):
            btn = ctk.CTkButton(self.nav_grid_frame, text=str(i + 1), width=40, height=40,
                                command=lambda idx=i: self._go_to_question(idx),
                                font=ctk.CTkFont(size=12))
            btn.grid(row=i // cols, column=i % cols, padx=3, pady=3)
            self.nav_buttons.append(btn)

        self.legenda_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        self.legenda_frame.pack(pady=15, padx=15, fill="x")
        
        ctk.CTkLabel(self.legenda_frame, text="Legenda:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        
        items_legenda = [
            ("Sudah Dijawab", COLOR_GREEN_ANSWERED),
            ("Ragu-ragu", COLOR_ORANGE_RAGU),
            ("Belum Dijawab", COLOR_GREY_UNANSWERED)
        ]
        for teks, warna_hex in items_legenda:
            frame_item = ctk.CTkFrame(self.legenda_frame, fg_color="transparent")
            frame_item.pack(fill="x", pady=2)
            ctk.CTkLabel(frame_item, text="", width=15, height=15, fg_color=warna_hex, corner_radius=3).pack(side="left", padx=(0,5))
            ctk.CTkLabel(frame_item, text=teks, font=ctk.CTkFont(size=11)).pack(side="left", anchor="w")

        self.hentikan_ujian_button = ctk.CTkButton(self.sidebar_frame, text="HENTIKAN UJIAN", command=self._konfirmasi_selesai_ujian,
                                                   fg_color=COLOR_RED_STOP, hover_color="#B71C1C", text_color=COLOR_TEXT_LIGHT,
                                                   height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.hentikan_ujian_button.pack(pady=(20,15), padx=15, fill="x", side="bottom")

        self.content_frame = ctk.CTkFrame(self.main_area_frame, fg_color=COLOR_MAIN_CONTENT_BG, corner_radius=0)
        self.content_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        self.content_top_bar = ctk.CTkFrame(self.content_frame, fg_color="transparent", corner_radius=6) 
        self.content_top_bar.pack(fill="x", pady=(0,10))

        self.soal_no_label = ctk.CTkLabel(self.content_top_bar, text="SOAL NO. -", font=ctk.CTkFont(size=16, weight="bold"),
                                          fg_color="#FFFFFF", text_color=COLOR_TEXT_DARK, corner_radius=6, padx=10)
        self.soal_no_label.pack(side="left", padx=10, pady=10)

        self.timer_label = ctk.CTkLabel(self.content_top_bar, text="00:00:00", font=ctk.CTkFont(size=16, weight="bold"),
                                        fg_color="#FFFFFF", text_color=COLOR_TEXT_DARK, corner_radius=6, padx=10)
        self.timer_label.pack(side="right", padx=10, pady=10)

        self.question_display_frame = ctk.CTkScrollableFrame(self.content_frame, fg_color=COLOR_SIDEBAR_BG, corner_radius=6) 
        self.question_display_frame.pack(fill="both", expand=True, pady=(0,10))
        
        self.pertanyaan_label = ctk.CTkLabel(self.question_display_frame, text="", wraplength=700, justify="left",
                                             font=ctk.CTkFont(size=15), anchor="nw", text_color=COLOR_TEXT_DARK)
        self.pertanyaan_label.pack(pady=15, padx=15, fill="x", anchor="n")

        self.options_frame = ctk.CTkFrame(self.question_display_frame, fg_color="transparent") 
        self.options_frame.pack(pady=5, padx=15, fill="x", anchor="n")
        
        self.media_button_frame = ctk.CTkFrame(self.question_display_frame, fg_color="transparent")
        self.media_button_frame.pack(pady=10, padx=15, fill="x", anchor="n")
        self.media_button = None 

        self.bottom_nav_frame = ctk.CTkFrame(self.content_frame, height=60, fg_color="transparent")
        self.bottom_nav_frame.pack(fill="x", side="bottom", pady=(0,5))
        self.bottom_nav_frame.grid_columnconfigure((0,1,2), weight=1) 

        self.prev_button = ctk.CTkButton(self.bottom_nav_frame, text="❮ SOAL SEBELUMNYA", command=self._prev_question,
                                         fg_color=COLOR_ACCENT_BLUE, text_color=COLOR_BUTTON_TEXT, height=40)
        self.prev_button.grid(row=0, column=0, padx=10, pady=5, sticky="ew")

        self.ragu_button = ctk.CTkCheckBox(self.bottom_nav_frame, text="RAGU-RAGU", command=self._toggle_ragu,
                                           font=ctk.CTkFont(size=13, weight="bold"), checkbox_width=20, checkbox_height=20,
                                           fg_color=COLOR_ORANGE_RAGU, hover_color=COLOR_ORANGE_RAGU, 
                                           border_color=COLOR_ORANGE_RAGU) 
        self.ragu_button.grid(row=0, column=1, padx=10, pady=5)


        self.next_button = ctk.CTkButton(self.bottom_nav_frame, text="SOAL SELANJUTNYA ❯", command=self._next_question,
                                         fg_color=COLOR_ACCENT_BLUE, text_color=COLOR_BUTTON_TEXT, height=40)
        self.next_button.grid(row=0, column=2, padx=10, pady=5, sticky="ew")


    def _display_question(self, index):
        if self.ujian_selesai_flag or not self.all_questions or not (0 <= index < len(self.all_questions)):
            return

        self.current_question_index = index
        current_q_state = self.question_states[index]

        self.soal_no_label.configure(text=f"SOAL NO. {index + 1}")
        self.pertanyaan_label.configure(text=current_q_state['pertanyaan'])

        for widget in self.options_frame.winfo_children():
            widget.destroy()
        
        if self.media_button:
            self.media_button.destroy()
            self.media_button = None

        if current_q_state['tipe'] == 'pilihan':
            self.radio_button_vars[index] = ctk.StringVar(value=current_q_state.get('user_answer'))
            
            for i, opsi_text in enumerate(current_q_state['opsi']):
                opsi_char = chr(65 + i) 
                rb = ctk.CTkRadioButton(self.options_frame, text=f"{opsi_char}. {opsi_text}",
                                        variable=self.radio_button_vars[index],
                                        value=opsi_text, 
                                        command=lambda idx=index, val=opsi_text: self._save_answer_pilihan(idx, val),
                                        font=ctk.CTkFont(size=13), text_color=COLOR_TEXT_DARK)
                rb.pack(anchor="w", pady=4, padx=5)
        
        elif current_q_state['tipe'] == 'esai':
            tb = None
            text_to_insert = str(current_q_state.get('user_answer', '')) 

            if index not in self.essay_textboxes or not self.essay_textboxes[index].winfo_exists():
                tb = ctk.CTkTextbox(self.options_frame, height=200, font=ctk.CTkFont(size=13), wrap="word")
                tb.insert("1.0", text_to_insert, ()) 
                tb.bind("<FocusOut>", lambda event, idx=index: self._save_answer_esai(idx))
                self.essay_textboxes[index] = tb
            else:
                tb = self.essay_textboxes[index]
            
            if tb is not None: 
                if tb == self.essay_textboxes.get(index): 
                    tb.delete("1.0", "end") 
                    tb.insert("1.0", text_to_insert, ())
                tb.pack(fill="x", expand=True, pady=5)


        if current_q_state.get('media') and current_q_state['media'].strip():
            self.media_button = ctk.CTkButton(self.media_button_frame, text="Lihat Media Pendukung",
                                              command=lambda path=current_q_state['media']: buka_media(path),
                                              fg_color="#7F8C8D", hover_color="#95A5A6", text_color=COLOR_BUTTON_TEXT)
            self.media_button.pack(pady=5, anchor="w")

        if current_q_state['is_ragu']:
            self.ragu_button.select()
        else:
            self.ragu_button.deselect()

        self.prev_button.configure(state="normal" if index > 0 else "disabled")
        self.next_button.configure(state="normal" if index < len(self.all_questions) - 1 else "disabled")
        
        self._update_navigation_grid_button(index) 


    def _save_answer_pilihan(self, q_index, answer_value):
        if self.ujian_selesai_flag: return
        self.question_states[q_index]['user_answer'] = answer_value
        self.question_states[q_index]['is_answered'] = True
        self._update_navigation_grid_button(q_index)

    def _save_answer_esai(self, q_index):
        if self.ujian_selesai_flag: return
        if q_index in self.essay_textboxes and self.essay_textboxes[q_index].winfo_exists():
            answer_text = self.essay_textboxes[q_index].get("1.0", "end-1c").strip()
            self.question_states[q_index]['user_answer'] = answer_text
            self.question_states[q_index]['is_answered'] = bool(answer_text) 
            self._update_navigation_grid_button(q_index)

    def _toggle_ragu(self):
        if self.ujian_selesai_flag: return
        current_q_state = self.question_states[self.current_question_index]
        current_q_state['is_ragu'] = not current_q_state['is_ragu']
        self._update_navigation_grid_button(self.current_question_index)
        if current_q_state['is_ragu']:
            self.ragu_button.select()
        else:
            self.ragu_button.deselect()


    def _update_navigation_grid(self):
        for i in range(len(self.all_questions)):
            self._update_navigation_grid_button(i)

    def _update_navigation_grid_button(self, q_index):
        if self.ujian_selesai_flag or not (0 <= q_index < len(self.nav_buttons)): return
        
        state = self.question_states[q_index]
        btn = self.nav_buttons[q_index]
        
        fg_col = COLOR_GREY_UNANSWERED
        text_col = COLOR_TEXT_DARK
        hover_col = "#AAB7B8" 

        if state['is_ragu']:
            fg_col = COLOR_ORANGE_RAGU
            text_col = COLOR_TEXT_LIGHT
            hover_col = "#E67E22"
        elif state['is_answered']:
            fg_col = COLOR_GREEN_ANSWERED
            text_col = COLOR_TEXT_LIGHT
            hover_col = "#27AE60"
        
        if q_index == self.current_question_index:
            border_width = 2
            border_color = COLOR_ACCENT_BLUE
        else:
            border_width = 0
            border_color = fg_col 

        btn.configure(fg_color=fg_col, text_color=text_col, hover_color=hover_col,
                      border_width=border_width, border_color=border_color)


    def _prev_question(self):
        if self.current_question_index > 0:
            if 0 <= self.current_question_index < len(self.question_states) and \
               self.question_states[self.current_question_index]['tipe'] == 'esai':
                 self._save_answer_esai(self.current_question_index)
            self._display_question(self.current_question_index - 1)

    def _next_question(self):
        if self.current_question_index < len(self.all_questions) - 1:
            if 0 <= self.current_question_index < len(self.question_states) and \
               self.question_states[self.current_question_index]['tipe'] == 'esai':
                 self._save_answer_esai(self.current_question_index)
            self._display_question(self.current_question_index + 1)

    def _go_to_question(self, q_index):
        if 0 <= self.current_question_index < len(self.question_states) and \
           self.question_states[self.current_question_index]['tipe'] == 'esai':
             self._save_answer_esai(self.current_question_index) 
        self._display_question(q_index)

    def _konfirmasi_selesai_ujian(self):
        if self.ujian_selesai_flag:
            tkmb.showinfo("Info", "Ujian sudah selesai dan jawaban telah disimpan.")
            return
        
        belum_dijawab = sum(1 for s in self.question_states if not s['is_answered'])
        ragu_tertinggal = sum(1 for s in self.question_states if s['is_ragu'])
        
        pesan = "Apakah Anda yakin ingin menyelesaikan ujian?\nJawaban tidak dapat diubah setelah ini."
        if belum_dijawab > 0:
            pesan += f"\n\nPerhatian: Masih ada {belum_dijawab} soal yang belum dijawab."
        if ragu_tertinggal > 0:
            pesan += f"\nPerhatian: Ada {ragu_tertinggal} soal yang ditandai ragu-ragu."

        jawab = tkmb.askyesno("Konfirmasi Selesai Ujian", pesan)
        if jawab:
            self._selesai_ujian_aksi()

    def _selesai_ujian_otomatis(self):
        if not self.ujian_selesai_flag: 
            if self.winfo_exists(): 
                tkmb.showinfo("Waktu Habis", "Waktu ujian telah berakhir. Jawaban Anda akan disimpan secara otomatis.")
                self._selesai_ujian_aksi(dari_timer=True)
    
    def _koreksi_jawaban(self):
        if not self.kunci_jawaban_data:
            tkmb.showerror("Error Koreksi", "Kunci jawaban tidak tersedia. Tidak dapat mengoreksi.")
            return 0 # Skor default jika tidak ada kunci

        skor_total = 0
        skor_maks_pg = 0
        skor_maks_esai = 0

        # Koreksi Pilihan Ganda
        kunci_pg = self.kunci_jawaban_data.get("pilihan_ganda", {})
        bobot_pg_per_soal = self.kunci_jawaban_data.get("bobot_pilihan_ganda_per_soal", 1) # Default bobot 1 jika tidak ada

        for state in self.question_states:
            if state['tipe'] == 'pilihan':
                skor_maks_pg += bobot_pg_per_soal
                id_soal = state['id_soal_asli']
                jawaban_siswa = state['user_answer']
                if kunci_pg.get(id_soal) == jawaban_siswa:
                    skor_total += bobot_pg_per_soal
        
        # Koreksi Esai
        kunci_esai = self.kunci_jawaban_data.get("esai", {})
        bobot_esai_per_soal_map = self.kunci_jawaban_data.get("bobot_esai_per_soal", {})

        for state in self.question_states:
            if state['tipe'] == 'esai':
                id_soal = state['id_soal_asli']
                jawaban_siswa = state['user_answer']
                kunci_jawaban_model = kunci_esai.get(id_soal)
                bobot_maks = bobot_esai_per_soal_map.get(id_soal, 0) # Default bobot 0 jika tidak ada
                skor_maks_esai += bobot_maks

                if jawaban_siswa and kunci_jawaban_model:
                    skor_esai_soal = nilai_esai_placeholder(jawaban_siswa, kunci_jawaban_model, bobot_maks)
                    skor_total += skor_esai_soal
        
        # Hitung total skor maksimal yang mungkin
        total_skor_maksimal_ujian = skor_maks_pg + skor_maks_esai
        if total_skor_maksimal_ujian == 0: # Hindari pembagian dengan nol jika tidak ada soal berbobot
            return 0 
            
        # Normalisasi skor ke rentang 0-100 jika diperlukan, atau biarkan sebagai skor absolut
        # Untuk sekarang, kita kembalikan skor absolut yang didapat
        # Jika ingin persentase: (skor_total / total_skor_maksimal_ujian) * 100
        return round(skor_total, 2)


    def _selesai_ujian_aksi(self, dari_timer=False):
        if self.ujian_selesai_flag: return
        self.ujian_selesai_flag = True
        self._cancel_timer_if_exists() 

        if 0 <= self.current_question_index < len(self.question_states) and \
           self.question_states[self.current_question_index]['tipe'] == 'esai':
            self._save_answer_esai(self.current_question_index)

        self.prev_button.configure(state="disabled")
        self.next_button.configure(state="disabled")
        self.ragu_button.configure(state="disabled")
        self.hentikan_ujian_button.configure(state="disabled", text="UJIAN SELESAI")
        for btn in self.nav_buttons:
            btn.configure(state="disabled")
        
        for widget in self.options_frame.winfo_children():
            if isinstance(widget, (ctk.CTkRadioButton, ctk.CTkTextbox)):
                widget.configure(state="disabled")
        if self.media_button and self.media_button.winfo_exists():
             self.media_button.configure(state="disabled")

        jawaban_pilihan_final = {}
        jawaban_esai_final = {}
        for state in self.question_states:
            if state['tipe'] == 'pilihan':
                jawaban_pilihan_final[state['id_soal_asli']] = state['user_answer']
            elif state['tipe'] == 'esai':
                jawaban_esai_final[state['id_soal_asli']] = state['user_answer']
        
        try:
            os.makedirs("hasil_jawaban", exist_ok=True)
            timestamp_file = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            path_jawaban_siswa = f"hasil_jawaban/jawaban_{self.username}_{timestamp_file}.json"
            # Simpan semua state jawaban siswa untuk referensi jika diperlukan
            with open(path_jawaban_siswa, "w", encoding="utf-8") as f:
                json.dump(self.question_states, f, indent=4, ensure_ascii=False)
            
        except Exception as e:
            tkmb.showerror("Error JSON", f"Gagal menyimpan jawaban ke JSON: {e}")

        # Koreksi jawaban dan dapatkan nilai
        nilai_akhir = self._koreksi_jawaban()
        
        # Tampilkan pop-up hasil
        if self.winfo_exists(): 
            pesan_hasil = f"Ujian Selesai!\n\nNama: {self.username}\nNilai Akhir: {nilai_akhir}"
            if not dari_timer:
                tkmb.showinfo("Hasil Ujian", pesan_hasil)
            else: # Jika dari timer, pesan waktu habis sudah muncul
                tkmb.showinfo("Hasil Ujian - Waktu Habis", pesan_hasil)

        current_window = self
        current_window.destroy()
        LoginPage()


    def _logout(self, auto_close=False): 
        self._cancel_timer_if_exists() 

        if not self.ujian_selesai_flag and not auto_close: 
            if tkmb.askyesno("Logout", "Anda belum menyelesaikan ujian. Apakah Anda yakin ingin logout? Ujian akan dihentikan dan jawaban disimpan."):
                self._selesai_ujian_aksi(dari_timer=False) 
            else:
                return 
        else: 
            if self.winfo_exists():
                self.destroy()
            LoginPage()


    def _on_closing(self):
        self._cancel_timer_if_exists() 
        if not self.ujian_selesai_flag:
            if tkmb.askokcancel("Keluar", "Apakah Anda yakin ingin keluar? Ujian akan dianggap selesai dan jawaban akan disimpan."):
                self._selesai_ujian_aksi() 
            else:
                return 
        else: 
            if self.winfo_exists():
                 self.destroy()


# --- Global variable untuk instance aplikasi ---
app_instance = None 

# --- Main Execution ---
if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True) 

    # Buat file kunci_jawaban.json contoh jika belum ada
    kunci_jawaban_path = "kunci_jawaban.json"
    if not os.path.exists(kunci_jawaban_path):
        contoh_kunci = {
            "pilihan_ganda": {
                "p1": "Jakarta",
                "p2": "23",
                "p3": "India",
                "p4": "W.R. Supratman",
                "p5": "Merkurius"
            },
            "esai": {
                "e1": "Menjaga kebersihan lingkungan sangat penting karena lingkungan yang bersih mendukung kesehatan manusia, mencegah penyebaran penyakit, serta menciptakan suasana yang nyaman dan asri untuk ditinggali. Selain itu, kebersihan lingkungan juga berkontribusi pada kelestarian ekosistem dan keseimbangan alam.",
                "e2": "Contoh pemanfaatan energi alternatif: 1. Panel surya: Mengkonversi energi cahaya matahari menjadi energi listrik menggunakan sel fotovoltaik. 2. Kincir angin: Memanfaatkan energi kinetik angin untuk memutar turbin yang menghasilkan listrik. 3. Energi panas bumi (geotermal): Menggunakan uap panas dari dalam bumi untuk memutar turbin generator listrik.",
                "e3": "Salah satu tantangan terbesar generasi muda Indonesia adalah kemampuan beradaptasi dengan perubahan teknologi yang cepat dan persaingan global. Cara mengatasinya adalah dengan terus belajar, meningkatkan keterampilan digital, berpikir kritis, kreatif, serta memiliki mental yang kuat dan fleksibel."
            },
            "bobot_esai_per_soal": {
                "e1": 30,
                "e2": 40,
                "e3": 30 
            },
            "bobot_pilihan_ganda_per_soal": 10 
        }
        with open(kunci_jawaban_path, 'w', encoding='utf-8') as f_kunci:
            json.dump(contoh_kunci, f_kunci, indent=4, ensure_ascii=False)
        print(f"File '{kunci_jawaban_path}' contoh telah dibuat.")


    soal_pilihan_ok = os.path.exists("soal_pilihan.json")
    soal_esai_ok = os.path.exists("soal_esai.json")
    kunci_jawaban_ok = os.path.exists(kunci_jawaban_path)


    if not soal_pilihan_ok and not soal_esai_ok: 
        tkmb.showerror("File Error", "File soal tidak ditemukan. Aplikasi tidak bisa dimulai.")
    elif not kunci_jawaban_ok:
        tkmb.showerror("File Error", f"File '{kunci_jawaban_path}' tidak ditemukan. Aplikasi tidak bisa dimulai.")
    else:
        if not soal_pilihan_ok:
            tkmb.showwarning("File Warning", "File 'soal_pilihan.json' tidak ditemukan. Hanya soal esai yang akan dimuat (jika ada).")
        if not soal_esai_ok:
            tkmb.showwarning("File Warning", "File 'soal_esai.json' tidak ditemukan. Hanya soal pilihan ganda yang akan dimuat (jika ada).")
        
        app = LoginPage()
        app.mainloop()
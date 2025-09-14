import tkinter
import tkinter.filedialog
import tkinter.messagebox
import customtkinter
from youtube_comment_downloader import YoutubeCommentDownloader
from textblob import TextBlob
import pandas as pd
import threading
import os
import re # Untuk validasi URL sederhana

# --- Konfigurasi Awal CustomTkinter ---
customtkinter.set_appearance_mode("System")
customtkinter.set_default_color_theme("blue")

class YouTubeCommentScraperApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.title("YouTube Comment Scraper & Sentiment Analysis")
        self.geometry("800x750") # LebarxTinggi

        # --- Variabel GUI ---
        self.url_var = customtkinter.StringVar()
        self.sort_by_var = customtkinter.StringVar(value="Teratas") # Default "Top comments"
        self.max_comments_var = customtkinter.StringVar(value="100") # Default 100 komentar
        self.output_csv_path_var = customtkinter.StringVar()

        # Variabel untuk menampilkan hasil ringkasan
        self.total_processed_var = customtkinter.StringVar(value="Total Komentar Diproses: 0")
        self.positive_summary_var = customtkinter.StringVar(value="Positif: 0 (0.0%)")
        self.neutral_summary_var = customtkinter.StringVar(value="Netral: 0 (0.0%)")
        self.negative_summary_var = customtkinter.StringVar(value="Negatif: 0 (0.0%)")


        # --- Layout Utama ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0) # Frame input
        self.grid_rowconfigure(1, weight=0) # Frame output CSV
        self.grid_rowconfigure(2, weight=0) # Frame tombol aksi
        self.grid_rowconfigure(3, weight=0) # Frame ringkasan hasil
        self.grid_rowconfigure(4, weight=0) # Progress bar
        self.grid_rowconfigure(5, weight=1) # Textbox log

        self._create_input_frame()
        self._create_output_csv_frame()
        self._create_action_buttons_frame()
        self._create_summary_frame()

        self.progress_bar = customtkinter.CTkProgressBar(self, mode="indeterminate")
        # self.progress_bar.grid(...) akan dipanggil saat proses

        self._create_log_textbox()

        self._log_status("Selamat Datang! Masukkan URL Video YouTube untuk memulai.")
        self._log_status("Catatan: Analisis sentimen TextBlob bekerja optimal untuk teks berbahasa Inggris.")


    def _create_input_frame(self):
        input_frame = customtkinter.CTkFrame(self)
        input_frame.grid(row=0, column=0, padx=10, pady=(10,5), sticky="ew")
        input_frame.grid_columnconfigure(1, weight=1) # Kolom untuk entry agar bisa expand

        customtkinter.CTkLabel(input_frame, text="URL Video YouTube:").grid(row=0, column=0, padx=10, pady=5, sticky="w")
        self.url_entry = customtkinter.CTkEntry(input_frame, textvariable=self.url_var, placeholder_text="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.url_entry.grid(row=0, column=1, columnspan=3, padx=10, pady=5, sticky="ew")

        customtkinter.CTkLabel(input_frame, text="Urutkan Komentar:").grid(row=1, column=0, padx=10, pady=5, sticky="w")
        self.sort_by_optionmenu = customtkinter.CTkOptionMenu(input_frame, variable=self.sort_by_var, values=["Teratas", "Terbaru"])
        self.sort_by_optionmenu.grid(row=1, column=1, padx=10, pady=5, sticky="w")

        customtkinter.CTkLabel(input_frame, text="Max Komentar (0=semua):").grid(row=1, column=2, padx=10, pady=5, sticky="w")
        self.max_comments_entry = customtkinter.CTkEntry(input_frame, textvariable=self.max_comments_var, width=100)
        self.max_comments_entry.grid(row=1, column=3, padx=10, pady=5, sticky="w")


    def _create_output_csv_frame(self):
        output_frame = customtkinter.CTkFrame(self)
        output_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        output_frame.grid_columnconfigure(1, weight=1)

        self.save_csv_button = customtkinter.CTkButton(output_frame, text="Simpan CSV Sebagai...", command=self._ask_save_csv_file)
        self.save_csv_button.grid(row=0, column=0, padx=10, pady=10)

        self.output_csv_path_label = customtkinter.CTkLabel(output_frame, textvariable=self.output_csv_path_var, wraplength=550, anchor="w", text="Lokasi output CSV belum dipilih")
        self.output_csv_path_label.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.output_csv_path_var.set("Lokasi output CSV belum dipilih.")


    def _create_action_buttons_frame(self):
        action_frame = customtkinter.CTkFrame(self, fg_color="transparent") # Transparan agar tidak ada background frame tambahan
        action_frame.grid(row=2, column=0, padx=10, pady=5, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1) # Untuk menengahkan grup tombol
        action_frame.grid_columnconfigure(1, weight=1)
        action_frame.grid_columnconfigure(2, weight=1)


        self.start_button = customtkinter.CTkButton(action_frame, text="Mulai Scraping & Analisis", command=self._start_scraping_process)
        self.start_button.grid(row=0, column=0, padx=10, pady=10, sticky="e")

        self.clear_button = customtkinter.CTkButton(action_frame, text="Bersihkan Input & Log", command=self._clear_all)
        self.clear_button.grid(row=0, column=1, padx=10, pady=10, sticky="w")


    def _create_summary_frame(self):
        summary_frame = customtkinter.CTkFrame(self)
        summary_frame.grid(row=3, column=0, padx=10, pady=5, sticky="ew")
        summary_frame.grid_columnconfigure((0,1,2,3), weight=1) # Distribusi kolom agar merata

        customtkinter.CTkLabel(summary_frame, text="--- Ringkasan Analisis Sentimen ---", font=customtkinter.CTkFont(weight="bold")).grid(row=0, column=0, columnspan=4, padx=10, pady=(10,0))

        customtkinter.CTkLabel(summary_frame, textvariable=self.total_processed_var).grid(row=1, column=0, columnspan=4, padx=10, pady=2)
        customtkinter.CTkLabel(summary_frame, textvariable=self.positive_summary_var, text_color="green").grid(row=2, column=0, padx=5, pady=2, sticky="ew")
        customtkinter.CTkLabel(summary_frame, textvariable=self.neutral_summary_var, text_color="gray").grid(row=2, column=1, padx=5, pady=2, sticky="ew")
        customtkinter.CTkLabel(summary_frame, textvariable=self.negative_summary_var, text_color="red").grid(row=2, column=2, padx=5, pady=2, sticky="ew")


    def _create_log_textbox(self):
        self.log_textbox = customtkinter.CTkTextbox(self, height=200, wrap=tkinter.WORD) # Tinggi diperbesar
        self.log_textbox.grid(row=5, column=0, padx=10, pady=(5,10), sticky="nsew")
        self.log_textbox.configure(state=customtkinter.DISABLED)


    def _log_status(self, message):
        if self.log_textbox.winfo_exists():
            self.log_textbox.configure(state=customtkinter.NORMAL)
            self.log_textbox.insert(tkinter.END, f"{message}\n")
            self.log_textbox.see(tkinter.END)
            self.log_textbox.configure(state=customtkinter.DISABLED)
        print(message)

    def _clear_all(self):
        self.url_var.set("")
        self.output_csv_path_var.set("Lokasi output CSV belum dipilih.")
        # Reset summary vars
        self.total_processed_var.set("Total Komentar Diproses: 0")
        self.positive_summary_var.set("Positif: 0 (0.0%)")
        self.neutral_summary_var.set("Netral: 0 (0.0%)")
        self.negative_summary_var.set("Negatif: 0 (0.0%)")

        if self.log_textbox.winfo_exists():
            self.log_textbox.configure(state=customtkinter.NORMAL)
            self.log_textbox.delete("1.0", tkinter.END)
            self.log_textbox.configure(state=customtkinter.DISABLED)
        self._log_status("Input dan log dibersihkan.")


    def _ask_save_csv_file(self):
        # Ambil sugesti nama file dari URL jika memungkinkan
        url = self.url_var.get()
        suggested_filename = "komentar_youtube_sentimen"
        if url:
            try:
                # Coba ekstrak ID video atau bagian path yang relevan untuk nama file
                if "watch?v=" in url:
                    video_id = url.split("watch?v=")[1].split("&")[0].split("#")[0]
                    suggested_filename = f"komentar_{video_id}_sentimen"
                else: # Jika URL lebih pendek atau format lain
                    base_name = url.split("/")[-1].split("?")[0].split("#")[0]
                    if base_name:
                         suggested_filename = f"komentar_{base_name}_sentimen"
            except Exception:
                pass # Biarkan suggested_filename default jika parsing gagal

        filepath = tkinter.filedialog.asksaveasfilename(
            title="Simpan File CSV Sebagai...",
            initialfile=f"{suggested_filename}.csv",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filepath:
            self.output_csv_path_var.set(filepath)
            self._log_status(f"File output CSV akan disimpan sebagai: {filepath}")
        else:
            self._log_status("Pemilihan lokasi output CSV dibatalkan.")


    def _validate_inputs(self):
        url = self.url_var.get().strip()
        # Validasi URL YouTube sederhana
        youtube_regex = re.compile(
            r'^(https?://)?(www\.)?(youtube|youtu|youtube-nocookie)\.(com|be)/(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})')
        if not url or not youtube_regex.match(url):
            tkinter.messagebox.showerror("Input Error", "URL Video YouTube tidak valid.")
            self._log_status("Error: URL Video YouTube tidak valid.")
            return False

        try:
            max_c = int(self.max_comments_var.get().strip())
            if max_c < 0:
                raise ValueError
        except ValueError:
            tkinter.messagebox.showerror("Input Error", "Max Komentar harus berupa angka non-negatif (0 untuk semua).")
            self._log_status("Error: Max Komentar tidak valid.")
            return False

        output_path = self.output_csv_path_var.get().strip()
        if not output_path or output_path == "Lokasi output CSV belum dipilih.":
            tkinter.messagebox.showerror("Input Error", "Lokasi file output CSV belum ditentukan.")
            self._log_status("Error: Lokasi output CSV belum dipilih.")
            return False
        return True

    def _toggle_ui_elements(self, is_scraping):
        """Mengaktifkan atau menonaktifkan elemen UI selama scraping."""
        state = customtkinter.DISABLED if is_scraping else customtkinter.NORMAL
        text = "Memproses..." if is_scraping else "Mulai Scraping & Analisis"

        self.start_button.configure(state=state, text=text)
        self.clear_button.configure(state=state)
        self.url_entry.configure(state=state)
        self.sort_by_optionmenu.configure(state=state)
        self.max_comments_entry.configure(state=state)
        self.save_csv_button.configure(state=state)

        if is_scraping:
            self.progress_bar.grid(row=4, column=0, padx=10, pady=(5,0), sticky="ew")
            self.progress_bar.start()
        else:
            self.progress_bar.stop()
            self.progress_bar.grid_forget()


    def _start_scraping_process(self):
        if not self._validate_inputs():
            return

        self._toggle_ui_elements(is_scraping=True)
        self._log_status("Memulai proses scraping dan analisis sentimen...")

        scraping_thread = threading.Thread(
            target=self._perform_scraping_and_analysis_thread,
            daemon=True
        )
        scraping_thread.start()

    def _perform_scraping_and_analysis_thread(self):
        try:
            video_url = self.url_var.get().strip()
            sort_option_str = self.sort_by_var.get()
            sort_by_code = 0 if sort_option_str == "Teratas" else 1 # 0 for top, 1 for newest
            max_comments_to_fetch = int(self.max_comments_var.get().strip())
            if max_comments_to_fetch == 0: # Jika 0, berarti ambil semua
                max_comments_to_fetch = None
            
            output_file_path = self.output_csv_path_var.get().strip()

            self.after(0, self._log_status, f"Mengambil komentar dari: {video_url} (Urutan: {sort_option_str})")
            
            downloader = YoutubeCommentDownloader()
            comments_generator = downloader.get_comments_from_url(video_url, sort_by=sort_by_code)
            
            comments_data = []
            count_positive = 0
            count_negative = 0
            count_neutral = 0
            comments_processed_count = 0

            for i, comment in enumerate(comments_generator):
                if max_comments_to_fetch and comments_processed_count >= max_comments_to_fetch:
                    self.after(0, self._log_status, f"Mencapai batas maksimal {max_comments_to_fetch} komentar.")
                    break
                
                text = comment['text']
                # Analisis sentimen dengan TextBlob
                polarity = TextBlob(text).sentiment.polarity

                if polarity > 0.05: # Sedikit threshold agar tidak terlalu banyak netral
                    label = "Positif"
                    count_positive += 1
                elif polarity < -0.05:
                    label = "Negatif"
                    count_negative += 1
                else:
                    label = "Netral"
                    count_neutral += 1
                
                comments_data.append({'Komentar': text, 'Sentimen': label, 'Polarity': polarity})
                comments_processed_count += 1

                if comments_processed_count % 20 == 0: # Update log setiap 20 komentar
                    self.after(0, self._log_status, f"Memproses komentar ke-{comments_processed_count}...")
            
            self.after(0, self._log_status, f"Total {comments_processed_count} komentar selesai diproses dan dianalisis.")

            if comments_processed_count == 0:
                self.after(0, self._log_status, "Tidak ada komentar yang ditemukan atau berhasil diproses.")
                self.after(0, tkinter.messagebox.showinfo, "Info", "Tidak ada komentar yang ditemukan untuk video ini.")
                return # Keluar jika tidak ada komentar

            df = pd.DataFrame(comments_data)

            total = comments_processed_count
            percent_pos = round((count_positive / total) * 100, 1) if total > 0 else 0
            percent_net = round((count_neutral / total) * 100, 1) if total > 0 else 0
            percent_neg = round((count_negative / total) * 100, 1) if total > 0 else 0

            # Update GUI Summary
            self.after(0, self.total_processed_var.set, f"Total Komentar Diproses: {total}")
            self.after(0, self.positive_summary_var.set, f"Positif: {count_positive} ({percent_pos}%)")
            self.after(0, self.neutral_summary_var.set, f"Netral: {count_neutral} ({percent_net}%)")
            self.after(0, self.negative_summary_var.set, f"Negatif: {count_negative} ({percent_neg}%)")


            summary_data_list = [
                {'Komentar': f"TOTAL POSITIF: {count_positive} ({percent_pos}%)", 'Sentimen': '', 'Polarity': None},
                {'Komentar': f"TOTAL NETRAL: {count_neutral} ({percent_net}%)", 'Sentimen': '', 'Polarity': None},
                {'Komentar': f"TOTAL NEGATIF: {count_negative} ({percent_neg}%)", 'Sentimen': '', 'Polarity': None}
            ]
            summary_df = pd.DataFrame(summary_data_list)
            
            # Gabungkan data utama, baris kosong, lalu ringkasan
            df_final = pd.concat([df, pd.DataFrame([{'Komentar': '', 'Sentimen': '', 'Polarity': None}]), summary_df], ignore_index=True)

            df_final.to_csv(output_file_path, index=False, encoding='utf-8-sig')
            self.after(0, self._log_status, f"✅ Berhasil! Komentar dan analisis sentimen disimpan ke: {output_file_path}")
            self.after(0, tkinter.messagebox.showinfo, "Sukses", f"Komentar berhasil disimpan dan dianalisis ke:\n{output_file_path}")

        except Exception as e:
            error_message = f"❌ Terjadi error: {e}"
            self.after(0, self._log_status, error_message)
            self.after(0, tkinter.messagebox.showerror, "Error Proses", error_message)
        finally:
            self.after(0, self._toggle_ui_elements, False) # Kembalikan UI ke state normal


    def on_closing(self):
        # Tambahkan logika jika ada proses yang perlu dihentikan sebelum menutup
        # Untuk saat ini, karena thread adalah daemon, ia akan berhenti saat program utama keluar.
        self.destroy()


if __name__ == "__main__":
    app = YouTubeCommentScraperApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
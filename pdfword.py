import customtkinter as ctk
import tkinter
from tkinter import filedialog, messagebox
import os
import logging
import threading
import pandas as pd
from docx import Document as DocxDocument 
from docx.shared import Pt
from pdf2docx import Converter as PdfToDocxConverter
from PIL import Image # Untuk fitur Gambar ke PDF
import img2pdf # Untuk fitur Gambar ke PDF
import pypdf # Untuk fitur PDF ke Teks
from docx2pdf import convert as docx_to_pdf_convert # Untuk fitur DOCX ke PDF
import subprocess # Ditambahkan untuk LibreOffice
import platform # Ditambahkan untuk cek OS


# --- Konfigurasi Logging untuk GUI ---
class CTkTextboxHandler(logging.Handler):
    def __init__(self, textbox):
        super().__init__()
        self.textbox = textbox
        self.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    def emit(self, record):
        msg = self.format(record)
        if self.textbox.winfo_exists():
            self.textbox.master.after(0, self._insert_text, msg + "\n")

    def _insert_text(self, msg):
        if self.textbox.winfo_exists():
            self.textbox.configure(state="normal")
            self.textbox.insert(tkinter.END, msg)
            self.textbox.see(tkinter.END)
            self.textbox.configure(state="disabled")

# --- Fungsi Konversi ---

def convert_pdf_to_word_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi PDF ke Word: {input_path}")
        app_instance.update_progress_from_thread(0.1)
        
        cv = PdfToDocxConverter(input_path)
        cv.convert(output_path, start=0, end=None)
        cv.close()
        
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi PDF ke Word selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"File berhasil dikonversi ke Word:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'pdf2docx' tidak ditemukan. Silakan install: pip install pdf2docx", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'pdf2docx' tidak ditemukan. Pastikan sudah terinstal.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi PDF ke Word: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi PDF ke Word:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_excel_to_word_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi Excel ke Word: {input_path}")
        app_instance.update_progress_from_thread(0.1)

        xls = pd.ExcelFile(input_path)
        doc = DocxDocument()
        total_sheets = len(xls.sheet_names)

        for i, sheet_name in enumerate(xls.sheet_names):
            app_instance.update_log_from_thread(f"Memproses sheet: {sheet_name} ({i+1}/{total_sheets})")
            df = pd.read_excel(xls, sheet_name=sheet_name)
            
            doc.add_heading(f'Sheet: {sheet_name}', level=1)
            if not df.empty:
                table = doc.add_table(rows=1, cols=len(df.columns))
                table.style = 'TableGrid' 
                for col_idx, column_name in enumerate(df.columns):
                    table.cell(0, col_idx).text = str(column_name)
                    table.cell(0, col_idx).paragraphs[0].runs[0].font.bold = True
                for _, row in df.iterrows():
                    cells = table.add_row().cells
                    for col_idx, value in enumerate(row):
                        cells[col_idx].text = str(value if pd.notna(value) else "") 
            doc.add_paragraph() 
            app_instance.update_progress_from_thread(0.1 + (0.8 * (i + 1) / total_sheets))
        
        doc.save(output_path)
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi Excel ke Word selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"File berhasil dikonversi ke Word:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'pandas' atau 'python-docx' tidak ditemukan.", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'pandas' atau 'python-docx' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi Excel ke Word: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi Excel ke Word:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_word_to_excel_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi Word ke Excel: {input_path}")
        app_instance.update_progress_from_thread(0.1)

        doc = DocxDocument(input_path)
        
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            total_tables = len(doc.tables)
            if total_tables == 0:
                app_instance.update_log_from_thread("⚠️ Tidak ada tabel ditemukan di dokumen Word.", logging.WARNING)
            
            for i, table in enumerate(doc.tables):
                app_instance.update_log_from_thread(f"Memproses tabel {i+1}/{total_tables}")
                data = []
                for row in table.rows:
                    row_data = [cell.text for cell in row.cells]
                    data.append(row_data)
                
                if data:
                    df = pd.DataFrame(data)
                    df.to_excel(writer, sheet_name=f'Tabel_{i+1}', index=False, header=False) 
                app_instance.update_progress_from_thread(0.1 + (0.8 * (i + 1) / max(1, total_tables)))
        
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi Word ke Excel selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"File berhasil dikonversi ke Excel:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'python-docx' atau 'pandas'/'openpyxl' tidak ditemukan.", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'python-docx', 'pandas', atau 'openpyxl' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi Word ke Excel: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi Word ke Excel:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_docx_to_pdf_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi DOCX ke PDF: {input_path}")
        app_instance.update_progress_from_thread(0.1)
        
        conversion_successful = False
        error_message_detail = ""
        current_os = platform.system()
        
        # Urutan metode berdasarkan OS
        methods_to_try = []
        if current_os == "Windows":
            methods_to_try = ["docx2pdf", "libreoffice"]
        elif current_os in ["Linux", "Darwin"]: # Darwin adalah macOS
            methods_to_try = ["libreoffice", "docx2pdf"]
        else: # OS tidak dikenal, coba keduanya
            methods_to_try = ["libreoffice", "docx2pdf"]

        for method in methods_to_try:
            if conversion_successful:
                break # Jika sudah berhasil, hentikan percobaan

            app_instance.update_log_from_thread(f"Mencoba konversi menggunakan metode: {method}...")
            
            if method == "libreoffice":
                try:
                    output_dir = os.path.dirname(output_path)
                    os.makedirs(output_dir, exist_ok=True)
                    
                    temp_pdf_name_by_libre = os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
                    temp_pdf_full_path_by_libre = os.path.join(output_dir, temp_pdf_name_by_libre)

                    if os.path.exists(temp_pdf_full_path_by_libre):
                        os.remove(temp_pdf_full_path_by_libre)
                    if os.path.exists(output_path) and temp_pdf_full_path_by_libre != output_path:
                         os.remove(output_path)

                    subprocess.run([
                        "libreoffice", "--headless", "--convert-to", "pdf",
                        "--outdir", output_dir, input_path
                    ], check=True, timeout=60)

                    if os.path.exists(temp_pdf_full_path_by_libre):
                        if temp_pdf_full_path_by_libre != output_path:
                            if os.path.exists(output_path):
                                os.remove(output_path)
                            os.rename(temp_pdf_full_path_by_libre, output_path)
                            app_instance.update_log_from_thread(f"File hasil LibreOffice '{temp_pdf_name_by_libre}' diubah namanya menjadi '{os.path.basename(output_path)}'.")
                        conversion_successful = True
                        app_instance.update_log_from_thread("Konversi dengan LibreOffice berhasil.")
                    elif os.path.exists(output_path):
                         conversion_successful = True
                         app_instance.update_log_from_thread("Konversi dengan LibreOffice berhasil (file output ditemukan).")
                    else:
                        error_message_detail = "LibreOffice selesai tetapi file output yang diharapkan tidak ditemukan."
                        app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
                except FileNotFoundError: 
                    error_message_detail = "Perintah 'libreoffice' tidak ditemukan. Pastikan LibreOffice terinstal dan ada di PATH sistem."
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
                except subprocess.CalledProcessError as e_sub:
                    error_message_detail = f"LibreOffice gagal (kode: {e_sub.returncode}). stderr: {e_sub.stderr}"
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
                except subprocess.TimeoutExpired:
                    error_message_detail = "Konversi dengan LibreOffice melebihi batas waktu (60 detik)."
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
                except Exception as e_libre:
                    error_message_detail = f"Gagal konversi dengan LibreOffice: {e_libre}"
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)

            elif method == "docx2pdf":
                try:
                    docx_to_pdf_convert(input_path, output_path)
                    conversion_successful = True
                    app_instance.update_log_from_thread("Konversi dengan docx2pdf berhasil.")
                except ImportError:
                    error_message_detail = "Pustaka 'docx2pdf' tidak ditemukan."
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
                except Exception as e_d2p: # Tangkap semua error dari docx2pdf
                    error_message_detail = f"Gagal konversi dengan docx2pdf: {e_d2p}"
                    app_instance.update_log_from_thread(f"⚠️ {error_message_detail}", logging.WARNING)
        
        if conversion_successful:
            if os.path.exists(output_path): 
                app_instance.update_progress_from_thread(1.0)
                app_instance.update_log_from_thread(f"✅ Konversi DOCX ke PDF selesai. Disimpan di: {output_path}")
                app_instance.show_message_from_thread("Sukses", f"File berhasil dikonversi ke PDF:\n{output_path}")
            else:
                app_instance.update_log_from_thread(f"⚠️ Konversi dilaporkan sukses, tapi file output tidak ditemukan di: {output_path}", logging.WARNING)
                app_instance.show_message_from_thread("Peringatan", f"Konversi mungkin berhasil, tapi file output tidak ditemukan di path yang diharapkan:\n{output_path}", error=True)
        else:
            final_error_msg = "Semua metode konversi DOCX ke PDF gagal."
            if "Perintah 'libreoffice' tidak ditemukan" in error_message_detail:
                 final_error_msg += "\n- Pastikan LibreOffice terinstal dan 'libreoffice' ada di PATH sistem Anda."
            if "Pustaka 'docx2pdf' tidak ditemukan" in error_message_detail or "COMError" in error_message_detail: # COMError sering muncul di non-Windows untuk docx2pdf
                 final_error_msg += "\n- Untuk docx2pdf, pastikan pustaka terinstal. Di Windows, MS Word mungkin diperlukan. Di Linux/macOS, ini kurang andal."
            if error_message_detail and final_error_msg == "Semua metode konversi DOCX ke PDF gagal.":
                final_error_msg += f"\nDetail error terakhir: {error_message_detail}"

            app_instance.update_log_from_thread(f"❌ Gagal total konversi DOCX ke PDF: {final_error_msg}", logging.ERROR)
            app_instance.show_message_from_thread("Error Konversi Gagal", f"Tidak dapat mengonversi DOCX ke PDF.\n{final_error_msg}", error=True)

    except Exception as e_outer: 
        app_instance.update_log_from_thread(f"❌ Error tak terduga dalam tugas konversi DOCX ke PDF: {e_outer}", logging.ERROR)
        app_instance.show_message_from_thread("Error Kritis", f"Terjadi error tak terduga:\n{e_outer}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()


def convert_images_to_pdf_task(input_paths, output_path, app_instance): # input_paths adalah list/tuple
    try:
        app_instance.update_log_from_thread(f"Memulai konversi Gambar ke PDF untuk {len(input_paths)} file.")
        app_instance.update_progress_from_thread(0.1)

        if not input_paths:
            app_instance.update_log_from_thread("⚠️ Tidak ada gambar yang dipilih.", logging.WARNING)
            app_instance.show_message_from_thread("Input Kosong", "Tidak ada file gambar yang dipilih.", error=True)
            app_instance.conversion_finished_from_thread()
            return 

        image_bytes_list = []
        total_images = len(input_paths)
        for i, img_path in enumerate(input_paths):
            app_instance.update_log_from_thread(f"Memproses gambar: {os.path.basename(img_path)} ({i+1}/{total_images})")
            try:
                with open(img_path, "rb") as img_file:
                    image_bytes_list.append(img_file.read())
            except Exception as e_img:
                app_instance.update_log_from_thread(f"❌ Gagal membaca gambar {img_path}: {e_img}", logging.ERROR)
            app_instance.update_progress_from_thread(0.1 + (0.7 * (i + 1) / total_images))

        if not image_bytes_list:
            app_instance.update_log_from_thread("⚠️ Tidak ada gambar yang berhasil diproses.", logging.WARNING)
            app_instance.show_message_from_thread("Error Gambar", "Tidak ada file gambar yang berhasil dibaca.", error=True)
            app_instance.conversion_finished_from_thread() 
            return


        with open(output_path, "wb") as f:
            f.write(img2pdf.convert(image_bytes_list))
        
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi Gambar ke PDF selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"{len(image_bytes_list)} gambar berhasil dikonversi ke PDF:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'Pillow' atau 'img2pdf' tidak ditemukan.", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'Pillow' atau 'img2pdf' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi Gambar ke PDF: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi Gambar ke PDF:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_pdf_to_text_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi PDF ke Teks: {input_path}")
        app_instance.update_progress_from_thread(0.1)
        
        text_content = ""
        with open(input_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            num_pages = len(reader.pages)
            if num_pages == 0:
                 app_instance.update_log_from_thread(f"⚠️ PDF '{input_path}' tidak memiliki halaman atau tidak bisa dibaca.", logging.WARNING)
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text: 
                    text_content += page_text + "\n"
                app_instance.update_progress_from_thread(0.1 + (0.8 * (i + 1) / max(1, num_pages))) 
        
        with open(output_path, 'w', encoding='utf-8') as out_file:
            out_file.write(text_content)
            
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi PDF ke Teks selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"File berhasil dikonversi ke Teks:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'PyPDF2' tidak ditemukan. Silakan install: pip install PyPDF2", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'PyPDF2' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi PDF ke Teks: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi PDF ke Teks:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_excel_to_csv_task(input_path, output_folder, app_instance): 
    try:
        app_instance.update_log_from_thread(f"Memulai konversi Excel ke CSV: {input_path}")
        app_instance.update_progress_from_thread(0.1)

        xls = pd.ExcelFile(input_path)
        sheet_names = xls.sheet_names
        total_sheets = len(sheet_names)

        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            app_instance.update_log_from_thread(f"Folder output dibuat: {output_folder}")

        for i, sheet_name in enumerate(sheet_names):
            app_instance.update_log_from_thread(f"Memproses sheet: {sheet_name} ({i+1}/{total_sheets})")
            df = pd.read_excel(xls, sheet_name=sheet_name)
            
            safe_sheet_name = "".join(c if c.isalnum() else "_" for c in sheet_name)
            csv_output_path = os.path.join(output_folder, f"{safe_sheet_name}.csv")
            
            df.to_csv(csv_output_path, index=False, encoding='utf-8')
            app_instance.update_log_from_thread(f"Sheet '{sheet_name}' disimpan sebagai {csv_output_path}")
            app_instance.update_progress_from_thread(0.1 + (0.8 * (i + 1) / max(1, total_sheets)))
        
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi Excel ke CSV selesai. File CSV disimpan di folder: {output_folder}")
        app_instance.show_message_from_thread("Sukses", f"Semua sheet berhasil dikonversi ke CSV di folder:\n{output_folder}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'pandas' tidak ditemukan.", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'pandas' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi Excel ke CSV: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi Excel ke CSV:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()

def convert_csv_to_excel_task(input_path, output_path, app_instance):
    try:
        app_instance.update_log_from_thread(f"Memulai konversi CSV ke Excel: {input_path}")
        app_instance.update_progress_from_thread(0.1)

        df = pd.read_csv(input_path)
        app_instance.update_progress_from_thread(0.5) 
        
        df.to_excel(output_path, index=False, engine='openpyxl')
        
        app_instance.update_progress_from_thread(1.0)
        app_instance.update_log_from_thread(f"✅ Konversi CSV ke Excel selesai. Disimpan di: {output_path}")
        app_instance.show_message_from_thread("Sukses", f"File CSV berhasil dikonversi ke Excel:\n{output_path}")
    except ImportError:
        app_instance.update_log_from_thread("❌ Error: Pustaka 'pandas' atau 'openpyxl' tidak ditemukan.", logging.ERROR)
        app_instance.show_message_from_thread("Error Pustaka", "Pustaka 'pandas' atau 'openpyxl' tidak ditemukan.", error=True)
    except Exception as e:
        app_instance.update_log_from_thread(f"❌ Gagal konversi CSV ke Excel: {e}", logging.ERROR)
        app_instance.show_message_from_thread("Error Konversi", f"Gagal mengonversi CSV ke Excel:\n{e}", error=True)
    finally:
        app_instance.conversion_finished_from_thread()


# --- Kelas Aplikasi GUI ---
class FileConverterApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("File Converter Pro")
        self.geometry("950x700") 
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1) 
        self.grid_rowconfigure(0, weight=1)    

        self.input_file_path = tkinter.StringVar()
        self.input_file_paths_list = [] 
        self.output_file_path_var = tkinter.StringVar() 
        self.current_conversion_type = None

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkScrollableFrame(self, width=220, corner_radius=0) 
        self.sidebar_frame.grid(row=0, column=0, rowspan=2, sticky="nsw")

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Konverter File", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.pack(padx=20, pady=(20, 10)) 

        conversion_buttons_config = [
            ("PDF ke Word", "pdf_to_word"),
            ("Excel ke Word", "excel_to_word"),
            ("Word ke Excel", "word_to_excel"),
            ("DOCX ke PDF", "docx_to_pdf"),
            ("Gambar ke PDF", "images_to_pdf"),
            ("PDF ke Teks", "pdf_to_text"),
            ("Excel ke CSV", "excel_to_csv"),
            ("CSV ke Excel", "csv_to_excel"),
        ]
        
        self.conversion_buttons = {}
        for text, type_id in conversion_buttons_config:
            button = ctk.CTkButton(self.sidebar_frame, text=text, command=lambda t=type_id: self.select_conversion_type(t))
            button.pack(padx=20, pady=7, fill="x")
            self.conversion_buttons[type_id] = button
        
        # --- Content Frame ---
        self.content_frame = ctk.CTkFrame(self, corner_radius=10)
        self.content_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.content_frame.grid_columnconfigure(1, weight=1) 
        self.content_frame.grid_rowconfigure(3, weight=1) 

        self.select_tool_label = ctk.CTkLabel(self.content_frame, text="Pilih jenis konversi dari sidebar.", font=ctk.CTkFont(size=16))
        self.select_tool_label.grid(row=0, column=0, columnspan=3, padx=20, pady=20, sticky="n")
        
        self.input_file_label = ctk.CTkLabel(self.content_frame, text="File Input:")
        self.input_file_entry = ctk.CTkEntry(self.content_frame, textvariable=self.input_file_path, state="readonly")
        self.browse_input_button = ctk.CTkButton(self.content_frame, text="Pilih File...", command=self.browse_input_file)

        self.output_file_label = ctk.CTkLabel(self.content_frame, text="File/Folder Output:") 
        self.output_file_entry = ctk.CTkEntry(self.content_frame, textvariable=self.output_file_path_var) 
        self.browse_output_button = ctk.CTkButton(self.content_frame, text="Simpan Sebagai...", command=self.browse_output_file)

        self.convert_button = ctk.CTkButton(self.content_frame, text="Mulai Konversi", command=self.start_conversion_thread)
        
        self.log_textbox = ctk.CTkTextbox(self.content_frame, state="disabled", wrap="word", height=200)
        self.progressbar = ctk.CTkProgressBar(self.content_frame, orientation="horizontal")
        self.progressbar.set(0)

        self.logger = logging.getLogger("FileConverterAppLogger")
        self.logger.setLevel(logging.INFO)
        if (self.logger.hasHandlers()):
            self.logger.handlers.clear()
        self.textbox_handler = CTkTextboxHandler(self.log_textbox)
        self.logger.addHandler(self.textbox_handler)

    def select_conversion_type(self, conversion_type):
        self.current_conversion_type = conversion_type
        self.input_file_path.set("") 
        self.output_file_path_var.set("") 
        self.input_file_paths_list = [] 
        self.progressbar.set(0)

        if self.select_tool_label.winfo_exists():
            self.select_tool_label.grid_forget()

        self.input_file_label.grid(row=0, column=0, padx=10, pady=(10,0), sticky="w")
        self.input_file_entry.grid(row=0, column=1, padx=10, pady=(10,0), sticky="ew")
        self.browse_input_button.grid(row=0, column=2, padx=10, pady=(10,0))

        self.output_file_label.grid(row=1, column=0, padx=10, pady=(5,0), sticky="w")
        self.output_file_entry.grid(row=1, column=1, padx=10, pady=(5,0), sticky="ew")
        self.browse_output_button.grid(row=1, column=2, padx=10, pady=(5,0))
        
        self.convert_button.grid(row=2, column=0, columnspan=3, padx=10, pady=10)
        self.log_textbox.grid(row=3, column=0, columnspan=3, padx=10, pady=5, sticky="nsew")
        self.progressbar.grid(row=4, column=0, columnspan=3, padx=10, pady=(5,10), sticky="ew")

        title_prefix = "File Converter Pro - "
        input_placeholder = "Pilih file..."
        output_placeholder = "Path output..."
        self.output_file_label.configure(text="File Output:") 
        self.browse_output_button.configure(text="Simpan Sebagai...")


        if conversion_type == "pdf_to_word":
            self.title(title_prefix + "PDF ke Word")
            input_placeholder = "Pilih file PDF..."
            output_placeholder = "Output file .docx..."
        elif conversion_type == "excel_to_word":
            self.title(title_prefix + "Excel ke Word")
            input_placeholder = "Pilih file Excel (.xlsx, .xls)..."
            output_placeholder = "Output file .docx..."
        elif conversion_type == "word_to_excel":
            self.title(title_prefix + "Word ke Excel")
            input_placeholder = "Pilih file Word (.docx)..."
            output_placeholder = "Output file .xlsx..."
        elif conversion_type == "docx_to_pdf":
            self.title(title_prefix + "DOCX ke PDF")
            input_placeholder = "Pilih file DOCX..."
            output_placeholder = "Output file .pdf..."
        elif conversion_type == "images_to_pdf":
            self.title(title_prefix + "Gambar ke PDF")
            input_placeholder = "Pilih file gambar (bisa >1)..."
            output_placeholder = "Output file .pdf..."
        elif conversion_type == "pdf_to_text":
            self.title(title_prefix + "PDF ke Teks")
            input_placeholder = "Pilih file PDF..."
            output_placeholder = "Output file .txt..."
        elif conversion_type == "excel_to_csv":
            self.title(title_prefix + "Excel ke CSV")
            input_placeholder = "Pilih file Excel (.xlsx, .xls)..."
            output_placeholder = "Pilih folder output untuk file CSV..."
            self.output_file_label.configure(text="Folder Output:")
            self.browse_output_button.configure(text="Pilih Folder...")
        elif conversion_type == "csv_to_excel":
            self.title(title_prefix + "CSV ke Excel")
            input_placeholder = "Pilih file CSV..."
            output_placeholder = "Output file .xlsx..."

        self.input_file_entry.configure(placeholder_text=input_placeholder)
        self.output_file_entry.configure(placeholder_text=output_placeholder)


    def browse_input_file(self):
        filetypes = []
        filepath = None
        filepaths_tuple = None 

        if self.current_conversion_type == "pdf_to_word":
            filetypes = [("PDF files", "*.pdf")]
        elif self.current_conversion_type == "excel_to_word":
            filetypes = [("Excel files", "*.xlsx *.xls")]
        elif self.current_conversion_type == "word_to_excel" or self.current_conversion_type == "docx_to_pdf":
            filetypes = [("Word files", "*.docx")]
        elif self.current_conversion_type == "images_to_pdf":
            filetypes = [("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff")]
            filepaths_tuple = filedialog.askopenfilenames(title="Pilih File Gambar", filetypes=filetypes) 
            if filepaths_tuple:
                self.input_file_paths_list = list(filepaths_tuple)
                self.input_file_path.set(f"{len(self.input_file_paths_list)} gambar dipilih")
                if self.input_file_paths_list:
                    first_file_dir = os.path.dirname(self.input_file_paths_list[0])
                    self.output_file_path_var.set(os.path.join(first_file_dir, "hasil_konversi_gambar.pdf"))
            return 
        elif self.current_conversion_type == "pdf_to_text":
            filetypes = [("PDF files", "*.pdf")]
        elif self.current_conversion_type == "excel_to_csv":
            filetypes = [("Excel files", "*.xlsx *.xls")]
        elif self.current_conversion_type == "csv_to_excel":
            filetypes = [("CSV files", "*.csv")]
        
        if not filepaths_tuple: 
            filepath = filedialog.askopenfilename(title="Pilih File Input", filetypes=filetypes)
        
        if filepath:
            self.input_file_path.set(filepath)
            self.input_file_paths_list = [filepath] 
            base, ext = os.path.splitext(filepath)
            
            if self.current_conversion_type == "pdf_to_word":
                self.output_file_path_var.set(base + ".docx")
            elif self.current_conversion_type == "excel_to_word":
                self.output_file_path_var.set(base + "_converted.docx")
            elif self.current_conversion_type == "word_to_excel":
                 self.output_file_path_var.set(base + "_converted.xlsx")
            elif self.current_conversion_type == "docx_to_pdf":
                self.output_file_path_var.set(base + ".pdf")
            elif self.current_conversion_type == "pdf_to_text":
                self.output_file_path_var.set(base + ".txt")
            elif self.current_conversion_type == "excel_to_csv":
                self.output_file_path_var.set(os.path.dirname(filepath)) 
            elif self.current_conversion_type == "csv_to_excel":
                self.output_file_path_var.set(base + ".xlsx")


    def browse_output_file(self):
        if self.current_conversion_type == "excel_to_csv":
            folderpath = filedialog.askdirectory(title="Pilih Folder Output untuk File CSV")
            if folderpath:
                self.output_file_path_var.set(folderpath)
            return

        default_ext = ""
        filetypes = []
        initial_file = os.path.basename(self.output_file_path_var.get() or "output")

        if self.current_conversion_type in ["pdf_to_word", "excel_to_word"]:
            default_ext = ".docx"; filetypes = [("Word Document", "*.docx")]
        elif self.current_conversion_type in ["word_to_excel", "csv_to_excel"]:
            default_ext = ".xlsx"; filetypes = [("Excel Workbook", "*.xlsx")]
        elif self.current_conversion_type in ["docx_to_pdf", "images_to_pdf"]:
            default_ext = ".pdf"; filetypes = [("PDF files", "*.pdf")]
        elif self.current_conversion_type == "pdf_to_text":
            default_ext = ".txt"; filetypes = [("Text files", "*.txt")]

        filepath = filedialog.asksaveasfilename(title="Simpan File Output Sebagai",
                                                 initialfile=initial_file,
                                                 defaultextension=default_ext,
                                                 filetypes=filetypes)
        if filepath:
            self.output_file_path_var.set(filepath)


    def start_conversion_thread(self):
        input_path_single = self.input_file_path.get() 
        output_path = self.output_file_path_var.get()

        if not self.current_conversion_type:
            tkinter.messagebox.showwarning("Belum Ada Pilihan", "Silakan pilih jenis konversi terlebih dahulu.")
            return
        
        if self.current_conversion_type == "images_to_pdf":
            if not self.input_file_paths_list:
                tkinter.messagebox.showwarning("Input Kosong", "Silakan pilih file gambar input.")
                return
        elif not input_path_single:
            tkinter.messagebox.showwarning("Input Kosong", "Silakan pilih file input.")
            return
            
        if not output_path:
            tkinter.messagebox.showwarning("Output Kosong", "Silakan tentukan path/folder file output.")
            return

        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("1.0", tkinter.END)
        self.log_textbox.configure(state="disabled")
        self.progressbar.set(0)
        self.convert_button.configure(state="disabled")
        for btn in self.sidebar_frame.winfo_children():
            if isinstance(btn, ctk.CTkButton):
                btn.configure(state="disabled")


        target_function = None
        args_for_task = ()

        if self.current_conversion_type == "pdf_to_word":
            target_function = convert_pdf_to_word_task
            args_for_task = (input_path_single, output_path, self)
        elif self.current_conversion_type == "excel_to_word":
            target_function = convert_excel_to_word_task
            args_for_task = (input_path_single, output_path, self)
        elif self.current_conversion_type == "word_to_excel":
            target_function = convert_word_to_excel_task
            args_for_task = (input_path_single, output_path, self)
        elif self.current_conversion_type == "docx_to_pdf":
            target_function = convert_docx_to_pdf_task
            args_for_task = (input_path_single, output_path, self)
        elif self.current_conversion_type == "images_to_pdf":
            target_function = convert_images_to_pdf_task
            args_for_task = (self.input_file_paths_list, output_path, self) 
        elif self.current_conversion_type == "pdf_to_text":
            target_function = convert_pdf_to_text_task
            args_for_task = (input_path_single, output_path, self)
        elif self.current_conversion_type == "excel_to_csv":
            target_function = convert_excel_to_csv_task
            args_for_task = (input_path_single, output_path, self) 
        elif self.current_conversion_type == "csv_to_excel":
            target_function = convert_csv_to_excel_task
            args_for_task = (input_path_single, output_path, self)
        
        if target_function:
            thread = threading.Thread(target=target_function, args=args_for_task, daemon=True)
            thread.start()
        else:
            self.update_log_from_thread(f"Jenis konversi '{self.current_conversion_type}' belum diimplementasikan.", logging.ERROR)
            self.conversion_finished_from_thread()


    def update_log_from_thread(self, message, level=logging.INFO):
        self.after(0, self.logger.log, level, message)

    def update_progress_from_thread(self, value):
        self.after(0, self.progressbar.set, value)

    def show_message_from_thread(self, title, message, error=False):
        if error:
            self.after(0, tkinter.messagebox.showerror, title, message)
        else:
            self.after(0, tkinter.messagebox.showinfo, title, message)
            
    def conversion_finished_from_thread(self):
        self.after(0, self._enable_ui_after_conversion)

    def _enable_ui_after_conversion(self):
        self.convert_button.configure(state="normal")
        for btn in self.sidebar_frame.winfo_children():
            if isinstance(btn, ctk.CTkButton):
                btn.configure(state="normal")


if __name__ == "__main__":
    app = FileConverterApp()
    app.mainloop()

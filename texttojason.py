import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import json
import re
import random
import string
from pathlib import Path
import os

class DatasetConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Dataset Converter - Folder & JSON Merger")
        self.root.geometry("1000x850")
        self.root.configure(bg="#f5f5f5")
        
        self.dataset_folder = ""
        self.dataset_files = []
        self.all_dataset_text = ""
        self.converted_data = []
        self.merged_json_data = []
        
        self.create_widgets()
        
    def create_widgets(self):
        # Header dengan visual menarik
        header_frame = tk.Frame(self.root, bg="#1976d2", relief="raised", bd=0)
        header_frame.pack(fill="x")
        
        tk.Label(
            header_frame, 
            text="🔄 Dataset Converter - Folder & JSON Merger", 
            font=("Arial", 18, "bold"),
            bg="#1976d2",
            fg="white",
            pady=15
        ).pack()
        
        # Frame utama dengan padding
        main_frame = tk.Frame(self.root, bg="#f5f5f5")
        main_frame.pack(pady=15, padx=20, fill="both", expand=True)
        
        # Notebook untuk tabbed interface
        self.notebook = tk.ttk.Notebook(main_frame)
        self.notebook.pack(fill="both", expand=True)
        
        # Tab 1: Folder Based Converter
        self.folder_frame = tk.Frame(self.notebook, bg="#f5f5f5")
        self.notebook.add(self.folder_frame, text="📁 Folder Converter")
        self.create_folder_tab()
        
        # Tab 2: JSON Merger
        self.merge_frame = tk.Frame(self.notebook, bg="#f5f5f5")
        self.notebook.add(self.merge_frame, text="🔗 JSON Merger")
        self.create_merge_tab()
        
        # Status bar
        self.status_label = tk.Label(
            self.root, 
            text="📁 Siap - Gunakan tab yang sesuai untuk kebutuhan Anda",
            font=("Arial", 9),
            bg="#e0e0e0",
            fg="#333",
            anchor="w",
            padx=15,
            pady=8
        )
        self.status_label.pack(side=tk.BOTTOM, fill="x")
    
    def create_folder_tab(self):
        """Membuat tab untuk folder based converter"""
        # Area informasi tentang folder selection
        info_frame = tk.Frame(self.folder_frame, bg="#e3f2fd", relief="ridge", bd=2)
        info_frame.pack(fill="x", pady=(0, 15))
        
        tk.Label(
            info_frame,
            text="📁 Pilih Folder yang Berisi File Dataset (.txt)\nAplikasi akan memproses semua file .txt dalam folder tersebut",
            font=("Arial", 12),
            bg="#e3f2fd",
            fg="#1976d2",
            pady=15
        ).pack()
        
        # Frame untuk memilih folder - Lebih menarik
        select_frame = tk.Frame(self.folder_frame, bg="#fff3e0", relief="ridge", bd=3, height=150)
        select_frame.pack(fill="x", pady=(0, 15))
        select_frame.pack_propagate(False)
        
        # Label utama untuk memilih folder
        tk.Label(
            select_frame, 
            text="📂 KLIK DI SINI UNTUK MEMILIH FOLDER DATASET",
            font=("Arial", 16, "bold"),
            bg="#fff3e0",
            fg="#e65100",
            pady=20
        ).pack(expand=True)
        
        tk.Label(
            select_frame,
            text="Hanya akan memproses file .txt dalam folder tersebut",
            font=("Arial", 10),
            bg="#fff3e0",
            fg="#666"
        ).pack()
        
        # Bind click event untuk seluruh frame
        select_frame.bind("<Button-1>", self.select_folder_dialog)
        for child in select_frame.winfo_children():
            child.bind("<Button-1>", self.select_folder_dialog)
        
        # Frame untuk kontrol
        control_frame = tk.Frame(self.folder_frame, bg="#f5f5f5")
        control_frame.pack(fill="x", pady=5)
        
        # Tombol kontrol
        tk.Button(
            control_frame,
            text="🔄 Refresh Folder",
            command=self.refresh_folder,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            control_frame,
            text="🗑️ Hapus Folder",
            command=self.clear_folder,
            bg="#f44336",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            control_frame,
            text="📂 Pilih Folder Lagi",
            command=self.select_folder_dialog,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        # Info folder dan file
        self.folder_info_label = tk.Label(
            control_frame,
            text="Belum ada folder yang dipilih",
            font=("Arial", 10),
            bg="#f5f5f5",
            fg="#666"
        )
        self.folder_info_label.pack(side=tk.RIGHT, padx=10)
        
        # Daftar file dengan frame khusus
        file_list_frame = tk.LabelFrame(self.folder_frame, text="📋 File .txt dalam Folder", font=("Arial", 12, "bold"))
        file_list_frame.pack(fill="x", pady=10)
        
        # Listbox dengan scrollbar
        listbox_frame = tk.Frame(file_list_frame)
        listbox_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.file_listbox = tk.Listbox(
            listbox_frame, 
            height=6, 
            font=("Arial", 10)
        )
        self.file_listbox.pack(side=tk.LEFT, fill="both", expand=True)
        
        # Scrollbar untuk listbox
        scrollbar = tk.Scrollbar(listbox_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.file_listbox.yview)
        
        # Progress dan status
        self.progress_frame = tk.Frame(self.folder_frame, bg="#f5f5f5")
        self.progress_frame.pack(fill="x", pady=5)
        
        self.progress_label = tk.Label(
            self.progress_frame, 
            text="Belum ada folder yang dipilih",
            font=("Arial", 9),
            bg="#f5f5f5",
            fg="#666"
        )
        self.progress_label.pack(side=tk.LEFT)
        
        # Tombol aksi utama dengan ukuran besar
        action_frame = tk.Frame(self.folder_frame, bg="#f5f5f5")
        action_frame.pack(pady=15)
        
        tk.Button(
            action_frame,
            text="🔄 Konversi ke JSON",
            command=self.convert_to_json,
            bg="#FF9800",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=12
        ).pack(side=tk.LEFT, padx=15)
        
        tk.Button(
            action_frame,
            text="💾 Simpan JSON",
            command=self.save_json,
            bg="#9C27B0",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=12
        ).pack(side=tk.LEFT, padx=15)
        
        # Area preview hasil
        preview_frame = tk.LabelFrame(self.folder_frame, text="🔍 Preview Dataset Gabungan", font=("Arial", 12, "bold"))
        preview_frame.pack(fill="both", expand=True, pady=10)
        
        self.text_area = scrolledtext.ScrolledText(
            preview_frame, 
            height=10, 
            font=("Arial", 10),
            wrap=tk.WORD
        )
        self.text_area.pack(fill="both", expand=True, padx=10, pady=10)
    
    def create_merge_tab(self):
        """Membuat tab untuk JSON merger"""
        # Area informasi tentang JSON merger
        info_frame = tk.Frame(self.merge_frame, bg="#e8f5e9", relief="ridge", bd=2)
        info_frame.pack(fill="x", pady=(0, 15))
        
        tk.Label(
            info_frame,
            text="🔗 Gabungkan Beberapa File JSON Dataset\nAplikasi akan menggabungkan semua data dari file JSON yang dipilih",
            font=("Arial", 12),
            bg="#e8f5e9",
            fg="#2e7d32",
            pady=15
        ).pack()
        
        # Frame untuk memilih file JSON - Lebih menarik
        select_frame = tk.Frame(self.merge_frame, bg="#f3e5f5", relief="ridge", bd=3, height=150)
        select_frame.pack(fill="x", pady=(0, 15))
        select_frame.pack_propagate(False)
        
        # Label utama untuk memilih file JSON
        tk.Label(
            select_frame, 
            text="🔗 KLIK DI SINI UNTUK MEMILIH FILE JSON",
            font=("Arial", 16, "bold"),
            bg="#f3e5f5",
            fg="#6a1b9a",
            pady=20
        ).pack(expand=True)
        
        tk.Label(
            select_frame,
            text="Pilih beberapa file JSON dataset untuk digabung",
            font=("Arial", 10),
            bg="#f3e5f5",
            fg="#666"
        ).pack()
        
        # Bind click event untuk seluruh frame
        select_frame.bind("<Button-1>", self.select_json_files)
        for child in select_frame.winfo_children():
            child.bind("<Button-1>", self.select_json_files)
        
        # Frame untuk kontrol JSON merger
        control_frame = tk.Frame(self.merge_frame, bg="#f5f5f5")
        control_frame.pack(fill="x", pady=5)
        
        # Tombol kontrol
        tk.Button(
            control_frame,
            text="🔄 Refresh File",
            command=self.refresh_json_files,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            control_frame,
            text="🗑️ Hapus Semua",
            command=self.clear_json_files,
            bg="#f44336",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        tk.Button(
            control_frame,
            text="🔗 Pilih File JSON",
            command=self.select_json_files,
            bg="#9c27b0",
            fg="white",
            font=("Arial", 10),
            padx=15
        ).pack(side=tk.LEFT, padx=5)
        
        # Info file counter
        self.json_file_counter_label = tk.Label(
            control_frame,
            text="0 file JSON dipilih",
            font=("Arial", 10),
            bg="#f5f5f5",
            fg="#666"
        )
        self.json_file_counter_label.pack(side=tk.RIGHT, padx=10)
        
        # Daftar file JSON
        file_list_frame = tk.LabelFrame(self.merge_frame, text="📋 File JSON yang Dipilih", font=("Arial", 12, "bold"))
        file_list_frame.pack(fill="x", pady=10)
        
        # Listbox dengan scrollbar
        listbox_frame = tk.Frame(file_list_frame)
        listbox_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.json_file_listbox = tk.Listbox(
            listbox_frame, 
            height=6, 
            font=("Arial", 10)
        )
        self.json_file_listbox.pack(side=tk.LEFT, fill="both", expand=True)
        
        # Scrollbar untuk listbox
        scrollbar = tk.Scrollbar(listbox_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.json_file_listbox.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.json_file_listbox.yview)
        
        # Progress dan status untuk merger
        self.merge_progress_frame = tk.Frame(self.merge_frame, bg="#f5f5f5")
        self.merge_progress_frame.pack(fill="x", pady=5)
        
        self.merge_progress_label = tk.Label(
            self.merge_progress_frame, 
            text="Belum ada file JSON yang dipilih",
            font=("Arial", 9),
            bg="#f5f5f5",
            fg="#666"
        )
        self.merge_progress_label.pack(side=tk.LEFT)
        
        # Tombol aksi utama untuk merger
        action_frame = tk.Frame(self.merge_frame, bg="#f5f5f5")
        action_frame.pack(pady=15)
        
        tk.Button(
            action_frame,
            text="🔗 Gabung JSON",
            command=self.merge_json_files,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=12
        ).pack(side=tk.LEFT, padx=15)
        
        tk.Button(
            action_frame,
            text="💾 Simpan JSON Gabungan",
            command=self.save_merged_json,
            bg="#2196F3",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=25,
            pady=12
        ).pack(side=tk.LEFT, padx=15)
        
        # Area preview hasil merger
        preview_frame = tk.LabelFrame(self.merge_frame, text="🔍 Preview JSON Gabungan", font=("Arial", 12, "bold"))
        preview_frame.pack(fill="both", expand=True, pady=10)
        
        self.merge_text_area = scrolledtext.ScrolledText(
            preview_frame, 
            height=10, 
            font=("Arial", 10),
            wrap=tk.WORD
        )
        self.merge_text_area.pack(fill="both", expand=True, padx=10, pady=10)
    
    # Methods for Folder Tab
    def select_folder_dialog(self, event=None):
        """Dialog untuk memilih folder"""
        folder_path = filedialog.askdirectory(
            title="Pilih Folder yang Berisi Dataset (.txt)"
        )
        
        if folder_path:
            self.load_folder(folder_path)
    
    def load_folder(self, folder_path):
        """Memuat folder dan semua file .txt di dalamnya"""
        self.dataset_folder = folder_path
        self.dataset_files = []
        
        try:
            # Cari semua file .txt dalam folder
            folder_path_obj = Path(folder_path)
            txt_files = list(folder_path_obj.glob("*.txt"))
            
            if not txt_files:
                messagebox.showwarning("Peringatan", "Tidak ditemukan file .txt dalam folder tersebut!")
                self.status_label.config(text="⚠️ Tidak ditemukan file .txt dalam folder")
                return
            
            # Urutkan file berdasarkan nama
            txt_files.sort()
            
            # Simpan path file
            self.dataset_files = [str(f) for f in txt_files]
            
            # Update UI
            self.update_folder_info()
            self.update_file_list()
            self.load_all_files_content()
            
            self.status_label.config(
                text=f"✅ Folder dipilih: {folder_path_obj.name} ({len(txt_files)} file .txt)"
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat folder: {str(e)}")
            self.status_label.config(text="❌ Error memuat folder")
    
    def update_folder_info(self):
        """Update informasi folder"""
        if self.dataset_folder:
            folder_name = Path(self.dataset_folder).name
            file_count = len(self.dataset_files)
            self.folder_info_label.config(
                text=f"📁 {folder_name} ({file_count} file .txt)"
            )
        else:
            self.folder_info_label.config(text="Belum ada folder yang dipilih")
    
    def update_file_list(self):
        """Memperbarui tampilan daftar file"""
        self.file_listbox.delete(0, tk.END)
        for i, file_path in enumerate(self.dataset_files, 1):
            filename = Path(file_path).name
            self.file_listbox.insert(tk.END, f"{i:2d}. {filename}")
    
    def load_all_files_content(self):
        """Memuat dan menggabungkan konten dari semua file"""
        self.all_dataset_text = ""
        total_files = len(self.dataset_files)
        
        if total_files == 0:
            self.progress_label.config(text="Belum ada file yang dipilih")
            self.text_area.delete(1.0, tk.END)
            return
        
        self.progress_label.config(text=f"🔄 Memuat {total_files} file...")
        self.root.update()
        
        error_count = 0
        loaded_count = 0
        
        for i, file_path in enumerate(self.dataset_files, 1):
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    self.all_dataset_text += content + "\n\n"
                loaded_count += 1
                self.progress_label.config(text=f"🔄 Memuat file {i}/{total_files}: {Path(file_path).name}")
                self.root.update()
            except UnicodeDecodeError:
                # Coba dengan encoding lain
                try:
                    with open(file_path, 'r', encoding='latin-1') as file:
                        content = file.read()
                        self.all_dataset_text += content + "\n\n"
                    loaded_count += 1
                    self.progress_label.config(text=f"🔄 Memuat file {i}/{total_files}: {Path(file_path).name} (latin-1)")
                    self.root.update()
                except Exception as e:
                    error_count += 1
                    self.progress_label.config(
                        text=f"❌ Error memuat {Path(file_path).name}: encoding error"
                    )
            except Exception as e:
                error_count += 1
                self.progress_label.config(
                    text=f"❌ Error memuat {Path(file_path).name}: {str(e)[:30]}..."
                )
        
        # Tampilkan konten gabungan
        self.text_area.delete(1.0, tk.END)
        if self.all_dataset_text:
            preview_text = self.all_dataset_text[:3000] + "..." if len(self.all_dataset_text) > 3000 else self.all_dataset_text
            self.text_area.insert(tk.END, preview_text)
        else:
            self.text_area.insert(tk.END, "Tidak ada konten yang bisa ditampilkan")
        
        summary = f"✅ {loaded_count} file dimuat"
        if error_count > 0:
            summary += f" | ❌ {error_count} error"
        self.progress_label.config(text=summary)
    
    def refresh_folder(self):
        """Refresh konten folder"""
        if self.dataset_folder:
            self.load_folder(self.dataset_folder)
            self.status_label.config(text="🔄 Folder telah di-refresh!")
        else:
            self.status_label.config(text="ℹ️ Tidak ada folder untuk di-refresh!")
    
    def clear_folder(self):
        """Menghapus folder yang dipilih"""
        if not self.dataset_folder:
            self.status_label.config(text="ℹ️ Tidak ada folder yang dipilih!")
            return
            
        if messagebox.askyesno("Konfirmasi", "Apakah Anda yakin ingin menghapus folder yang dipilih?"):
            self.dataset_folder = ""
            self.dataset_files = []
            self.all_dataset_text = ""
            self.file_listbox.delete(0, tk.END)
            self.text_area.delete(1.0, tk.END)
            self.status_label.config(text="🗑️ Folder telah dihapus!")
            self.progress_label.config(text="Belum ada folder yang dipilih")
            self.converted_data = []
            self.update_folder_info()
    
    def generate_random_id(self, length=8):
        """Generate random ID dengan panjang tertentu"""
        return ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    
    def convert_to_json(self):
        if not self.all_dataset_text:
            messagebox.showwarning("Peringatan", "Silakan pilih folder dataset terlebih dahulu!")
            return
            
        try:
            # Pisahkan berdasarkan pola ### USER
            sections = re.split(r'###\s*USER\s*', self.all_dataset_text)
            
            # Hapus bagian pertama jika kosong
            if sections and sections[0].strip() == "":
                sections = sections[1:]
                
            self.converted_data = []
            used_ids = set()
            total_sections = len(sections)
            
            if total_sections == 0:
                messagebox.showwarning("Peringatan", "Tidak ditemukan data yang bisa dikonversi!")
                return
            
            self.progress_label.config(text="🔄 Memulai konversi...")
            self.root.update()
            
            processed_count = 0
            for i, section in enumerate(sections, 1):
                # Cari bagian ASSISTANT
                user_match = re.match(r'(.*?)\s*###\s*ASSISTANT\s*(.*)', section, re.DOTALL)
                
                if user_match:
                    user_question = user_match.group(1).strip()
                    assistant_answer = user_match.group(2).strip()
                    
                    # Generate unique ID
                    while True:
                        random_id = self.generate_random_id()
                        if random_id not in used_ids:
                            used_ids.add(random_id)
                            break
                    
                    # Buat struktur JSON
                    conversation_entry = {
                        "id": random_id,
                        "conversations": [
                            {
                                "from": "human",
                                "value": user_question + "\n"
                            },
                            {
                                "from": "gpt",
                                "value": assistant_answer + "\n"
                            }
                        ]
                    }
                    
                    self.converted_data.append(conversation_entry)
                    processed_count += 1
                
                # Update progress setiap 5% atau pada akhir
                if i % max(1, total_sections // 20) == 0 or i == total_sections:
                    self.progress_label.config(text=f"🔄 Konversi: {i}/{total_sections} data diproses ({processed_count} valid)")
                    self.root.update()
            
            # Tampilkan hasil konversi
            self.progress_label.config(text=f"✅ Konversi selesai! {processed_count} data berhasil dikonversi")
            self.status_label.config(text=f"✅ Konversi berhasil! {processed_count} data telah dikonversi.")
            
            # Tampilkan info hasil
            result_info = f"🎉 Konversi Selesai!\n"
            result_info += f"📁 Folder: {Path(self.dataset_folder).name}\n"
            result_info += f"📊 Total file diproses: {len(self.dataset_files)}\n"
            result_info += f"📊 Total data hasil konversi: {processed_count}\n\n"
            
            if self.converted_data:
                sample = self.converted_data[0]
                result_info += "🔍 Contoh hasil konversi (data pertama):\n"
                result_info += json.dumps(sample, indent=2, ensure_ascii=False)[:800] + "..."
            
            messagebox.showinfo("Sukses", result_info)
            
        except Exception as e:
            error_msg = f"Gagal melakukan konversi: {str(e)}"
            messagebox.showerror("Error", error_msg)
            self.status_label.config(text="❌ Error dalam konversi")
            self.progress_label.config(text="")
    
    def save_json(self):
        if not self.converted_data:
            messagebox.showwarning("Peringatan", "Belum ada data yang dikonversi!")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Simpan File JSON",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    json.dump(self.converted_data, file, indent=2, ensure_ascii=False)
                messagebox.showinfo("Sukses", f"File JSON berhasil disimpan di:\n{file_path}")
                self.status_label.config(text=f"💾 File disimpan: {Path(file_path).name}")
                self.progress_label.config(text=f"✅ {len(self.converted_data)} data telah disimpan ke {Path(file_path).name}")
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan file: {str(e)}")
    
    # Methods for JSON Merger Tab
    def select_json_files(self, event=None):
        """Dialog untuk memilih file JSON"""
        file_paths = filedialog.askopenfilenames(
            title="Pilih File JSON Dataset",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_paths:
            self.add_json_files(file_paths)
    
    def add_json_files(self, file_paths):
        """Menambahkan file JSON ke daftar"""
        added_count = 0
        duplicate_files = []
        
        for file_path in file_paths:
            if file_path not in [f[0] for f in getattr(self, 'json_files_list', [])]:
                # Tambahkan ke list (path, nama_file)
                if not hasattr(self, 'json_files_list'):
                    self.json_files_list = []
                self.json_files_list.append((file_path, Path(file_path).name))
                added_count += 1
            else:
                duplicate_files.append(Path(file_path).name)
        
        self.update_json_file_list()
        self.update_json_file_counter()
        
        if added_count > 0:
            self.merge_progress_label.config(
                text=f"✅ {added_count} file JSON berhasil ditambahkan!"
            )
            
            if duplicate_files:
                self.merge_progress_label.config(
                    text=f"⚠️ File duplikat diabaikan: {len(duplicate_files)} file"
                )
        elif len(file_paths) > 0:
            self.merge_progress_label.config(text="ℹ️ Tidak ada file baru yang ditambahkan")
    
    def update_json_file_list(self):
        """Memperbarui tampilan daftar file JSON"""
        self.json_file_listbox.delete(0, tk.END)
        if hasattr(self, 'json_files_list'):
            for i, (file_path, filename) in enumerate(self.json_files_list, 1):
                self.json_file_listbox.insert(tk.END, f"{i:2d}. {filename}")
    
    def update_json_file_counter(self):
        """Update counter file JSON"""
        count = len(getattr(self, 'json_files_list', []))
        self.json_file_counter_label.config(text=f"{count} file JSON dipilih")
    
    def refresh_json_files(self):
        """Refresh daftar file JSON"""
        if hasattr(self, 'json_files_list') and self.json_files_list:
            self.merge_progress_label.config(text="🔄 Daftar file JSON di-refresh")
            self.status_label.config(text="🔄 File JSON telah di-refresh!")
        else:
            self.merge_progress_label.config(text="Belum ada file JSON yang dipilih")
            self.status_label.config(text="ℹ️ Tidak ada file JSON untuk di-refresh!")
    
    def clear_json_files(self):
        """Menghapus semua file JSON dari daftar"""
        if not hasattr(self, 'json_files_list') or not self.json_files_list:
            self.merge_progress_label.config(text="ℹ️ Tidak ada file JSON untuk dihapus!")
            self.status_label.config(text="ℹ️ Tidak ada file JSON untuk dihapus!")
            return
            
        if messagebox.askyesno("Konfirmasi", "Apakah Anda yakin ingin menghapus semua file JSON yang dipilih?"):
            self.json_files_list = []
            self.json_file_listbox.delete(0, tk.END)
            self.merge_text_area.delete(1.0, tk.END)
            self.merge_progress_label.config(text="🗑️ Semua file JSON telah dihapus!")
            self.status_label.config(text="🗑️ Semua file JSON telah dihapus!")
            self.merged_json_data = []
            self.update_json_file_counter()
    
    def merge_json_files(self):
        """Menggabungkan file JSON yang dipilih"""
        if not hasattr(self, 'json_files_list') or not self.json_files_list:
            messagebox.showwarning("Peringatan", "Silakan pilih file JSON terlebih dahulu!")
            return
            
        try:
            self.merged_json_data = []
            total_files = len(self.json_files_list)
            processed_files = 0
            total_items = 0
            
            self.merge_progress_label.config(text=f"🔄 Menggabungkan {total_files} file JSON...")
            self.root.update()
            
            for i, (file_path, filename) in enumerate(self.json_files_list, 1):
                try:
                    with open(file_path, 'r', encoding='utf-8') as file:
                        file_data = json.load(file)
                        
                        # Pastikan file_data adalah list
                        if isinstance(file_data, list):
                            # Tambahkan semua item dari file ini
                            for item in file_data:
                                self.merged_json_data.append(item)
                                total_items += 1
                            processed_files += 1
                        else:
                            # Jika bukan list, bungkus dalam list
                            self.merged_json_data.append(file_data)
                            total_items += 1
                            processed_files += 1
                    
                    self.merge_progress_label.config(
                        text=f"🔄 Menggabungkan: {i}/{total_files} file diproses ({total_items} item)"
                    )
                    self.root.update()
                    
                except Exception as e:
                    self.merge_progress_label.config(
                        text=f"❌ Error memproses {filename}: {str(e)[:50]}..."
                    )
                    self.root.update()
            
            # Tampilkan hasil penggabungan
            self.merge_progress_label.config(
                text=f"✅ Penggabungan selesai! {processed_files}/{total_files} file, {total_items} item"
            )
            self.status_label.config(
                text=f"✅ {processed_files} file JSON berhasil digabung, total {total_items} item!"
            )
            
            # Tampilkan preview
            self.merge_text_area.delete(1.0, tk.END)
            if self.merged_json_data:
                preview_data = self.merged_json_data[:3]  # Tampilkan 3 item pertama
                preview_text = json.dumps(preview_data, indent=2, ensure_ascii=False)
                if len(self.merged_json_data) > 3:
                    preview_text += f"\n\n... dan {len(self.merged_json_data) - 3} item lainnya"
                self.merge_text_area.insert(tk.END, preview_text)
            else:
                self.merge_text_area.insert(tk.END, "Tidak ada data yang bisa ditampilkan")
            
            # Tampilkan info hasil
            result_info = f"🔗 Penggabungan JSON Selesai!\n"
            result_info += f"📊 File diproses: {processed_files}/{total_files}\n"
            result_info += f"📊 Total item: {total_items}\n\n"
            
            if self.merged_json_data:
                result_info += "🔍 Contoh hasil penggabungan (3 item pertama):\n"
                sample_data = self.merged_json_data[:3]
                result_info += json.dumps(sample_data, indent=2, ensure_ascii=False)
            
            messagebox.showinfo("Sukses", result_info)
            
        except Exception as e:
            error_msg = f"Gagal melakukan penggabungan: {str(e)}"
            messagebox.showerror("Error", error_msg)
            self.status_label.config(text="❌ Error dalam penggabungan")
            self.merge_progress_label.config(text="")
    
    def save_merged_json(self):
        """Menyimpan file JSON yang sudah digabung"""
        if not self.merged_json_data:
            messagebox.showwarning("Peringatan", "Belum ada data JSON yang digabung!")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Simpan File JSON Gabungan",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    json.dump(self.merged_json_data, file, indent=2, ensure_ascii=False)
                messagebox.showinfo("Sukses", f"File JSON gabungan berhasil disimpan di:\n{file_path}")
                self.status_label.config(text=f"💾 File JSON gabungan disimpan: {Path(file_path).name}")
                self.merge_progress_label.config(
                    text=f"✅ {len(self.merged_json_data)} item telah disimpan ke {Path(file_path).name}"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan file: {str(e)}")

def main():
    root = tk.Tk()
    # Import ttk for Notebook
    import tkinter.ttk as ttk
    tk.ttk = ttk
    app = DatasetConverterApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

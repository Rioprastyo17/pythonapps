import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import os
import json
from datetime import datetime
import threading
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import subprocess

# Konfigurasi tema
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ComprehensiveMetadataExtractor:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("Comprehensive Metadata Extractor")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Variabel
        self.selected_file = ctk.StringVar()
        self.metadata_data = {}
        
        self.setup_ui()
        
    def setup_ui(self):
        # Frame utama
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header
        header_frame = ctk.CTkFrame(main_frame)
        header_frame.pack(fill="x", padx=10, pady=10)
        
        title_label = ctk.CTkLabel(
            header_frame, 
            text="Comprehensive Metadata Extractor", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=10)
        
        subtitle_label = ctk.CTkLabel(
            header_frame, 
            text="Ekstrak metadata lengkap dari foto, video, dan dokumen",
            font=ctk.CTkFont(size=14)
        )
        subtitle_label.pack()
        
        # File selection frame
        file_frame = ctk.CTkFrame(main_frame)
        file_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(file_frame, text="File:", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        file_input_frame = ctk.CTkFrame(file_frame, fg_color="transparent")
        file_input_frame.pack(fill="x", padx=10, pady=5)
        
        self.file_entry = ctk.CTkEntry(
            file_input_frame, 
            textvariable=self.selected_file,
            placeholder_text="Pilih file untuk diekstrak metadata-nya..."
        )
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        browse_button = ctk.CTkButton(
            file_input_frame,
            text="Browse",
            command=self.browse_file,
            width=100
        )
        browse_button.pack(side="right")
        
        # Action buttons
        button_frame = ctk.CTkFrame(main_frame)
        button_frame.pack(fill="x", padx=10, pady=10)
        
        self.extract_button = ctk.CTkButton(
            button_frame,
            text="Ekstrak Metadata Lengkap",
            command=self.extract_metadata_thread,
            height=40,
            font=ctk.CTkFont(weight="bold")
        )
        self.extract_button.pack(side="left", padx=5)
        
        self.save_button = ctk.CTkButton(
            button_frame,
            text="Simpan ke JSON",
            command=self.save_metadata,
            height=40,
            state="disabled"
        )
        self.save_button.pack(side="left", padx=5)
        
        self.clear_button = ctk.CTkButton(
            button_frame,
            text="Clear",
            command=self.clear_all,
            height=40
        )
        self.clear_button.pack(side="left", padx=5)
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(button_frame)
        self.progress_bar.pack(fill="x", padx=5, pady=10)
        self.progress_bar.set(0)
        
        # Status label
        self.status_label = ctk.CTkLabel(button_frame, text="", font=ctk.CTkFont(size=12))
        self.status_label.pack(pady=5)
        
        # Tab view untuk hasil
        self.tab_view = ctk.CTkTabview(main_frame)
        self.tab_view.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Tab 1: Tabel metadata
        self.tab_view.add("Metadata Table")
        self.setup_table_tab()
        
        # Tab 2: Raw JSON
        self.tab_view.add("Raw JSON")
        self.setup_json_tab()
        
        # Tab 3: File Info
        self.tab_view.add("File Info")
        self.setup_file_info_tab()
        
        # Tab 4: EXIF Details
        self.tab_view.add("EXIF Details")
        self.setup_exif_tab()
        
        # Tab 5: Technical Info
        self.tab_view.add("Technical Info")
        self.setup_technical_tab()
        
    def setup_table_tab(self):
        tab = self.tab_view.tab("Metadata Table")
        
        # Treeview untuk menampilkan metadata dalam tabel
        tree_frame = ctk.CTkFrame(tab)
        tree_frame.pack(fill="both", expand=True)
        
        # Scrollbars
        tree_scroll_y = ctk.CTkScrollbar(tree_frame, orientation="vertical")
        tree_scroll_y.pack(side="right", fill="y")
        
        tree_scroll_x = ctk.CTkScrollbar(tree_frame, orientation="horizontal")
        tree_scroll_x.pack(side="bottom", fill="x")
        
        # Treeview
        self.metadata_tree = ttk.Treeview(
            tree_frame,
            columns=("Category", "Key", "Value"),
            show="headings",
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set
        )
        
        tree_scroll_y.configure(command=self.metadata_tree.yview)
        tree_scroll_x.configure(command=self.metadata_tree.xview)
        
        self.metadata_tree.heading("Category", text="Category")
        self.metadata_tree.heading("Key", text="Key")
        self.metadata_tree.heading("Value", text="Value")
        self.metadata_tree.column("Category", width=150)
        self.metadata_tree.column("Key", width=200)
        self.metadata_tree.column("Value", width=400)
        
        self.metadata_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
    def setup_json_tab(self):
        tab = self.tab_view.tab("Raw JSON")
        
        # Text area untuk JSON
        text_frame = ctk.CTkFrame(tab)
        text_frame.pack(fill="both", expand=True)
        
        text_scroll = ctk.CTkScrollbar(text_frame, orientation="vertical")
        text_scroll.pack(side="right", fill="y")
        
        self.json_text = ctk.CTkTextbox(
            text_frame,
            wrap="none",
            yscrollcommand=text_scroll.set,
            font=ctk.CTkFont(family="Consolas", size=12)
        )
        text_scroll.configure(command=self.json_text.yview)
        self.json_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def setup_file_info_tab(self):
        tab = self.tab_view.tab("File Info")
        
        # Scrollable frame untuk file info
        info_frame = ctk.CTkScrollableFrame(tab)
        info_frame.pack(fill="both", expand=True)
        
        self.file_info_label = ctk.CTkLabel(
            info_frame,
            text="",
            justify="left",
            anchor="nw",
            font=ctk.CTkFont(size=14)
        )
        self.file_info_label.pack(fill="both", expand=True, padx=10, pady=10)
        
    def setup_exif_tab(self):
        tab = self.tab_view.tab("EXIF Details")
        
        # Scrollable frame untuk EXIF info
        exif_frame = ctk.CTkScrollableFrame(tab)
        exif_frame.pack(fill="both", expand=True)
        
        self.exif_label = ctk.CTkLabel(
            exif_frame,
            text="",
            justify="left",
            anchor="nw",
            font=ctk.CTkFont(size=12)
        )
        self.exif_label.pack(fill="both", expand=True, padx=10, pady=10)
        
    def setup_technical_tab(self):
        tab = self.tab_view.tab("Technical Info")
        
        # Scrollable frame untuk technical info
        tech_frame = ctk.CTkScrollableFrame(tab)
        tech_frame.pack(fill="both", expand=True)
        
        self.tech_label = ctk.CTkLabel(
            tech_frame,
            text="",
            justify="left",
            anchor="nw",
            font=ctk.CTkFont(size=12)
        )
        self.tech_label.pack(fill="both", expand=True, padx=10, pady=10)
        
    def browse_file(self):
        file_path = filedialog.askopenfilename(
            title="Pilih File",
            filetypes=[
                ("All Files", "*.*"),
                ("Image Files", "*.jpg *.jpeg *.png *.tiff *.tif *.bmp *.gif *.webp"),
                ("Video Files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm *.m4v"),
                ("Document Files", "*.pdf *.doc *.docx *.xls *.xlsx *.ppt *.pptx"),
                ("Audio Files", "*.mp3 *.wav *.flac *.aac *.ogg *.wma")
            ]
        )
        
        if file_path:
            self.selected_file.set(file_path)
            self.status_label.configure(text=f"File dipilih: {os.path.basename(file_path)}")
            
    def extract_file_system_metadata(self, file_path):
        """Ekstrak metadata sistem file"""
        try:
            stat = os.stat(file_path)
            return {
                'file_name': os.path.basename(file_path),
                'file_path': file_path,
                'file_directory': os.path.dirname(file_path),
                'file_extension': os.path.splitext(file_path)[1].lower(),
                'file_size_bytes': stat.st_size,
                'file_size_formatted': self.format_file_size(stat.st_size),
                'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'accessed_time': datetime.fromtimestamp(stat.st_atime).isoformat(),
                'file_permissions': oct(stat.st_mode)[-3:],
                'owner_id': stat.st_uid,
                'group_id': stat.st_gid,
                'inode': stat.st_ino,
                'device': stat.st_dev,
                'hard_links': stat.st_nlink
            }
        except Exception as e:
            return {'error': f'Failed to extract file system metadata: {str(e)}'}
    
    def extract_image_metadata(self, file_path):
        """Ekstrak metadata gambar secara komprehensif"""
        metadata = {}
        
        try:
            # File system metadata
            metadata['file_system'] = self.extract_file_system_metadata(file_path)
            
            # Basic image info
            with Image.open(file_path) as img:
                metadata['image_info'] = {
                    'format': img.format,
                    'mode': img.mode,
                    'size': img.size,
                    'width': img.width,
                    'height': img.height,
                    'is_animated': getattr(img, 'is_animated', False),
                    'n_frames': getattr(img, 'n_frames', 1)
                }
                
                # EXIF data
                exif_data = img._getexif()
                if exif_data is not None:
                    exif_dict = {}
                    for tag_id, value in exif_data.items():
                        tag = TAGS.get(tag_id, tag_id)
                        if isinstance(value, bytes):
                            try:
                                # Coba decode sebagai string
                                value = value.decode('utf-8')
                            except:
                                # Jika gagal, simpan sebagai info bytes
                                try:
                                    value = f"[Binary Data] {len(value)} bytes"
                                except:
                                    value = str(value)
                        exif_dict[tag] = value
                        
                        # GPS Info khusus
                        if tag == 'GPSInfo':
                            gps_data = {}
                            for gps_tag_id, gps_value in value.items():
                                gps_tag = GPSTAGS.get(gps_tag_id, gps_tag_id)
                                gps_data[gps_tag] = str(gps_value)
                            exif_dict['GPSInfo'] = gps_data
                    
                    metadata['exif'] = exif_dict
                
                # Informasi tambahan dari image
                try:
                    metadata['additional_info'] = {
                        'format_description': img.format_description if hasattr(img, 'format_description') else None,
                        'has_transparency': img.mode in ('RGBA', 'LA', 'P') or 'transparency' in img.info
                    }
                except:
                    pass
                    
        except Exception as e:
            metadata['error'] = f'Failed to extract image metadata: {str(e)}'
            
        return metadata
    
    def extract_video_metadata(self, file_path):
        """Ekstrak metadata video secara komprehensif"""
        metadata = {}
        
        try:
            # File system metadata
            metadata['file_system'] = self.extract_file_system_metadata(file_path)
            
            # Gunakan ffprobe untuk ekstrak metadata video
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                file_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                ffprobe_data = json.loads(result.stdout)
                metadata['ffprobe'] = ffprobe_data
                
                # Format data lebih mudah dibaca
                if 'format' in ffprobe_data:
                    format_info = ffprobe_data['format']
                    metadata['video_format'] = {
                        'format_name': format_info.get('format_name'),
                        'format_long_name': format_info.get('format_long_name'),
                        'duration': format_info.get('duration'),
                        'duration_formatted': self.format_duration(format_info.get('duration', 0)),
                        'bit_rate': format_info.get('bit_rate'),
                        'size': format_info.get('size'),
                        'tags': format_info.get('tags', {})
                    }
                
                # Stream info
                if 'streams' in ffprobe_data:
                    streams = []
                    for stream in ffprobe_data['streams']:
                        stream_info = {
                            'codec_type': stream.get('codec_type'),
                            'codec_name': stream.get('codec_name'),
                            'codec_long_name': stream.get('codec_long_name'),
                            'profile': stream.get('profile'),
                            'width': stream.get('width'),
                            'height': stream.get('height'),
                            'coded_width': stream.get('coded_width'),
                            'coded_height': stream.get('coded_height'),
                            'duration': stream.get('duration'),
                            'bit_rate': stream.get('bit_rate'),
                            'sample_rate': stream.get('sample_rate'),
                            'channels': stream.get('channels'),
                            'tags': stream.get('tags', {})
                        }
                        streams.append(stream_info)
                    metadata['streams'] = streams
                    
            else:
                metadata['error'] = 'Failed to extract video metadata with ffprobe'
                
        except subprocess.TimeoutExpired:
            metadata['error'] = 'Timeout while extracting video metadata'
        except FileNotFoundError:
            metadata['error'] = 'FFmpeg not found. Please install FFmpeg'
        except Exception as e:
            metadata['error'] = f'Failed to extract video metadata: {str(e)}'
            
        return metadata
    
    def identify_file_type(self, file_path):
        """Identifikasi tipe file secara komprehensif"""
        _, ext = os.path.splitext(file_path.lower())
        
        image_ext = ['.jpg', '.jpeg', '.tiff', '.tif', '.png', '.bmp', '.gif', '.webp']
        video_ext = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v']
        audio_ext = ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma']
        
        if ext in image_ext:
            return 'image'
        elif ext in video_ext:
            return 'video'
        elif ext in audio_ext:
            return 'audio'
        else:
            return 'generic'
    
    def format_file_size(self, size_bytes):
        """Format ukuran file dengan satuan yang sesuai"""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.2f} {size_names[i]}"
    
    def format_duration(self, duration_str):
        """Format durasi dari detik ke HH:MM:SS"""
        try:
            if duration_str is None:
                return "N/A"
            duration = float(duration_str)
            hours = int(duration // 3600)
            minutes = int((duration % 3600) // 60)
            seconds = int(duration % 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        except:
            return str(duration_str)
    
    def extract_metadata_thread(self):
        if not self.selected_file.get():
            messagebox.showerror("Error", "Silakan pilih file terlebih dahulu!")
            return
            
        # Disable buttons dan tampilkan progress
        self.extract_button.configure(state="disabled")
        self.progress_bar.set(0.2)
        self.status_label.configure(text="Mengekstrak metadata...")
        
        # Jalankan di thread terpisah
        thread = threading.Thread(target=self.extract_metadata_process)
        thread.daemon = True
        thread.start()
    
    def extract_metadata_process(self):
        try:
            file_path = self.selected_file.get()
            file_type = self.identify_file_type(file_path)
            
            self.progress_bar.set(0.4)
            
            if file_type == 'image':
                self.metadata_data = self.extract_image_metadata(file_path)
            elif file_type == 'video':
                self.metadata_data = self.extract_video_metadata(file_path)
            else:
                # Generic file metadata
                self.metadata_data = {
                    'file_system': self.extract_file_system_metadata(file_path),
                    'file_type': 'generic'
                }
            
            self.progress_bar.set(1.0)
            self.status_label.configure(text="Ekstraksi selesai!")
            
            # Update UI di thread utama
            self.root.after(100, self.update_display)
            
        except Exception as e:
            self.progress_bar.set(0)
            self.status_label.configure(text=f"Error: {str(e)}")
            messagebox.showerror("Error", f"Gagal mengekstrak metadata: {str(e)}")
        finally:
            self.root.after(100, lambda: self.extract_button.configure(state="normal"))
    
    def update_display(self):
        # Clear existing data
        for item in self.metadata_tree.get_children():
            self.metadata_tree.delete(item)
        
        self.json_text.delete("0.0", "end")
        self.file_info_label.configure(text="")
        self.exif_label.configure(text="")
        self.tech_label.configure(text="")
        
        # Display in table
        self.display_in_table(self.metadata_data)
        
        # Display JSON
        json_str = json.dumps(self.metadata_data, indent=2, default=str, ensure_ascii=False)
        self.json_text.insert("0.0", json_str)
        
        # Display file info
        file_info_text = self.format_file_info(self.metadata_data)
        self.file_info_label.configure(text=file_info_text)
        
        # Display EXIF info
        exif_text = self.format_exif_info(self.metadata_data)
        self.exif_label.configure(text=exif_text)
        
        # Display technical info
        tech_text = self.format_technical_info(self.metadata_data)
        self.tech_label.configure(text=tech_text)
        
        # Enable save button
        self.save_button.configure(state="normal")
        
    def display_in_table(self, data, category="", parent_key=""):
        if isinstance(data, dict):
            for key, value in data.items():
                current_key = f"{parent_key}.{key}" if parent_key else key
                current_category = category if category else key
                
                if isinstance(value, (dict, list)) and value:
                    if isinstance(value, dict):
                        # Untuk nested data, tambahkan sebagai parent node
                        self.display_in_table(value, current_category, current_key)
                    else:
                        # Untuk list, tampilkan item per item
                        for i, item in enumerate(value):
                            item_key = f"{current_key}[{i}]"
                            if isinstance(item, dict):
                                self.display_in_table(item, current_category, item_key)
                            else:
                                display_value = str(item) if item is not None else ""
                                if len(display_value) > 100:
                                    display_value = display_value[:100] + "..."
                                self.metadata_tree.insert("", "end", values=(current_category, item_key, display_value))
                else:
                    # Data sederhana
                    display_value = str(value) if value is not None else ""
                    if len(display_value) > 100:
                        display_value = display_value[:100] + "..."
                    self.metadata_tree.insert("", "end", values=(current_category, current_key, display_value))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                item_key = f"{parent_key}[{i}]"
                if isinstance(item, (dict, list)):
                    self.display_in_table(item, category, item_key)
                else:
                    display_value = str(item) if item is not None else ""
                    if len(display_value) > 100:
                        display_value = display_value[:100] + "..."
                    self.metadata_tree.insert("", "end", values=(category, item_key, display_value))
    
    def format_file_info(self, data):
        info_lines = []
        
        # File system info
        if 'file_system' in data:
            fs = data['file_system']
            info_lines.append("📁 FILE SYSTEM INFORMATION")
            info_lines.append("=" * 50)
            info_lines.append(f"📄 Nama File: {fs.get('file_name', 'N/A')}")
            info_lines.append(f"📂 Direktori: {fs.get('file_directory', 'N/A')}")
            info_lines.append(f"📦 Ekstensi: {fs.get('file_extension', 'N/A')}")
            info_lines.append(f"💾 Ukuran: {fs.get('file_size_formatted', 'N/A')}")
            info_lines.append(f"📅 Dibuat: {fs.get('created_time', 'N/A')}")
            info_lines.append(f"✏️  Diubah: {fs.get('modified_time', 'N/A')}")
            info_lines.append(f"👁️  Diakses: {fs.get('accessed_time', 'N/A')}")
            info_lines.append(f"🔒 Permissions: {fs.get('file_permissions', 'N/A')}")
            
        # Image info
        if 'image_info' in data:
            img = data['image_info']
            info_lines.append("\n📸 IMAGE INFORMATION")
            info_lines.append("=" * 50)
            info_lines.append(f"📐 Format: {img.get('format', 'N/A')}")
            info_lines.append(f"🎨 Mode: {img.get('mode', 'N/A')}")
            info_lines.append(f"📏 Dimensi: {img.get('width', 'N/A')} x {img.get('height', 'N/A')}")
            info_lines.append(f"🔄 Animated: {img.get('is_animated', 'N/A')}")
            info_lines.append(f"🎞️  Frames: {img.get('n_frames', 'N/A')}")
            
        # Video info
        if 'video_format' in data:
            vid = data['video_format']
            info_lines.append("\n🎬 VIDEO INFORMATION")
            info_lines.append("=" * 50)
            info_lines.append(f"📦 Format: {vid.get('format_long_name', 'N/A')}")
            info_lines.append(f"⏱️  Durasi: {vid.get('duration_formatted', 'N/A')}")
            info_lines.append(f"📶 Bitrate: {vid.get('bit_rate', 'N/A')}")
            info_lines.append(f"💾 Ukuran: {self.format_file_size(int(vid.get('size', 0))) if vid.get('size') else 'N/A'}")
            
        return "\n".join(info_lines) if info_lines else "Tidak ada informasi file"
    
    def format_exif_info(self, data):
        info_lines = []
        
        if 'exif' in data:
            exif = data['exif']
            info_lines.append("📸 EXIF INFORMATION")
            info_lines.append("=" * 50)
            
            # Camera info
            camera_info = []
            if 'Make' in exif:
                camera_info.append(f"📷 Merk: {exif['Make']}")
            if 'Model' in exif:
                camera_info.append(f"📱 Model: {exif['Model']}")
            if camera_info:
                info_lines.extend(camera_info)
                info_lines.append("")
            
            # Date and time
            date_info = []
            if 'DateTime' in exif:
                date_info.append(f"📅 Tanggal: {exif['DateTime']}")
            if 'DateTimeOriginal' in exif:
                date_info.append(f"🌟 Tanggal Asli: {exif['DateTimeOriginal']}")
            if 'DateTimeDigitized' in exif:
                date_info.append(f"💻 Tanggal Digital: {exif['DateTimeDigitized']}")
            if date_info:
                info_lines.extend(date_info)
                info_lines.append("")
            
            # Camera settings
            settings_info = []
            if 'ExposureTime' in exif:
                settings_info.append(f"⏱️  Exposure Time: {exif['ExposureTime']}")
            if 'FNumber' in exif:
                settings_info.append(f"🎯 F-Number: {exif['FNumber']}")
            if 'ISO' in exif:
                settings_info.append(f"🔍 ISO: {exif['ISO']}")
            if 'FocalLength' in exif:
                settings_info.append(f"📏 Focal Length: {exif['FocalLength']}")
            if 'Flash' in exif:
                settings_info.append(f"⚡ Flash: {exif['Flash']}")
            if settings_info:
                info_lines.append("⚙️  Camera Settings:")
                info_lines.extend(settings_info)
                info_lines.append("")
            
            # GPS Info
            if 'GPSInfo' in exif:
                gps = exif['GPSInfo']
                info_lines.append("📍 GPS INFORMATION:")
                for key, value in gps.items():
                    info_lines.append(f"   🌍 {key}: {value}")
                info_lines.append("")
            
            # All EXIF data
            info_lines.append("📋 ALL EXIF DATA:")
            info_lines.append("-" * 30)
            for key, value in exif.items():
                if key != 'GPSInfo':  # Sudah ditampilkan di atas
                    info_lines.append(f"   {key}: {value}")
                    
        else:
            info_lines.append("Tidak ada data EXIF")
            
        return "\n".join(info_lines)
    
    def format_technical_info(self, data):
        info_lines = []
        
        info_lines.append("🔧 TECHNICAL INFORMATION")
        info_lines.append("=" * 50)
        
        # File system technical info
        if 'file_system' in data:
            fs = data['file_system']
            info_lines.append("📁 FILE SYSTEM:")
            info_lines.append(f"   Inode: {fs.get('inode', 'N/A')}")
            info_lines.append(f"   Device: {fs.get('device', 'N/A')}")
            info_lines.append(f"   Hard Links: {fs.get('hard_links', 'N/A')}")
            info_lines.append(f"   Owner ID: {fs.get('owner_id', 'N/A')}")
            info_lines.append(f"   Group ID: {fs.get('group_id', 'N/A')}")
            info_lines.append("")
        
        # Streams info (video/audio)
        if 'streams' in data:
            info_lines.append("🎬 STREAMS:")
            for i, stream in enumerate(data['streams']):
                info_lines.append(f"   Stream {i}:")
                info_lines.append(f"      Codec: {stream.get('codec_long_name', 'N/A')}")
                info_lines.append(f"      Type: {stream.get('codec_type', 'N/A')}")
                if stream.get('width') and stream.get('height'):
                    info_lines.append(f"      Resolution: {stream['width']} x {stream['height']}")
                if stream.get('bit_rate'):
                    info_lines.append(f"      Bitrate: {stream['bit_rate']}")
                if stream.get('sample_rate'):
                    info_lines.append(f"      Sample Rate: {stream['sample_rate']}")
                if stream.get('channels'):
                    info_lines.append(f"      Channels: {stream['channels']}")
                info_lines.append("")
        
        # FFprobe raw data
        if 'ffprobe' in data:
            info_lines.append("📊 FFPROBE RAW DATA:")
            info_lines.append("   Available in Raw JSON tab")
            info_lines.append("")
        
        # Additional technical data
        if 'additional_info' in data:
            info_lines.append("🔍 ADDITIONAL INFO:")
            for key, value in data['additional_info'].items():
                info_lines.append(f"   {key}: {value}")
            info_lines.append("")
            
        # Error information
        if 'error' in data:
            info_lines.append("❌ ERRORS:")
            info_lines.append(f"   {data['error']}")
            
        return "\n".join(info_lines) if info_lines else "Tidak ada informasi teknis"
    
    def save_metadata(self):
        if not self.metadata_data:
            messagebox.showwarning("Warning", "Tidak ada metadata untuk disimpan!")
            return
            
        file_path = filedialog.asksaveasfilename(
            title="Simpan Metadata",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                # Tambahkan informasi ekstraksi
                save_data = {
                    'extraction_info': {
                        'timestamp': datetime.now().isoformat(),
                        'source_file': self.selected_file.get(),
                        'extractor_version': '1.0'
                    },
                    'metadata': self.metadata_data
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(save_data, f, indent=2, default=str, ensure_ascii=False)
                messagebox.showinfo("Sukses", f"Metadata berhasil disimpan ke:\n{file_path}")
                self.status_label.configure(text=f"Disimpan ke: {os.path.basename(file_path)}")
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan file: {str(e)}")
    
    def clear_all(self):
        self.selected_file.set("")
        self.metadata_data = {}
        
        # Clear displays
        for item in self.metadata_tree.get_children():
            self.metadata_tree.delete(item)
        self.json_text.delete("0.0", "end")
        self.file_info_label.configure(text="")
        self.exif_label.configure(text="")
        self.tech_label.configure(text="")
        
        # Reset UI
        self.progress_bar.set(0)
        self.status_label.configure(text="")
        self.save_button.configure(state="disabled")
        
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = ComprehensiveMetadataExtractor()
    app.run()

import customtkinter as ctk
from tkinter import filedialog, colorchooser, messagebox # Tetap gunakan dialog standar Tkinter
from PIL import Image, ImageTk, ImageOps
from rembg import remove
import io
import os

class BackgroundRemoverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Aplikasi Pengganti Background PowerFull (CTk)")
        self.root.geometry("1050x700") # Sedikit lebih lebar untuk mengakomodasi padding CTk

        # Variabel untuk menyimpan path dan objek gambar
        self.input_image_path = None
        self.original_pil_image = None # Gambar PIL asli
        self.processed_pil_image = None # Gambar PIL setelah diproses
        self.background_image_pil = None # Gambar PIL untuk background

        # Ukuran tampilan pratinjau
        self.preview_width = 400
        self.preview_height = 400

        # --- Frame Utama ---
        # Padding frame utama diatur saat pack
        main_frame = ctk.CTkFrame(root, fg_color="transparent") 
        main_frame.pack(expand=True, fill="both", padx=10, pady=10)

        # --- Frame Kontrol (Kiri) ---
        # Padding controls_frame diatur saat pack
        controls_frame = ctk.CTkFrame(main_frame, width=280) # Lebar sedikit disesuaikan
        controls_frame.pack(side="left", fill="y", anchor='nw', padx=(0, 10), pady=0)
        controls_frame.pack_propagate(False) 

        ctk.CTkLabel(controls_frame, text="Kontrol Gambar", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(10, 15))

        self.btn_select_image = ctk.CTkButton(controls_frame, text="1. Pilih Gambar Utama", command=self.select_image, font=ctk.CTkFont(size=13), fg_color="#4CAF50", hover_color="#45a049")
        self.btn_select_image.pack(fill="x", pady=7, padx=10)

        self.btn_remove_bg = ctk.CTkButton(controls_frame, text="2. Hapus Background (PNG)", command=self.remove_background_action, font=ctk.CTkFont(size=13), state="disabled", fg_color="#f44336", hover_color="#da3a2b")
        self.btn_remove_bg.pack(fill="x", pady=7, padx=10)

        self.btn_change_bg_color = ctk.CTkButton(controls_frame, text="3. Ganti Background Warna", command=self.change_background_color_action, font=ctk.CTkFont(size=13), state="disabled", fg_color="#2196F3", hover_color="#1e88e5")
        self.btn_change_bg_color.pack(fill="x", pady=7, padx=10)

        self.btn_change_bg_image = ctk.CTkButton(controls_frame, text="4. Ganti Background Gambar", command=self.change_background_image_action, font=ctk.CTkFont(size=13), state="disabled", fg_color="#FF9800", hover_color="#fb8c00")
        self.btn_change_bg_image.pack(fill="x", pady=7, padx=10)
        
        self.btn_save_image = ctk.CTkButton(controls_frame, text="5. Simpan Hasil Gambar", command=self.save_image, font=ctk.CTkFont(size=13, weight="bold"), state="disabled", fg_color="#009688", hover_color="#00796b")
        self.btn_save_image.pack(fill="x", pady=(20,7), padx=10)

        self.status_label = ctk.CTkLabel(controls_frame, text="Pilih gambar untuk memulai.", anchor="w", font=ctk.CTkFont(size=11), height=40, wraplength=260)
        self.status_label.pack(side="bottom", fill="x", pady=5, padx=10)

        # --- Frame Pratinjau (Kanan) ---
        # Padding preview_frame diatur saat pack
        preview_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        preview_frame.pack(side="right", expand=True, fill="both", padx=(0,0), pady=0) # padx kiri sudah dari controls_frame

        # Pratinjau Gambar Asli
        ctk.CTkLabel(preview_frame, text="Gambar Asli", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(0,5))
        self.original_image_label = ctk.CTkLabel(preview_frame, text="Belum ada gambar", 
                                                 fg_color=("gray85", "gray17"), # Warna bg light/dark
                                                 width=self.preview_width, height=self.preview_height,
                                                 corner_radius=8)
        self.original_image_label.pack(pady=5, expand=True)


        # Pratinjau Gambar Hasil
        ctk.CTkLabel(preview_frame, text="Gambar Hasil Proses", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(10,5))
        self.processed_image_label = ctk.CTkLabel(preview_frame, text="Hasil akan tampil di sini", 
                                                  fg_color=("gray80", "gray20"), 
                                                  width=self.preview_width, height=self.preview_height,
                                                  corner_radius=8)
        self.processed_image_label.pack(pady=5, expand=True)


    def _update_status(self, message):
        self.status_label.configure(text=message)
        self.root.update_idletasks() # Mungkin tidak selalu diperlukan dengan CTk, tapi aman

    def _resize_for_preview(self, pil_image):
        """Mengubah ukuran gambar PIL agar pas di pratinjau tanpa mengubah aspek rasio."""
        if not pil_image:
            return None
        
        img_copy = pil_image.copy()
        img_copy.thumbnail((self.preview_width, self.preview_height), Image.Resampling.LANCZOS)
        return img_copy

    def _display_image(self, pil_image, label_widget, is_original=False):
        if pil_image:
            display_image_pil = pil_image
            if pil_image.mode == 'RGBA' and not is_original:
                # Buat checkerboard background untuk visualisasi transparansi
                checker = self._create_checkerboard(pil_image.size)
                display_image_pil = Image.alpha_composite(checker, pil_image)
            
            resized_pil_image = self._resize_for_preview(display_image_pil)
            
            if resized_pil_image:
                # Buat CTkImage untuk light/dark mode (opsional, bisa juga langsung PhotoImage)
                # Di sini kita gunakan PhotoImage karena gambar dinamis
                tk_image = ImageTk.PhotoImage(resized_pil_image)
                label_widget.configure(image=tk_image, text="", 
                                       width=resized_pil_image.width, 
                                       height=resized_pil_image.height,
                                       fg_color="transparent") # Hapus bg color label agar checkerboard terlihat
                label_widget.image = tk_image 
            else:
                label_widget.configure(image=None, text="Gagal memuat pratinjau", 
                                       width=self.preview_width, height=self.preview_height,
                                       fg_color=("gray85", "gray17"))
        else:
            # Reset ke placeholder
            placeholder_text = "Belum ada gambar" if label_widget == self.original_image_label else "Hasil akan tampil di sini"
            fg_color_placeholder = ("gray85", "gray17") if label_widget == self.original_image_label else ("gray80", "gray20")
            label_widget.configure(image=None, text=placeholder_text, 
                                   width=self.preview_width, height=self.preview_height,
                                   fg_color=fg_color_placeholder)
        self.root.update_idletasks()

    def _create_checkerboard(self, size, square_size=10):
        """Membuat gambar checkerboard untuk background pratinjau transparan."""
        board = Image.new('RGBA', size)
        pixels = board.load()
        # Warna checkerboard disesuaikan sedikit untuk tema CTk
        color1 = (200, 200, 200, 255) if ctk.get_appearance_mode() == "Light" else (60, 60, 60, 255)
        color2 = (255, 255, 255, 255) if ctk.get_appearance_mode() == "Light" else (40, 40, 40, 255)
        for r_idx in range(size[1]):
            for c_idx in range(size[0]):
                if (r_idx // square_size) % 2 == (c_idx // square_size) % 2:
                    pixels[c_idx, r_idx] = color1
                else:
                    pixels[c_idx, r_idx] = color2
        return board

    def select_image(self):
        path = filedialog.askopenfilename(
            title="Pilih Gambar Utama",
            filetypes=(("Image files", "*.jpg *.jpeg *.png *.bmp *.gif *.tiff"), ("All files", "*.*"))
        )
        if not path:
            return

        self.input_image_path = path
        try:
            self._update_status(f"Memuat: {os.path.basename(path)}...")
            self.original_pil_image = Image.open(self.input_image_path)
            if self.original_pil_image.mode != 'RGBA': # Pastikan ada alpha channel jika tidak
                 self.original_pil_image = self.original_pil_image.convert('RGB') # Konversi ke RGB dulu jika bukan RGBA

            self._display_image(self.original_pil_image, self.original_image_label, is_original=True)
            
            self.processed_pil_image = None 
            self._display_image(None, self.processed_image_label) # Reset processed preview

            self.btn_remove_bg.configure(state="normal")
            self.btn_change_bg_color.configure(state="normal")
            self.btn_change_bg_image.configure(state="normal")
            self.btn_save_image.configure(state="disabled")
            self._update_status("Gambar dimuat. Pilih aksi selanjutnya.")
        except Exception as e:
            messagebox.showerror("Error Memuat Gambar", f"Gagal memuat gambar: {e}")
            self._update_status("Gagal memuat gambar.")
            self.input_image_path = None
            self.original_pil_image = None
            self._display_image(None, self.original_image_label)
            self.btn_remove_bg.configure(state="disabled")
            self.btn_change_bg_color.configure(state="disabled")
            self.btn_change_bg_image.configure(state="disabled")

    def _process_rembg(self):
        if not self.original_pil_image:
            messagebox.showwarning("Peringatan", "Pilih gambar utama terlebih dahulu.")
            return None
        
        self._update_status("Menghapus background (rembg)...")
        try:
            img_byte_arr = io.BytesIO()
            # rembg bekerja lebih baik dengan input yang memiliki alpha atau format yang mendukungnya seperti PNG
            # Jadi, jika gambar asli adalah RGB, kita bisa menyimpannya sebagai PNG ke buffer
            temp_original_for_rembg = self.original_pil_image.copy()
            if temp_original_for_rembg.mode == 'RGB':
                # Untuk konsistensi, rembg akan menambahkan alpha.
                # Tidak ada salahnya mengirim RGB, rembg akan handle.
                 temp_original_for_rembg.save(img_byte_arr, format='PNG') # Simpan sbg PNG ke buffer
            else: # Jika sudah RGBA atau P dengan transparansi
                 temp_original_for_rembg.save(img_byte_arr, format='PNG')
            
            input_bytes = img_byte_arr.getvalue()
            output_bytes = remove(input_bytes)
            
            result_pil_image = Image.open(io.BytesIO(output_bytes)).convert("RGBA")
            self._update_status("Background berhasil dihapus (rembg).")
            return result_pil_image
        except Exception as e:
            messagebox.showerror("Error Rembg", f"Gagal menghapus background via rembg: {e}")
            self._update_status(f"Error rembg: {e}")
            return None

    def remove_background_action(self):
        if not self.original_pil_image:
            messagebox.showwarning("Peringatan", "Pilih gambar utama terlebih dahulu.")
            return

        self.processed_pil_image = self._process_rembg()
        if self.processed_pil_image:
            self._display_image(self.processed_pil_image, self.processed_image_label)
            self.btn_save_image.configure(state="normal")
            self._update_status("Background dihapus. Siap disimpan (PNG).")
            self.save_image(is_transparent_result=True)


    def change_background_color_action(self):
        if not self.original_pil_image:
            messagebox.showwarning("Peringatan", "Pilih gambar utama terlebih dahulu.")
            return

        color_code = colorchooser.askcolor(title="Pilih Warna Background Baru")
        if not color_code or not color_code[0]: 
            self._update_status("Pemilihan warna dibatalkan.")
            return
        
        chosen_rgb_color = tuple(map(int, color_code[0])) 
        
        foreground_rgba = self._process_rembg()
        if not foreground_rgba:
            return

        self._update_status("Mengganti background dengan warna...")
        try:
            background_color_pil = Image.new("RGBA", foreground_rgba.size, chosen_rgb_color + (255,))
            self.processed_pil_image = Image.alpha_composite(background_color_pil, foreground_rgba)
            self._display_image(self.processed_pil_image, self.processed_image_label)
            self.btn_save_image.configure(state="normal")
            self._update_status("Background warna berhasil diganti.")
        except Exception as e:
            messagebox.showerror("Error Ganti Warna", f"Gagal mengganti warna background: {e}")
            self._update_status(f"Error ganti warna: {e}")


    def change_background_image_action(self):
        if not self.original_pil_image:
            messagebox.showwarning("Peringatan", "Pilih gambar utama terlebih dahulu.")
            return

        bg_path = filedialog.askopenfilename(
            title="Pilih Gambar Background Baru",
            filetypes=(("Image files", "*.jpg *.jpeg *.png *.bmp"), ("All files", "*.*"))
        )
        if not bg_path:
            self._update_status("Pemilihan gambar background dibatalkan.")
            return

        foreground_rgba = self._process_rembg()
        if not foreground_rgba:
            return

        self._update_status("Mengganti background dengan gambar...")
        try:
            self.background_image_pil = Image.open(bg_path).convert("RGBA") 

            target_w, target_h = foreground_rgba.size
            bg_w, bg_h = self.background_image_pil.size
            
            # Strategi: Scale background agar menutupi foreground, lalu crop.
            # Ini mirip dengan 'background-size: cover' di CSS.
            fg_aspect = target_w / target_h
            bg_aspect = bg_w / bg_h

            if fg_aspect > bg_aspect: # Foreground lebih lebar (atau sama tinggi tapi lebih lebar)
                new_bg_w = target_w
                new_bg_h = int(new_bg_w / bg_aspect)
            else: # Foreground lebih tinggi (atau sama lebar tapi lebih tinggi)
                new_bg_h = target_h
                new_bg_w = int(new_bg_h * bg_aspect)
            
            resized_bg = self.background_image_pil.resize((new_bg_w, new_bg_h), Image.Resampling.LANCZOS)
            
            # Crop ke tengah
            left = (new_bg_w - target_w) / 2
            top = (new_bg_h - target_h) / 2
            right = left + target_w
            bottom = top + target_h
            
            cropped_bg = resized_bg.crop((left, top, right, bottom))
            
            if cropped_bg.size != foreground_rgba.size: # Fallback jika ada masalah presisi float
                 cropped_bg = self.background_image_pil.resize(foreground_rgba.size, Image.Resampling.LANCZOS)

            self.processed_pil_image = Image.alpha_composite(cropped_bg.convert("RGBA"), foreground_rgba)
            self._display_image(self.processed_pil_image, self.processed_image_label)
            self.btn_save_image.configure(state="normal")
            self._update_status("Background gambar berhasil diganti.")

        except Exception as e:
            messagebox.showerror("Error Ganti BG Gambar", f"Gagal mengganti background dengan gambar: {e}")
            self._update_status(f"Error ganti BG gambar: {e}")


    def save_image(self, is_transparent_result=False):
        if not self.processed_pil_image:
            messagebox.showwarning("Peringatan", "Tidak ada gambar yang diproses untuk disimpan.")
            return

        default_extension = ".png"
        file_types = (("PNG files", "*.png"), ("JPEG files", "*.jpg *.jpeg"))
        
        if self.processed_pil_image.mode == 'RGBA' and is_transparent_result:
            file_types = (("PNG files", "*.png"),) # Hanya PNG untuk hasil transparan
        elif self.processed_pil_image.mode != 'RGBA': # Jika RGB
            default_extension = ".jpg"
            # Urutan file types bisa diubah jika mau JPG jadi default
            # file_types = (("JPEG files", "*.jpg *.jpeg"),("PNG files", "*.png"),)


        original_filename = os.path.splitext(os.path.basename(self.input_image_path or "gambar"))[0]
        suggested_filename = f"{original_filename}_processed{default_extension}"
        
        save_path = filedialog.asksaveasfilename(
            title="Simpan Gambar Hasil",
            initialfile=suggested_filename,
            defaultextension=default_extension,
            filetypes=file_types
        )

        if not save_path:
            self._update_status("Penyimpanan dibatalkan.")
            return

        self._update_status("Menyimpan gambar...")
        try:
            chosen_extension = os.path.splitext(save_path)[1].lower()
            final_image_to_save = self.processed_pil_image.copy()

            if chosen_extension in [".jpg", ".jpeg"]:
                if final_image_to_save.mode == 'RGBA':
                    # Buat background putih jika alpha ada, lalu convert ke RGB
                    bg_white = Image.new("RGB", final_image_to_save.size, (255, 255, 255))
                    bg_white.paste(final_image_to_save, mask=final_image_to_save.split()[3]) 
                    final_image_to_save = bg_white
                elif final_image_to_save.mode == 'P': 
                    final_image_to_save = final_image_to_save.convert("RGB")
                # Jika sudah RGB, tidak perlu apa-apa
                final_image_to_save.save(save_path, format="JPEG", quality=95)

            elif chosen_extension == ".png":
                if final_image_to_save.mode not in ['RGBA', 'RGB', 'P']: # P bisa punya transparansi
                    final_image_to_save = final_image_to_save.convert('RGBA')
                final_image_to_save.save(save_path, format="PNG")
            else:
                messagebox.showerror("Format Tidak Didukung", f"Format file {chosen_extension} tidak didukung.")
                self._update_status(f"Format {chosen_extension} tidak didukung.")
                return

            messagebox.showinfo("Sukses", f"Gambar berhasil disimpan di:\n{save_path}")
            self._update_status(f"Disimpan: {os.path.basename(save_path)}")
        except Exception as e:
            messagebox.showerror("Error Menyimpan", f"Gagal menyimpan gambar: {e}")
            self._update_status(f"Error menyimpan: {e}")

if __name__ == "__main__":
    # Atur mode penampilan dan tema default untuk CustomTkinter
    ctk.set_appearance_mode("System")  # Pilihan: "System", "Dark", "Light"
    ctk.set_default_color_theme("blue")  # Pilihan: "blue", "green", "dark-blue"

    root = ctk.CTk() # Buat root window dari CTk
    app = BackgroundRemoverApp(root)
    root.mainloop()

import customtkinter as ctk
import pyperclip
import threading
import time
import subprocess
import sys
import keyboard
import tkinter as tk
from tkinter import messagebox
import requests
import json

# Mengatur tema dan warna default
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class RobustNotification:
    """Sistem notifikasi yang sangat robust dan selalu bekerja"""
    
    @staticmethod
    def show(title, message, duration=10):
        """Tampilkan notifikasi dengan metode yang paling reliable"""
        
        def show_tk_dialog():
            try:
                root = tk.Tk()
                root.withdraw()
                root.attributes('-topmost', True)
                
                # Create custom dialog
                dialog = tk.Toplevel(root)
                dialog.title(title)
                dialog.attributes('-topmost', True)
                dialog.resizable(True, True)
                dialog.geometry("500x350")
                dialog.minsize(400, 250)
                
                # Center window
                dialog.update_idletasks()
                x = (dialog.winfo_screenwidth() // 2) - (500 // 2)
                y = (dialog.winfo_screenheight() // 2) - (350 // 2)
                dialog.geometry(f"500x350+{x}+{y}")
                
                # Title with better styling
                title_label = tk.Label(dialog, text=title, font=("Arial", 14, "bold"), 
                                     fg="#2196F3")
                title_label.pack(pady=(15, 10))
                
                # Separator
                separator = tk.Frame(dialog, height=2, bg="#ddd")
                separator.pack(fill="x", padx=20, pady=5)
                
                # Message text with scrollbar
                frame = tk.Frame(dialog)
                frame.pack(fill="both", expand=True, padx=15, pady=10)
                
                text_widget = tk.Text(frame, wrap=tk.WORD, font=("Arial", 11), 
                                    padx=10, pady=10)
                scrollbar = tk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
                text_widget.configure(yscrollcommand=scrollbar.set)
                
                text_widget.insert("1.0", message)
                text_widget.configure(state="disabled")
                
                text_widget.pack(side="left", fill="both", expand=True)
                scrollbar.pack(side="right", fill="y")
                
                # Button frame
                button_frame = tk.Frame(dialog)
                button_frame.pack(fill="x", padx=15, pady=(0, 15))
                
                # Close button
                close_btn = tk.Button(button_frame, text="Close", 
                                    command=lambda: [dialog.destroy(), root.destroy()], 
                                    font=("Arial", 10), bg="#4CAF50", fg="white",
                                    padx=20)
                close_btn.pack(side="right")
                
                # Copy button
                def copy_text():
                    try:
                        root.clipboard_clear()
                        root.clipboard_append(message)
                        root.update()
                        status_label.config(text="✓ Text copied to clipboard!", fg="green")
                    except:
                        status_label.config(text="⚠️ Failed to copy", fg="red")
                
                copy_btn = tk.Button(button_frame, text="Copy Text", command=copy_text,
                                   font=("Arial", 10), bg="#2196F3", fg="white",
                                   padx=15)
                copy_btn.pack(side="right", padx=5)
                
                # Status label
                status_label = tk.Label(button_frame, text="", font=("Arial", 9))
                status_label.pack(side="left", padx=5)
                
                # Auto close after duration
                def auto_close():
                    try:
                        dialog.destroy()
                        root.destroy()
                    except:
                        pass
                
                dialog.after(duration * 1000, auto_close)
                root.mainloop()
                
            except Exception as e:
                # Fallback ke messagebox sederhana
                try:
                    root = tk.Tk()
                    root.withdraw()
                    root.attributes('-topmost', True)
                    messagebox.showinfo(title, message[:1000])
                    root.destroy()
                except:
                    # Ultimate fallback - console
                    print(f"\n{'='*60}")
                    print(f"🔔 {title}")
                    print('-' * 60)
                    print(message)
                    print(f"{'='*60}\n")
        
        # Run in separate thread to avoid blocking
        thread = threading.Thread(target=show_tk_dialog, daemon=True)
        thread.start()
        return True

class FallbackTranslator:
    """Fallback translator menggunakan API alternatif"""
    
    @staticmethod
    def translate(text, target_lang='id'):
        """Translate menggunakan MyMemory API sebagai fallback"""
        try:
            # MyMemory API (gratis, no key required) - Fix URL
            url = "https://api.mymemory.translated.net/get"
            params = {
                'q': text[:500],  # Batasi panjang
                'langpair': f'en|{target_lang}'
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if 'responseStatus' in data and data['responseStatus'] == 200:
                    return data['responseData']['translatedText']
            
            # Jika MyMemory gagal, coba LibreTranslate (jika tersedia)
            return FallbackTranslator.libre_translate(text, target_lang)
            
        except Exception as e:
            print(f"Fallback translation error: {e}")
            return None
    
    @staticmethod
    def libre_translate(text, target_lang='id'):
        """LibreTranslate fallback (memerlukan server) - Fix URLs"""
        try:
            # Coba beberapa server LibreTranslate gratis
            servers = [
                "https://libretranslate.de/translate", # Fixed URL
                "https://translate.argosopentech.com/translate" # Fixed URL
            ]
            
            for server in servers:
                try:
                    response = requests.post(server, json={
                        "q": text,
                        "source": "auto",
                        "target": target_lang,
                        "format": "text"
                    }, timeout=10)
                    
                    if response.status_code == 200:
                        result = response.json()
                        return result['translatedText']
                except:
                    continue
                    
        except Exception as e:
            print(f"LibreTranslate error: {e}")
        
        return None

class ShortcutTranslator:
    """
    Translator yang di-trigger dengan shortcut keyboard (Ctrl+T)
    """
    def __init__(self):
        self.supported_languages = {
            "Indonesia": "id", "English": "en", "Spanish": "es", 
            "French": "fr", "German": "de", "Japanese": "ja",
            "Korean": "ko", "Chinese": "zh", "Arabic": "ar"
        }
        self.target_lang = "id"
        self.is_running = True
        self.last_clipboard = ""
        self.notification_duration = 20
        self.shortcut_registered = False
        self.translator_instance = None
        self.use_fallback = False
        
        # Coba import googletrans
        self.setup_translator()
        
        # Register shortcut
        self.register_shortcut()
        
    def setup_translator(self):
        """Setup translator dengan fallback"""
        try:
            from googletrans import Translator
            # Try instantiating to catch runtime errors like httpcore issue
            temp_translator = Translator()
            self.translator_instance = temp_translator
            print("✅ Google Translate ready")
        except ImportError:
            print("⚠️  googletrans not available, using fallback only")
            self.use_fallback = True
        except Exception as e: # Catch the httpcore error here
            print(f"⚠️  Google Translate setup error: {e}")
            print("⚠️  Switching to fallback translator...")
            self.use_fallback = True
    
    def register_shortcut(self):
        """Register Ctrl+T shortcut"""
        try:
            keyboard.add_hotkey('ctrl+t', self.translate_current_clipboard)
            self.shortcut_registered = True
            print("✅ Shortcut Ctrl+T registered successfully")
            self.show_startup_notification()
        except Exception as e:
            print(f"⚠️  Failed to register shortcut: {e}")
    
    def show_startup_notification(self):
        """Show startup notification"""
        startup_message = """PDF Translator is now running!

Workflow:
1. Select text in PDF reader
2. Copy with Ctrl+C  
3. Press Ctrl+T anywhere to translate

Features:
• Global shortcut (Ctrl+T)
• Multiple translation engines
• Persistent notifications
• Works with any PDF reader

Ready to translate!"""
        
        RobustNotification.show("PDF Translator Ready", startup_message, 12)
    
    def translate_current_clipboard(self):
        """Translate current clipboard content when shortcut pressed"""
        try:
            print("⌨️  Ctrl+T pressed - translating clipboard...")
            
            # Show working notification immediately
            RobustNotification.show(
                "Translating...", 
                "Processing your text translation...\nPlease wait...",
                3
            )
            
            time.sleep(0.8)
            
            # Get clipboard content
            current_text = pyperclip.paste()
            
            if not current_text or not current_text.strip():
                RobustNotification.show(
                    "No Text Found", 
                    "Clipboard is empty.\n\nPlease:\n1. Select text in PDF\n2. Copy with Ctrl+C\n3. Press Ctrl+T",
                    10
                )
                return
                
            if len(current_text.strip()) < 2:
                RobustNotification.show(
                    "Text Too Short", 
                    "Selected text is too short to translate.\nPlease select more text.",
                    8
                )
                return
            
            # Do actual translation
            self.do_translation(current_text)
            
        except Exception as e:
            error_msg = f"Error accessing clipboard:\n{str(e)[:200]}"
            print(f"❌ {error_msg}")
            RobustNotification.show("Clipboard Error", error_msg, 12)
    
    def do_translation(self, text):
        """Perform actual translation with robust error handling"""
        try:
            print(f"🔄 Translating {len(text)} characters...")
            
            # Show working notification
            RobustNotification.show(
                "Translating...", 
                f"Translating {len(text)} characters...\nPlease wait...",
                4
            )
            
            time.sleep(0.5)
            
            # Try main translator first
            translation_result = None
            source_lang = "auto"
            
            if not self.use_fallback and self.translator_instance:
                try:
                    print("🔄 Using Google Translate...")
                    result = self.translator_instance.translate(text, dest=self.target_lang, src='auto')
                    translation_result = result.text
                    source_lang = result.src
                    print("✅ Google Translate success")
                except Exception as e:
                    print(f"⚠️  Google Translate failed: {e}")
                    if "JSON" in str(e) or "NoneType" in str(e):
                        print("🔄 Switching to fallback translator...")
            
            # Fallback if main translator failed
            if not translation_result:
                print("🔄 Using fallback translator...")
                translation_result = FallbackTranslator.translate(text, self.target_lang)
                if translation_result:
                    print("✅ Fallback translator success")
                else:
                    print("❌ All translators failed")
            
            # Handle results
            if translation_result:
                self.show_translation_result(text, translation_result, source_lang)
            else:
                error_msg = """Translation failed with all available methods.

Possible solutions:
• Check your internet connection
• Try again in a few minutes
• Use shorter text
• The translation service might be temporarily unavailable

We support multiple translation engines as fallback!"""
                
                RobustNotification.show("Translation Failed", error_msg, 15)
                
        except Exception as e:
            error_msg = f"Translation process error:\n{str(e)[:300]}"
            print(f"❌ {error_msg}")
            RobustNotification.show("Translation Error", error_msg, 15)
    
    def show_translation_result(self, original, translation, source_lang="auto"):
        """Show translation result"""
        try:
            original_preview = original[:800] + "..." if len(original) > 800 else original
            translation_preview = translation[:1000] + "..." if len(translation) > 1000 else translation
            
            # Create formatted message
            full_message = f"""📝 ORIGINAL TEXT ({len(original)} characters):
{original_preview}

🔤 TRANSLATION TO {self.get_language_name(self.target_lang).upper()}:
{translation_preview}

📊 Info:
• Source language detected: {source_lang if source_lang != 'auto' else 'Auto-detected'}
• Target language: {self.get_language_name(self.target_lang)}
• Characters: {len(original)} → {len(translation)}"""

            # Show result with longer duration
            RobustNotification.show(
                f"✅ Translation Complete", 
                full_message,
                self.notification_duration
            )
            
            # Log to console
            print(f"\n{'='*60}")
            print(f"🎯 TRANSLATION COMPLETED")
            print(f"🔤 From: {source_lang}")
            print(f"🔤 To: {self.get_language_name(self.target_lang)}")
            print(f"📝 Original: {original_preview[:100]}...")
            print(f"🔤 Translation: {translation_preview[:100]}...")
            print(f"{'='*60}\n")
            
        except Exception as e:
            print(f"Error showing result: {e}")
    
    def get_language_name(self, lang_code):
        """Get language name from code"""
        for name, code in self.supported_languages.items():
            if code == lang_code:
                return name
        return lang_code
    
    def set_notification_duration(self, seconds):
        """Set notification duration"""
        self.notification_duration = int(seconds)

class ShortcutTranslatorApp(ctk.CTk):
    """
    Main application window
    """
    def __init__(self):
        super().__init__()
        
        self.title("PDF Shortcut Translator")
        self.geometry("620x700")
        self.resizable(True, True)
        self.minsize(500, 600)
        
        # Translator instance
        self.translator = ShortcutTranslator()
        
        # Create GUI
        self.create_widgets()
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self.minimize_window)
        
        print("🚀 PDF Shortcut Translator Ready!")
        
    def create_widgets(self):
        """Create main application widgets"""
        # Header
        header_frame = ctk.CTkFrame(self)
        header_frame.pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(
            header_frame,
            text="PDF Shortcut Translator",
            font=ctk.CTkFont(size=26, weight="bold")
        ).pack(pady=10)
        
        ctk.CTkLabel(
            header_frame,
            text="Global shortcut Ctrl+T for instant PDF translation",
            font=ctk.CTkFont(size=13)
        ).pack()
        
        # Status frame
        status_frame = ctk.CTkFrame(self)
        status_frame.pack(fill="x", padx=20, pady=10)
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="🟢 Ready - Press Ctrl+T to translate clipboard",
            font=ctk.CTkFont(size=14)
        )
        self.status_label.pack(pady=10)
        
        # Language selection
        lang_frame = ctk.CTkFrame(self)
        lang_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            lang_frame,
            text="🎯 Target Language:",
            font=ctk.CTkFont(weight="bold", size=14)
        ).pack(pady=(10, 5))
        
        self.lang_var = ctk.StringVar(value="Indonesia")
        lang_combo = ctk.CTkComboBox(
            lang_frame,
            values=list(self.translator.supported_languages.keys()),
            variable=self.lang_var,
            command=self.change_language,
            font=ctk.CTkFont(size=12)
        )
        lang_combo.pack(pady=5)
        
        # Notification settings
        notif_frame = ctk.CTkFrame(self)
        notif_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            notif_frame,
            text="⏱️ Notification Duration:",
            font=ctk.CTkFont(weight="bold", size=14)
        ).pack(pady=(10, 5))
        
        self.duration_var = ctk.StringVar(value="20")
        duration_combo = ctk.CTkComboBox(
            notif_frame,
            values=["10", "15", "20", "25", "30", "45", "60"],
            variable=self.duration_var,
            command=self.change_duration,
            font=ctk.CTkFont(size=12)
        )
        duration_combo.pack(pady=5)
        ctk.CTkLabel(notif_frame, text="seconds (how long results stay visible)", 
                    font=ctk.CTkFont(size=11)).pack()
        
        # Test section
        test_frame = ctk.CTkFrame(self)
        test_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(
            test_frame,
            text="🧪 Manual Test:",
            font=ctk.CTkFont(weight="bold", size=14)
        ).pack(pady=(10, 5))
        
        self.test_entry = ctk.CTkEntry(
            test_frame,
            placeholder_text="Enter text to test translation...",
            font=ctk.CTkFont(size=12)
        )
        self.test_entry.pack(fill="x", padx=10, pady=5)
        
        test_btn = ctk.CTkButton(
            test_frame,
            text="📋 Copy to Clipboard & Press Ctrl+T to Test",
            command=self.test_translate,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        test_btn.pack(pady=5)
        
        # Instructions
        instruction_frame = ctk.CTkFrame(self)
        instruction_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        ctk.CTkLabel(
            instruction_frame,
            text="📋 HOW TO USE THIS TRANSLATOR",
            font=ctk.CTkFont(weight="bold", size=16)
        ).pack(pady=(10, 15))
        
        instructions = """
STEP BY STEP WORKFLOW:
────────────────────
1. 📄 OPEN your PDF in any reader (Okular, Evince, Adobe, etc.)
2. 🖱️ SELECT the text you want to translate
3. 📋 COPY it using Ctrl+C
4. ⌨️ PRESS Ctrl+T anywhere (browser, text editor, desktop)
5. 🎯 TRANSLATION appears in a popup window that stays visible!

SUPPORTED PDF READERS:
────────────────────
• Okular ✓  • Evince ✓  • Adobe Reader ✓
• Foxit ✓   • Sumatra ✓  • Any PDF application ✓

SUPPORTED LANGUAGES:
────────────────────
• Indonesia  • English    • Spanish    • French
• German     • Japanese   • Korean     • Chinese
• Arabic

TIPS FOR BEST RESULTS:
────────────────────
• Keep this app running in background
• Popup windows stay visible for your chosen duration
• Test first with the button above
• Check console for detailed translation logs
• Multiple translation engines as fallback
        """
        
        instruction_textbox = ctk.CTkTextbox(
            instruction_frame,
            wrap="word",
            font=ctk.CTkFont(size=12),
            height=300
        )
        instruction_textbox.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        instruction_textbox.insert("0.0", instructions)
        instruction_textbox.configure(state="disabled")
        
        # Bottom buttons
        button_frame = ctk.CTkFrame(self)
        button_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        ctk.CTkButton(
            button_frame,
            text="🔔 Test Notification",
            command=self.test_notification,
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="🗑️ Clear Clipboard",
            command=self.clear_clipboard,
            font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            button_frame,
            text="🔽 Minimize to Background",
            command=self.minimize_window,
            font=ctk.CTkFont(size=12, weight="bold")
        ).pack(side="right", padx=5)
    
    def change_language(self, choice):
        """Change target language"""
        lang_code = self.translator.supported_languages.get(choice, "id")
        self.translator.target_lang = lang_code
        self.status_label.configure(text=f"🟢 Ready - Language: {choice}")
        print(f"🌐 Language changed to: {choice}")
    
    def change_duration(self, choice):
        """Change notification duration"""
        duration = int(choice)
        self.translator.set_notification_duration(duration)
        self.status_label.configure(text=f"🟢 Ready - Duration: {duration}s")
        print(f"⏱️  Notification duration set to: {duration} seconds")
    
    def test_translate(self):
        """Test translation with manual input"""
        text = self.test_entry.get()
        if text:
            pyperclip.copy(text)
            print(f"📝 Test text copied to clipboard: {text[:50]}...")
            
            RobustNotification.show(
                "Test Ready!", 
                f"Text copied to clipboard:\n\n{text[:100]}{'...' if len(text) > 100 else ''}\n\nNOW:\n1. Press Ctrl+T anywhere\n2. See translation popup!",
                12
            )
    
    def test_notification(self):
        """Test notification system"""
        test_msg = """This is a test notification from PDF Translator!

Features:
• Popup window that stays visible
• Scrollable text area with copy button
• Custom duration setting (10-60 seconds)
• Works in any application
• No system notification dependencies

Perfect for PDF translation results!

You can copy this text using the "Copy Text" button below."""
        
        RobustNotification.show("Test Notification", test_msg, 18)
        print("🔔 Test notification sent")
    
    def clear_clipboard(self):
        """Clear clipboard content"""
        pyperclip.copy("")
        self.translator.last_clipboard = ""
        self.status_label.configure(text="🟢 Ready - Clipboard cleared")
        print("🗑️  Clipboard cleared")
        
        RobustNotification.show(
            "Clipboard Cleared", 
            "Clipboard has been cleared.\nReady for new text!",
            6
        )
    
    def minimize_window(self):
        """Minimize window to background"""
        self.withdraw()
        
        RobustNotification.show(
            "PDF Translator Running", 
            "The translator is now running in background.\n\nJust:\n1. Select text in PDF\n2. Copy with Ctrl+C\n3. Press Ctrl+T anywhere!\n\nPress Ctrl+T now to test!",
            15
        )
        print("🔽 App minimized to background")

def check_requirements():
    """Check required packages"""
    print("🔍 Checking requirements...")
    
    requirements = {
        'keyboard': False,
        'pyperclip': False,
        'requests': False,
        'googletrans': False
    }
    
    # Check keyboard
    try:
        import keyboard
        requirements['keyboard'] = True
        print("✓ keyboard available")
    except ImportError:
        print("⚠️  keyboard not found")
    
    # Check pyperclip
    try:
        import pyperclip
        requirements['pyperclip'] = True
        print("✓ pyperclip available")
    except ImportError:
        print("⚠️  pyperclip not found")
    
    # Check requests
    try:
        import requests
        requirements['requests'] = True
        print("✓ requests available")
    except ImportError:
        print("⚠️  requests not found")
    
    # Check googletrans (more robustly)
    try:
        # Just try importing the module, don't instantiate
        import googletrans
        # Optionally check version if needed
        # print(f"googletrans version: {googletrans.__version__}") # Uncomment if __version__ exists
        requirements['googletrans'] = True
        print("✓ googletrans available")
    except ImportError:
        print("⚠️  googletrans not found (fallback will be used)")
    except Exception as e:
        # Catch other potential errors during import (like the httpcore one)
        print(f"⚠️  googletrans import error: {e} (fallback will be used)")
    
    return requirements

def main():
    """Main function"""
    print("🚀 PDF Shortcut Translator - Starting...")
    print("=" * 60)
    
    # Check requirements
    reqs = check_requirements()
    
    # Essential requirements
    if not reqs['keyboard'] or not reqs['pyperclip'] or not reqs['requests']:
        print("\n❌ Missing essential requirements!")
        print("Please install with:")
        print("pip install keyboard pyperclip requests")
        if not reqs['googletrans']:
            print("# Optional (for Google Translate, but may have issues):")
            print("# pip install googletrans==4.0.0-rc1")
            print("# If you get httpcore errors, also try:")
            print("# pip install 'httpcore<1.0'")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Initializing application...")
    
    # Run the application
    try:
        app = ShortcutTranslatorApp()
        app.mainloop()
        print("👋 Application closed successfully")
    except KeyboardInterrupt:
        print("\n👋 Application terminated by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

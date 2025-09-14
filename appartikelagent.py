import os
import shutil
from PIL import Image
import tkinter as tk
import customtkinter
from tkinter import filedialog, messagebox
from customtkinter import CTkInputDialog
from tkinterdnd2 import TkinterDnD, DND_ALL

# LangChain & Komponen
from langchain_community.document_loaders import UnstructuredPDFLoader
from langchain_community.vectorstores import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain.chains import RetrievalQA
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_ollama.chat_models import ChatOllama
from langchain.prompts import ChatPromptTemplate, PromptTemplate
from langchain.retrievers.multi_query import MultiQueryRetriever
from langchain.schema.runnable import RunnablePassthrough
from langchain.schema.output_parser import StrOutputParser
#chroma
#from langchain.vectorstores import Chroma
#from langchain.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OllamaEmbeddings

# Imports
from langchain_community.document_loaders import UnstructuredPDFLoader
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain.prompts import ChatPromptTemplate, PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_ollama.chat_models import ChatOllama
from langchain_core.runnables import RunnablePassthrough
from langchain.retrievers.multi_query import MultiQueryRetriever

# Atur env
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"

# Konfigurasi UI
customtkinter.set_appearance_mode("dark")
customtkinter.set_default_color_theme("dark-blue")
customtkinter.deactivate_automatic_dpi_awareness()

class App(customtkinter.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.title("FREE3DUTOOLS")
        self.geometry("1100x580")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        #konfigurasi logo
        image_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "test_images")
        self.logo = customtkinter.CTkImage(Image.open(os.path.join(image_path, "logo.png")), size=(100, 100))
        
        self.sidebar_frame = customtkinter.CTkFrame(self, width=180, corner_radius=10)
        self.sidebar_frame.grid(row=0, column=0, sticky="ns", padx=10, pady=10)
        self.sidebar_frame.grid_rowconfigure(6, weight=1)
        self.gambar1= customtkinter.CTkLabel(self.sidebar_frame, text="", image=self.logo)
        self.gambar1.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.logo_label = customtkinter.CTkLabel(self.sidebar_frame, text="AI CITATION", font=customtkinter.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=1, column=0, padx=20, pady=(20, 10))

        self.upload_button = customtkinter.CTkButton(self.sidebar_frame, text="\U0001F4E4 Upload PDF", command=self.upload_pdf, height=40)
        self.upload_button.grid(row=2, column=0, padx=20, pady=10)

        self.db_optionmenu = customtkinter.CTkOptionMenu(self.sidebar_frame, values=[], command=self.load_selected_db)
        self.db_optionmenu.grid(row=3, column=0, padx=20, pady=10)
        self.refresh_db_list()

        #self.instruction_label = customtkinter.CTkLabel(self.sidebar_frame, text="1. Upload / Pilih DB\n2. Ajukan Pertanyaan", justify="left")
        #self.instruction_label.grid(row=3, column=0, padx=20, pady=(0, 20))

        self.output_box = customtkinter.CTkTextbox(self, font=("Consolas", 14), wrap="word")
        self.output_box.grid(row=0, column=1, padx=(10, 20), pady=20, sticky="nsew")

        self.bottom_frame = customtkinter.CTkFrame(self, corner_radius=10)
        self.bottom_frame.grid(row=1, column=1, columnspan=2, padx=20, pady=(0, 20), sticky="ew")
        self.bottom_frame.grid_columnconfigure(0, weight=1)

        self.entry = customtkinter.CTkEntry(self.bottom_frame, placeholder_text="\U0001F4AC Tulis pertanyaan di sini...", height=40)
        self.entry.grid(row=0, column=0, padx=(10, 10), pady=10, sticky="ew")

        self.ask_button = customtkinter.CTkButton(self.bottom_frame, text="Question", command=self.ask_question, height=40)
        self.ask_button.grid(row=0, column=1, padx=(0, 10), pady=10)

        self.vector_db = None

    def refresh_db_list(self):
        db_dir = "data"
        if not os.path.exists(db_dir):
            os.makedirs(db_dir)
        db_list = [name for name in os.listdir(db_dir) if os.path.isdir(os.path.join(db_dir, name))]
        if db_list:
            self.db_optionmenu.configure(values=db_list)
            self.db_optionmenu.set(db_list[0])
        else:
            self.db_optionmenu.configure(values=["(kosong)"])
            self.db_optionmenu.set("(kosong)")

    def get_pdf_target_path(self, original_path):
        try:
            pdf_folder = os.path.join(os.getcwd(), "pdf")
            os.makedirs(pdf_folder, exist_ok=True)
            filename = os.path.basename(original_path)
            target_path = os.path.join(pdf_folder, filename)

            if os.path.abspath(original_path) != os.path.abspath(target_path):
                shutil.copy2(original_path, target_path)
                print(f"\U0001F4C4 File disalin ke {target_path}")
            else:
                print("\U0001F4C2 File sudah di folder pdf")

            return target_path
        except Exception as e:
            messagebox.showerror("❌ Error", f"Gagal memproses file: {e}")
            return None

    def upload_pdf(self):
        file_path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if not file_path:
            return

        target_path = self.get_pdf_target_path(file_path)
        if not target_path:
            return

        db_name_dialog = CTkInputDialog(title="Nama Database", text="Masukkan nama database untuk dokumen ini:")
        db_name = db_name_dialog.get_input()

        if not db_name or db_name.strip() == "":
            messagebox.showerror("❌ Gagal", "Nama database tidak boleh kosong.")
            return

        db_folder = os.path.join("data", db_name)
        os.makedirs(db_folder, exist_ok=True)

        self.output_box.insert("0.0", f"⏳ Memproses file...\n")
        self.update()

        try:
            loader = UnstructuredPDFLoader(file_path=target_path)
            data = loader.load()


            text_splitter = RecursiveCharacterTextSplitter(chunk_size=7500, chunk_overlap=100)
            chunks = text_splitter.split_documents(data)
            print(chunks)

            self.vector_db = Chroma.from_documents(
                documents=chunks,
                embedding=OllamaEmbeddings(model="nomic-embed-text"),
                persist_directory=db_folder,
                collection_name=db_name
            )

            self.output_box.insert("0.0", f"✅ PDF dimuat dan database dibuat: {db_name}\n\n")
            self.refresh_db_list()
            self.db_optionmenu.set(db_name)

        except Exception as e:
            messagebox.showerror("❌ Terjadi kesalahan", str(e))
            self.output_box.insert("0.0", f"❌ Error: {e}\n\n")

    def load_selected_db(self, selected_name):
        try:
            db_folder = os.path.join("data", selected_name)
            self.vector_db = Chroma(
                embedding_function=OllamaEmbeddings(model="nomic-embed-text"),
                persist_directory=db_folder,
                collection_name=selected_name
            )
            self.output_box.insert("0.0", f"📁 Database dimuat: {selected_name}\n\n")
        except Exception as e:
            messagebox.showerror("❌ Gagal Memuat DB", str(e))
            self.output_box.insert("0.0", f"❌ Error: {e}\n\n")

    def ask_question(self):
        if self.vector_db is not None:
            query = self.entry.get()
            if query.strip():
                try:
                    local_model = "gemma:2b"
                    llm = ChatOllama(model=local_model)

                    QUERY_PROMPT = PromptTemplate(
                        input_variables=["question"],
                        template="""You are an AI language model assistant. Your task is to generate 2
                        different versions of the given user question to retrieve relevant documents from
                        a vector database. By generating multiple perspectives on the user question, your
                        goal is to help the user overcome some of the limitations of the distance-based
                        similarity search. Provide these alternative questions separated by newlines.
                        Original question: {question}"""
                    )

                    retriever = MultiQueryRetriever.from_llm(
                        retriever=self.vector_db.as_retriever(),
                        llm=llm,
                        prompt=QUERY_PROMPT
                    )

                    context_prompt = ChatPromptTemplate.from_template(
                        """Answer the question based ONLY on the following context:
                        {context}
                        Question: {question}"""
                    )

                    chain = (
                        {"context": retriever, "question": RunnablePassthrough()}
                        | context_prompt
                        | llm
                        | StrOutputParser()
                    )

                    answer = chain.invoke(query)
                    self.output_box.insert("0.0", f"❓ {query}\n💡 {answer}\n\n")
                except Exception as e:
                    messagebox.showerror("❌ Error", str(e))
                    self.output_box.insert("0.0", f"❌ Error: {e}\n\n")
        else:
            self.output_box.insert("0.0", "⚠️ Silakan unggah PDF atau pilih database terlebih dahulu.\n\n")

if __name__ == "__main__":
    app = App()
    app.mainloop()

# -*- coding: utf-8 -*-
"""
Versi Inputan Uji Model Database Vektor (FAISS)
"""

# 1. Impor Library
import os
from langchain.vectorstores import FAISS
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document

# 2. Definisikan Path (Sesuaikan dengan lokasi file Anda)
index_path = "./faiss_index"  # Lokasi ekstrak index

# 3. Load Model Embedding
def load_embedding_model():
    print("Memuat model embedding...")
    try:
        embedding_model = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5")
        print("Model embedding berhasil dimuat!")
        return embedding_model
    except Exception as e:
        print(f"Gagal memuat model embedding: {e}")
        return None

# 4. Load Vector Store (FAISS)
def load_vector_store(embedding_model):
    print("Memuat FAISS index...")
    try:
        if os.path.exists(index_path):
            vector_store = FAISS.load_local(index_path, embedding_model, allow_dangerous_deserialization=True)
            print("FAISS index berhasil dimuat!")
            return vector_store
        else:
            print(f"Direktori {index_path} tidak ditemukan!")
            return None
    except Exception as e:
        print(f"Gagal memuat FAISS index: {e}")
        return None

# 5. Fungsi Uji Query Interaktif
def interactive_test(vector_store):
    """
    Fungsi untuk menguji dengan inputan interaktif
    """
    print("\n" + "=" * 50)
    print("MODE UJI INTERAKTIF")
    print("=" * 50)
    print("Ketik 'quit' atau 'exit' untuk keluar dari mode uji")
    print("Ketik 'list' untuk melihat daftar pertanyaan contoh")
    print("-" * 50)
    
    # Daftar pertanyaan contoh
    example_questions = [
        "Apa itu Kali Linux?",
        "Bagaimana cara menginstal Kali Linux?",
        "Apa saja fitur utama Kali Linux?",
        "Apa itu metasploit?",
        "Bagaimana cara menggunakan metasploit?",
        "Apa itu burpsuite?",
        "Bagaimana cara melakukan penetration testing?",
        "Apa itu sql injection?",
        "Bagaimana cara mencegah sql injection?",
        "Apa itu phishing?"
    ]
    
    while True:
        # Input pertanyaan dari pengguna
        query = input("\nMasukkan pertanyaan Anda: ").strip()
        
        # Cek perintah khusus
        if query.lower() in ['quit', 'exit']:
            print("Keluar dari mode uji...")
            break
        elif query.lower() == 'list':
            print("\nDaftar pertanyaan contoh:")
            for i, q in enumerate(example_questions, 1):
                print(f"{i}. {q}")
            continue
        elif not query:
            print("Silakan masukkan pertanyaan yang valid!")
            continue
        
        try:
            # Cari dokumen terkait
            print(f"\nMencari jawaban untuk: '{query}'")
            relevant_docs = vector_store.similarity_search(query, k=3)
            
            # Tampilkan hasil
            print(f"\n--- Hasil Pencarian untuk: {query} ---")
            if relevant_docs:
                for i, doc in enumerate(relevant_docs, 1):
                    print(f"{i}. Skor: {doc.metadata.get('score', 'N/A')}")
                    print(f"   Konten: {doc.page_content[:300]}...")  # Tampilkan bagian awal
                    print()
            else:
                print("Tidak ditemukan dokumen terkait.")
                
        except Exception as e:
            print(f"Error saat menguji query '{query}': {e}")

# 6. Fungsi Uji Multiple Query
def batch_test(vector_store):
    """
    Fungsi untuk menguji beberapa query sekaligus
    """
    print("\n" + "=" * 50)
    print("MODE UJI BATCH")
    print("=" * 50)
    
    # Daftar pertanyaan yang ingin diuji
    test_questions = [
        "Apa itu Kali Linux?",
        "Bagaimana cara menginstal Kali Linux?",
        "Apa saja fitur utama Kali Linux?",
        "Apa itu metasploit?",
        "Bagaimana cara menggunakan metasploit?",
        "Apa itu burpsuite?",
        "Bagaimana cara melakukan penetration testing?",
        "Apa itu sql injection?",
        "Bagaimana cara mencegah sql injection?",
        "Apa itu phishing?"
    ]
    
    print("Melakukan uji batch...")
    for i, question in enumerate(test_questions, 1):
        print(f"\n--- Uji {i}: {question} ---")
        try:
            relevant_docs = vector_store.similarity_search(question, k=2)
            if relevant_docs:
                for j, doc in enumerate(relevant_docs, 1):
                    print(f"  {j}. Skor: {doc.metadata.get('score', 'N/A')}")
                    print(f"     Konten: {doc.page_content[:150]}...")
            else:
                print("  Tidak ada dokumen terkait")
        except Exception as e:
            print(f"  Error: {e}")

# 7. Main Function
def main():
    print("Program Uji Model Database Vektor (FAISS)")
    print("=" * 50)
    
    # Load model embedding
    embedding_model = load_embedding_model()
    if not embedding_model:
        print("Gagal memuat model embedding. Keluar.")
        return
    
    # Load vector store
    vector_store = load_vector_store(embedding_model)
    if not vector_store:
        print("Gagal memuat vector store. Keluar.")
        return
    
    # Menu pilihan
    while True:
        print("\n" + "=" * 30)
        print("MENU PILIHAN")
        print("=" * 30)
        print("1. Mode Uji Interaktif")
        print("2. Mode Uji Batch")
        print("3. Keluar")
        
        choice = input("Pilih mode (1-3): ").strip()
        
        if choice == '1':
            interactive_test(vector_store)
        elif choice == '2':
            batch_test(vector_store)
        elif choice == '3':
            print("Terima kasih telah menggunakan program uji!")
            break
        else:
            print("Pilihan tidak valid! Silakan pilih 1, 2, atau 3.")

# 8. Jalankan Program
if __name__ == "__main__":
    main()

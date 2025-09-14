from langchain_core.messages import HumanMessage
from langchain_community.chat_models import ChatOllama

def chat_loop():
    # Inisialisasi model
    model = ChatOllama(model="gemma3:1b")  # kamu bisa pakai mistral, codellama, dll

    print("🤖 Chatbot lokal siap! Ketik 'exit' untuk keluar.\n")

    while True:
        user_input = input("🧑 Kamu: ")

        if user_input.lower() == "exit":
            print("👋 Sampai jumpa!")
            break

        messages = [HumanMessage(content=user_input)]
        response = model.invoke(messages)
        print(f"🤖 Bot: {response.content}\n")

if __name__ == "__main__":
    chat_loop()

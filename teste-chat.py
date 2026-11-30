from model.chat import Chat

def main() -> None:
    chat = Chat(temperature=0.3)
    print("Chat iniciado. Digite 'sair' para encerrar.")

    while True:
        try:
            pergunta = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nChat encerrado.")
            break

        if not pergunta:
            continue
        if pergunta.casefold() in {"sair", "exit", "quit"}:
            print("Chat encerrado.")
            break

        resposta = chat.responder(pergunta)
        print(f"LLM: {resposta}\n")


if __name__ == "__main__":
    main()

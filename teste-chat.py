from model.chat import Chat

chat = Chat(temperature=0.5)
print(chat.responder("O que é aprendizado não supervisionado?"))
print(chat.responder("E como o K-Means se encaixa nisso?"))
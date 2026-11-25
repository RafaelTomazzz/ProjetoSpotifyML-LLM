import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class Chat:
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=os.getenv("NVIDIA_API_KEY"),
    )

    def __init__(self, temperature=0.7, frequency_penalty=0.0, presence_penalty=0.0):
        if not 0.0 <= temperature <= 2.0:
            raise ValueError("temperature deve estar entre 0.0 e 2.0")
        if not -2.0 <= frequency_penalty <= 2.0:
            raise ValueError("frequency_penalty deve estar entre -2.0 e 2.0")
        if not -2.0 <= presence_penalty <= 2.0:
            raise ValueError("presence_penalty deve estar entre -2.0 e 2.0")

        self.messages = [
            {"role": "system", "content": "Você é um professor de Machine Learning."}
        ]
        self.temperature = float(temperature)
        self.frequency_penalty = float(frequency_penalty)
        self.presence_penalty = float(presence_penalty)

    def responder(self, texto: str) -> str:
        self.messages.append({"role": "user", "content": texto})

        resposta = self._gerar_resposta()

        self.messages.append({"role": "assistant", "content": resposta})
        return resposta

    def _gerar_resposta(self) -> str:
        resposta = self.client.chat.completions.create(
            model="nvidia/nemotron-3.5-lightning-30b-a3b",
            messages=self.messages,
            temperature=self.temperature,
            top_p=0.9,
            frequency_penalty=self.frequency_penalty,
            presence_penalty=self.presence_penalty,
        )

        return resposta.choices[0].message.content
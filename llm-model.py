import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY")
)

resposta = client.chat.completions.create(
    model="nvidia/nemotron-3.5-lightning-30b-a3b",
    messages=[
        {
            "role": "system",
            "content": "Você é um professor de Machine Learning."
        },
        {
            "role": "user",
            "content": "Explique o algoritmo K-Means."
        }
    ],
    temperature=0.7,
    top_p=0.9,
)

print(resposta.choices[0].message.content)

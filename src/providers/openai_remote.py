from openai import OpenAI


class OpenAIRemoteProvider:
    def __init__(self, model: str):
        self.client = OpenAI()
        self.model = model

    def call(self, messages: list[dict]) -> str:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
        )
        return resp.choices[0].message.content or ""

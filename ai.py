from datetime import datetime
import uuid
from google import genai
from classes.models.base import BaseSchema, TypeHint
from classes.conversation import Message
import os

from classes.models.flash_cards import FlashCardSet
from classes.models.quiz import Quiz
from classes.models.summary import Summary
from classes.models.task_list import TaskList


client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


class AI:
    def __init__(self, model_name: str = "gemini-2.0-flash"):
        self.model_name = model_name
        self._schema_map = {
            TypeHint.SUMMARY: Summary,
            TypeHint.TASK_LIST: TaskList,
            TypeHint.QUIZ: Quiz,
            TypeHint.FLASH_CARDS: FlashCardSet,
        }

    def generate_content(self, msg: Message) -> list[Message]:
        if len(msg.prompt_hints) == 0:
            return [self._get_response(msg.text)]
        else:
            messages = []
            for hint in msg.prompt_hints:
                messages.append(self._get_response(msg.text, hint))
            return messages
        

    def _get_response(self, contents: str, hint: TypeHint = None) -> Message:
        config = self._get_config(hint)
        if config:
            response = client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )
        else:
            response = client.models.generate_content(
                model=self.model_name,
                contents=contents
            )
        return Message(
            id=uuid.uuid4(),
            is_from_user=False,
            text=response.text,
            file_references=None,
            prompt_hints=[hint] if hint else [],
            timestamp=datetime.now()
        )
    
    def _get_config(self, hint: TypeHint) -> dict:
        schema_class = self._get_schema(hint)
        if not schema_class:
            return None
        return {
            "response_mime_type": "application/json",
            "response_schema": schema_class.model_json_schema()
        }
    
    def _get_schema(self, hint: TypeHint) -> type[BaseSchema]:
        return self._schema_map.get(hint)




from typing import List, Optional
from pydantic import Field
from enum import Enum
from .base import BaseSchema

class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    LONG_ANSWER = "long_answer"

class Answer(BaseSchema):
    text: str = Field(description="The answer text")
    is_correct: bool = Field(description="Whether this is the correct answer")
    explanation: Optional[str] = Field(None, description="Explanation of why this answer is correct or incorrect")

class Question(BaseSchema):
    question_type: QuestionType = Field(description="Type of question")
    text: str = Field(description="The question text")
    answers: List[Answer] = Field(description="List of possible answers")
    points: int = Field(default=1, description="Points awarded for correct answer")
    tags: List[str] = Field(default_factory=list, description="Optional tags to categorize the question")
    
    def add_answer(self, text: str, is_correct: bool, explanation: Optional[str] = None) -> None:
        """Add a new answer to the question."""
        self.answers.append(Answer(
            text=text,
            is_correct=is_correct,
            explanation=explanation
        ))
    
    def get_correct_answers(self) -> List[Answer]:
        """Get all correct answers for this question."""
        return [answer for answer in self.answers if answer.is_correct]
    
    def validate_answers(self) -> bool:
        """Validate that the question has at least one correct answer."""
        return any(answer.is_correct for answer in self.answers)

class Quiz(BaseSchema):
    title: str = Field(description="Title of the quiz")
    description: str = Field(description="Brief description of what the quiz covers")
    questions: List[Question] = Field(description="List of questions in the quiz")
    time_limit_minutes: Optional[int] = Field(None, description="Optional time limit in minutes")
    passing_score: Optional[int] = Field(None, description="Optional minimum score to pass")
    tags: List[str] = Field(default_factory=list, description="Optional tags for the entire quiz")
    
    def add_question(self, question: Question) -> None:
        """Add a new question to the quiz."""
        if not question.validate_answers():
            raise ValueError("Question must have at least one correct answer")
        self.questions.append(question)
    
    def get_questions_by_type(self, question_type: QuestionType) -> List[Question]:
        """Get all questions of a specific type."""
        return [q for q in self.questions if q.question_type == question_type]
    
    def get_questions_by_tag(self, tag: str) -> List[Question]:
        """Get all questions that have the specified tag."""
        return [q for q in self.questions if tag in q.tags]
    
    def calculate_total_points(self) -> int:
        """Calculate the total possible points for the quiz."""
        return sum(q.points for q in self.questions)
    
    def shuffle_questions(self) -> None:
        """Randomly shuffle the order of questions in the quiz."""
        import random
        random.shuffle(self.questions)

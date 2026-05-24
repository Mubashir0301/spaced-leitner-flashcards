import datetime
from sqlalchemy import Column, Integer, Text, DateTime
from app.database import Base

class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    box = Column(Integer, default=1, nullable=False)
    next_review = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

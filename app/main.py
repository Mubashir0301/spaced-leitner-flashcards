import datetime
from fastapi import FastAPI, Request, Form, Depends, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app import database, models

database.Base.metadata.create_all(bind=database.engine)

app = FastAPI()
templates = Jinja2Templates(directory="app/templates")

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def index(request: Request, reveal: int = 0, db: Session = Depends(get_db)):
    now = datetime.datetime.utcnow()
    cards = db.query(models.Flashcard).all()
    due_card = db.query(models.Flashcard).filter(models.Flashcard.next_review <= now).order_by(models.Flashcard.box.asc(), models.Flashcard.id.asc()).first()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "cards": cards,
            "due_card": due_card,
            "reveal": bool(reveal),
            "now": now
        }
    )

@app.post("/cards")
def create_card(question: str = Form(...), answer: str = Form(...), db: Session = Depends(get_db)):
    card = models.Flashcard(question=question, answer=answer)
    db.add(card)
    db.commit()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/cards/{card_id}/delete")
def delete_card(card_id: int, db: Session = Depends(get_db)):
    card = db.query(models.Flashcard).filter(models.Flashcard.id == card_id).first()
    if card:
        db.delete(card)
        db.commit()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/review/{card_id}/correct")
def review_correct(card_id: int, db: Session = Depends(get_db)):
    card = db.query(models.Flashcard).filter(models.Flashcard.id == card_id).first()
    if card:
        if card.box < 5:
            card.box += 1
        intervals = {1: 0, 2: 60, 3: 300, 4: 3600, 5: 86400}
        sec = intervals.get(card.box, 86400)
        card.next_review = datetime.datetime.utcnow() + datetime.timedelta(seconds=sec)
        db.commit()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/review/{card_id}/incorrect")
def review_incorrect(card_id: int, db: Session = Depends(get_db)):
    card = db.query(models.Flashcard).filter(models.Flashcard.id == card_id).first()
    if card:
        card.box = 1
        card.next_review = datetime.datetime.utcnow()
        db.commit()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

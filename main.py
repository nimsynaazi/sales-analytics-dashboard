import random
from datetime import date, timedelta
from fastapi import FastAPI
from sqlalchemy import create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from fastapi.responses import FileResponse
engine = create_engine("sqlite:///sales.db")

class Base(DeclarativeBase):
    pass

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(primary_key=True)
    product: Mapped[str]
    amount: Mapped[float]
    sale_date: Mapped[date]

Base.metadata.create_all(engine)

# Add sample data only if the table is empty
with Session(engine) as db:
    if db.query(Sale).count() == 0:
        for _ in range(200):
            db.add(Sale(
                product=random.choice(["Laptop", "Mouse", "Keyboard"]),
                amount=random.randint(500, 50000),
                sale_date=date.today() - timedelta(days=random.randint(0, 180)),
            ))
        db.commit()

app = FastAPI()

@app.get("/summary")
def summary():
    with Session(engine) as db:
        total = db.query(func.sum(Sale.amount)).scalar()
        orders = db.query(Sale).count()
    return {"total_revenue": total, "total_orders": orders}

@app.get("/")
def home():
    return {"message": "sales dashboard"}

@app.get("/about")
def about():
    return {"message": "This is a sales dashboard API built with FastAPI and SQLAlchemy."} 

@app.get("/products")
def products():
    with Session(engine) as db:
       rows = db.query(Sale.product, func.sum(Sale.amount)).group_by(Sale.product).order_by(func.sum(Sale.amount).desc()).all()
       return[{"product":name, "total": total} for name, total in rows]

@app.get("/monthly")
def monthly():
    month = func.strftime("%Y-%m", Sale.sale_date)
    with Session(engine) as db:
        rows = db.query(month, func.sum(Sale.amount)).group_by(month).order_by(month).all()
    return [{"month": m, "total": total} for m, total in rows]

@app.get("/dashboard")
def dashboard():
    return FileResponse("index.html")
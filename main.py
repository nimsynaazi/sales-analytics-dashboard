import os
import random
from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.responses import FileResponse
from sqlalchemy import URL, String, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session

# The password comes from the terminal, so it never goes to GitHub
engine = create_engine(URL.create(
    "mysql+pymysql", username="analytics_user",
    password=os.environ["DB_PASSWORD"],
    host="localhost", database="sales_analytics_db"))

class Base(DeclarativeBase):
    pass

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(primary_key=True)
    product: Mapped[str] = mapped_column(String(100))
    amount: Mapped[float]
    sale_date: Mapped[date]

Base.metadata.create_all(engine)

# Add sample sales only if the table is empty
with Session(engine) as db:
    if db.query(Sale).count() == 0:
        for _ in range(1000):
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

@app.get("/products")
def products():
    total = func.sum(Sale.amount)
    with Session(engine) as db:
        rows = db.query(Sale.product, total).group_by(Sale.product).order_by(total.desc()).all()
    return [{"product": name, "total": t} for name, t in rows]

@app.get("/monthly")
def monthly():
    month = func.date_format(Sale.sale_date, "%Y-%m")
    with Session(engine) as db:
        rows = db.query(month, func.sum(Sale.amount)).group_by(month).order_by(month).all()
    return [{"month": m, "total": t} for m, t in rows]

@app.get("/forecast")
def forecast():
    last_three = monthly()[1:-1][-3:]  # skips the part months
    estimate = sum(r["total"] for r in last_three) / len(last_three)
    return {"next_month_estimate": round(estimate)}

@app.get("/dashboard")
def dashboard():
    return FileResponse("index.html")
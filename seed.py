from sqlalchemy.orm import Session
from models import Customer


def seed_customers(db: Session):
    if db.query(Customer).count() > 0:
        return
    sample = [
        {"name": "Asha Sharma", "gender": "Female", "location": "Mumbai"},
        {"name": "Rahul Verma", "gender": "Male", "location": "Delhi"},
        {"name": "Priya Singh", "gender": "Female", "location": "Kolkata"},
        {"name": "Rohan Das", "gender": "Male", "location": "Mumbai"},
        {"name": "Meera Iyer", "gender": "Female", "location": "Chennai"},
    ]
    for i, s in enumerate(sample, start=1):
        db.add(Customer(customer_id=i, **s))
    db.commit()

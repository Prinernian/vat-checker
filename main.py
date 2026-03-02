from fastapi import FastAPI, Depends, Request
from sqlalchemy.orm import Session
from models import Company
from database import engine, session
import database_models
import httpx
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded


limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

database_models.Base.metadata.create_all(bind=engine)


@app.get("/")
async def greeting():
    return "Greetings and Salutations"


companies = [
    Company(vat_number="00286820501", name="Unipi", country="IT", address="Lungarno Pacinotti, 43"),
    Company(vat_number="IT123456789", name="Fiat", country="IT", address="Via Nizza 250"),
    Company(vat_number="DE123456789", name="BMW", country="DE", address="Petuelring 130"),
    Company(vat_number="FR123456789", name="Renault", country="FR", address="Quai Alphonse"),
    Company(vat_number="ES123456789", name="Zara", country="ES", address="Calle Rosalia")
]


def get_db():
    db = session()
    try:
        yield db
    finally:
        db.close()


def init_db():
    db = session()
    try:
        count = db.query(database_models.Company).count()
        if count == 0:
            for company in companies:
                db.add(database_models.Company(**company.model_dump()))
            db.commit()
    finally:
        db.close()

init_db()


# getting all the companies from the database
@app.get("/companies")
@limiter.limit("100/minute")
def get_all_companies(request: Request, db: Session = Depends(get_db)):
    db_companies = db.query(database_models.Company).all()
    return db_companies

# getting the companies by vat numbers from the database
@app.get("/companies/{vat_num}")
def get_company_by_vatNum(vat_num: str, db: Session = Depends(get_db)):
    db_company = db.query(database_models.Company).filter(database_models.Company.vat_number == vat_num).first()
    if db_company:
        return db_company
    return "Company Not Found"


# update the product with the id from the database
@app.put("/company")
def update_product(id: int, company: Company, db: Session = Depends(get_db)):
    db_company = db.query(database_models.Company).filter(database_models.Company.id == id).first()
    if db_company:
        db_company.vat_number = company.vat_number
        db_company.name = company.name
        db_company.country = company.country
        db_company.address = company.address
        db.commit()
    else:
        return "No Company Found"


# delete the company from the database by name
@app.delete("/company")
@limiter.limit("10/minute")
def delete_company(request: Request, name: str, db: Session = Depends(get_db)):
    db_company = db.query(database_models.Company).filter(
        database_models.Company.name.ilike(name)
    ).first()
    if db_company:
        db.delete(db_company)
        db.commit()
        return {"message": f"{db_company.name} deleted successfully"}
    else:
        return "Company Not Found"



@app.get("/check-valid/{country_code}/{vat_number}")
@limiter.limit("10/minute")
async def check_valid(request: Request, country_code: str, vat_number: str, db: Session = Depends(get_db)):
    url = "https://ec.europa.eu/taxation_customs/vies/rest-api/check-vat-number"
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json={
            "countryCode": country_code,
            "vatNumber": vat_number
        })
        data = response.json()

    if data["valid"]:
        print("VAT is valid, trying to save...")
        existing = db.query(database_models.Company).filter(
            database_models.Company.vat_number == data["vatNumber"]
        ).first()

        if not existing:
            try:
                db_company = database_models.Company(
                    name=data["name"],
                    vat_number=data["vatNumber"],
                    country=data["countryCode"],
                    address=data["address"],
                )
                db.add(db_company)
                db.commit()
            except Exception as e:
                print(f"Error: {e}")
                db.rollback()

    return {
        "valid": data["valid"],
        "name": data["name"],
        "vat_number": data["vatNumber"],
        "country": data["countryCode"],
        "address": data["address"],
    }
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String

Base = declarative_base()

class Company(Base):

    __tablename__ = "companies"
    id = Column(Integer, primary_key=True, index=True)
    vat_number = Column(String, index=True, unique=True)
    name = Column(String, index=True)
    country = Column(String, index=True)
    address = Column(String)
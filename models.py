from pydantic import BaseModel
from typing import Optional

class Company(BaseModel):
    id: Optional[int] = None
    vat_number: str
    name: str
    country: str
    address: str
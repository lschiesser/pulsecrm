# app/schemas.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class BusinessCardInfo(BaseModel):
    first_name: str = Field(..., description="First name of the person")
    last_name: str = Field(..., description="Last name of the person")
    position: str = Field(..., description="Position or role in the company")
    email: EmailStr
    phone: Optional[str] = Field(None, description="Phone number if present")
    company_name: str
    company_address: str

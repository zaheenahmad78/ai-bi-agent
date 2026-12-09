from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)

class QueryResponse(BaseModel):
    answer: str
    sql: Optional[str] = None
    chart_data: Optional[dict] = None
    status: str

class QueryHistoryOut(BaseModel):
    id: int
    natural_language_query: str
    generated_sql: Optional[str] = None
    result_summary: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
from pydantic import BaseModel, Field


class PasswordIn(BaseModel):
    password: str = Field(min_length=8, max_length=200)


class PasswordChange(BaseModel):
    current: str
    new: str = Field(min_length=8, max_length=200)

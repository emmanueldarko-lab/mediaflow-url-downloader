from pydantic import BaseModel, EmailStr, Field
class RegisterIn(BaseModel):
    username: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
class LoginIn(BaseModel):
    email: EmailStr
    password: str
class UserOut(BaseModel):
    id: str
    username: str
    email: EmailStr
    role: str
    model_config = {"from_attributes": True}
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

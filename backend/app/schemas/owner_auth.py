from pydantic import BaseModel, ConfigDict, Field, field_validator


class OwnerLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=1024)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().casefold()
        if "@" not in value:
            raise ValueError("invalid email address")
        return value


class OwnerLoginResponse(BaseModel):
    challenge_id: int
    expires_in_seconds: int


class OwnerOtpRequest(BaseModel):
    challenge_id: int = Field(gt=0)
    code: str = Field(pattern=r"^\d{6}$")


class OwnerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class MessageResponse(BaseModel):
    message: str


class OwnerReauthenticateRequest(BaseModel):
    password: str = Field(min_length=8, max_length=1024)

from typing import Literal

from pydantic import BaseModel


class LiveHealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["crazzy-bites-api"] = "crazzy-bites-api"


class DependencyStatus(BaseModel):
    database: bool
    redis: bool


class ReadyHealthResponse(BaseModel):
    status: Literal["ready", "degraded"]
    dependencies: DependencyStatus

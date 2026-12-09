from typing import Literal

from pydantic import BaseModel, ConfigDict

TargetLevel = Literal["C1", "C2"]


class DomainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    subdomains: list[str]

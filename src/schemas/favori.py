from datetime import datetime

from pydantic import BaseModel, Field

from src.schemas.catalogue import LivreRead
from src.schemas.common import ReadSchema


class FavoriCreate(BaseModel):
    id_livre: int = Field(ge=1)


class FavoriRead(ReadSchema):
    """One favourite: the book in full, plus when it was added."""

    date_ajout: datetime
    livre: LivreRead

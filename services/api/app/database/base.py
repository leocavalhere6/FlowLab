"""Classe base declarativa dos modelos ORM."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base comum para todos os modelos do domínio."""

from enum import StrEnum


class Language(StrEnum):
    """Os idiomas que o Chico traduz."""

    PORTUGUESE = "pt"
    ENGLISH = "en"

    @property
    def other(self) -> "Language":
        """O outro idioma do par, para onde se traduz quando ninguém escolheu."""
        return Language.ENGLISH if self is Language.PORTUGUESE else Language.PORTUGUESE

from py3langid.langid import MODEL_FILE, LanguageIdentifier

from domain.entities.language import Language
from domain.interfaces.language_detector import LanguageDetector

# Abaixo disso, em geral uma palavra solta, a escolha é quase um chute.
MIN_CONFIDENCE = 0.6


class Py3LangidDetector(LanguageDetector):
    """Descobre o idioma pelas sequências de letras. Não usa a internet."""

    def __init__(self) -> None:
        full = LanguageIdentifier.from_model_file(MODEL_FILE)
        full.set_languages([language.value for language in Language])
        # O original guarda quase 100 idiomas. Este fica só com os nossos e libera o resto.
        self._identifier = LanguageIdentifier(
            full.nb_ptc,
            full.nb_pc,
            full.nb_classes,
            full.tk_nextmove,
            full.tk_output,
            norm_probs=True,
            tk_row=full.tk_row,
        )

    def detect(self, text: str) -> Language:
        code, confidence = self._identifier.classify(text)
        return Language(code) if confidence >= MIN_CONFIDENCE else Language.PORTUGUESE

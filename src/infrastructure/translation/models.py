"""Os modelos de tradução: de onde vêm, onde ficam e como conferir.

Escolhidos na Sprint 2, comparando frases do dia a dia e de música:
- Para o inglês, o do Argos Translate acerta mais expressões.
- Para o português, o Opus-MT, porque é o que escreve como no Brasil.
"""

from dataclasses import dataclass
from pathlib import Path

from domain.entities.language import Language

_ARGOS = "https://argos-net.com/v1/translate-pt_en-1_9.argosmodel"
_HUGGING_FACE = (
    "https://huggingface.co/gabrielsmash/opus-mt-tc-big-en-pt-ct2-int8/resolve/"
    "a5c120fb8f4be9de1305ada4196e99a914aa6b5e/"
)


@dataclass(frozen=True, slots=True)
class ModelFile:
    """Um arquivo instalado. O SHA-256 garante que é o mesmo que testamos."""

    name: str
    sha256: str
    url: str
    # Só quando o endereço é de um zip: o caminho do arquivo dentro dele.
    inside: str | None = None


@dataclass(frozen=True, slots=True)
class TranslationModel:
    folder: str
    tokenizer: str
    files: tuple[ModelFile, ...]
    # Símbolos que o modelo espera antes e depois da frase.
    prefix: tuple[str, ...] = ()
    suffix: tuple[str, ...] = ()

    def is_installed(self, models_dir: Path) -> bool:
        """Só vê se os arquivos existem. Quem confere o conteúdo é o comando que baixa."""
        return all((models_dir / self.folder / file.name).is_file() for file in self.files)


MODELS: dict[tuple[Language, Language], TranslationModel] = {
    (Language.PORTUGUESE, Language.ENGLISH): TranslationModel(
        folder="pt-en",
        tokenizer="sentencepiece.model",
        files=(
            ModelFile(
                name="config.json",
                sha256="95dabd564e6abdb470e95f9106766647d8dc59e1bc2a1517d292c0cee5ca5812",
                url=_ARGOS,
                inside="translate-pt_en-1_9/model/config.json",
            ),
            ModelFile(
                name="shared_vocabulary.json",
                sha256="ae91c6c467ea24aa26012f9d782fed742f198d41bdc8a772fdbde804129a2187",
                url=_ARGOS,
                inside="translate-pt_en-1_9/model/shared_vocabulary.json",
            ),
            ModelFile(
                name="sentencepiece.model",
                sha256="ef72b5438efba8ae850a8a4fc9fcb62d2b5d560cebb8d2795312e9f9ca592c8c",
                url=_ARGOS,
                inside="translate-pt_en-1_9/sentencepiece.model",
            ),
            ModelFile(
                name="model.bin",
                sha256="d0baa028926f7eceb6e8bcc8d75bd9ed4184665ff1702b93d580e3e2046ddc18",
                url=_ARGOS,
                inside="translate-pt_en-1_9/model/model.bin",
            ),
        ),
    ),
    (Language.ENGLISH, Language.PORTUGUESE): TranslationModel(
        folder="en-pt",
        tokenizer="source.spm",
        # O marcador pede português do Brasil. Com >>por<<, sai o de Portugal.
        prefix=(">>pob<<",),
        suffix=("</s>",),
        files=(
            ModelFile(
                name="config.json",
                sha256="8f6496adfc930cbfecbe8281112197705c488fab47d34b4829b06d7f478909af",
                url=_HUGGING_FACE + "config.json",
            ),
            ModelFile(
                name="shared_vocabulary.json",
                sha256="9dcef92228c074bd608459f25472da586e2d15ca1ff1af0956d17573d35b9d1b",
                url=_HUGGING_FACE + "shared_vocabulary.json",
            ),
            ModelFile(
                name="source.spm",
                sha256="7a7fcf812cf03a5785daa35d4932bbbe69e7e605c0fe56fce5a3f731d6c355aa",
                url=_HUGGING_FACE + "source.spm",
            ),
            ModelFile(
                name="model.bin",
                sha256="5c2b607d9f0c00e935a00a497aa4c523225288697fbca57ddb7f9ee96fe80006",
                url=_HUGGING_FACE + "model.bin",
            ),
        ),
    ),
}

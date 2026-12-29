"""Baixa os modelos de tradução: uv run python -m infrastructure.translation.download

Pode rodar quantas vezes quiser: confere o que já existe e só baixa o que falta ou estragou.
"""

import hashlib
import os
import shutil
import sys
import urllib.request
import zipfile
from itertools import groupby
from pathlib import Path

from infrastructure.translation.models import MODELS, ModelFile, TranslationModel
from settings import load_settings

CHUNK_SIZE = 1024 * 1024
TIMEOUT_SECONDS = 60
# O site do Argos recusa a identificação padrão do Python.
USER_AGENT = "translation-model-downloader"


class CorruptedDownloadError(Exception):
    """O arquivo gravado não é o que testamos."""


def download_models(models_dir: Path) -> None:
    for model in MODELS.values():
        install(model, models_dir / model.folder)
        print(f"{model.folder}: pronto")


def install(model: TranslationModel, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    missing = [file for file in model.files if not _is_intact(folder / file.name, file)]

    # Os arquivos de um mesmo zip vêm juntos, em um só download.
    for url, group in groupby(missing, key=lambda file: file.url):
        download = folder / "download.part"
        try:
            _download(url, download)
            for file in group:
                _place(file, download, folder)
        finally:
            download.unlink(missing_ok=True)


def _place(file: ModelFile, download: Path, folder: Path) -> None:
    """Só dá o nome final depois de conferir. Um arquivo pela metade nunca parece pronto."""
    candidate = folder / f"{file.name}.part"
    try:
        if file.inside is None:
            download.replace(candidate)
        else:
            with (
                zipfile.ZipFile(download) as package,
                package.open(file.inside) as origin,
                candidate.open("wb") as destination,
            ):
                shutil.copyfileobj(origin, destination, CHUNK_SIZE)
                _flush_to_disk(destination.fileno())

        if not _is_intact(candidate, file):
            raise CorruptedDownloadError(f"{file.name} ficou diferente do esperado. Tente de novo.")
        candidate.replace(folder / file.name)
    finally:
        candidate.unlink(missing_ok=True)


def _is_intact(path: Path, file: ModelFile) -> bool:
    """Lê do disco, e não do que chegou da internet: a gravação também pode falhar.

    Um modelo estragado não dá erro, só traduz pior.
    """
    if not path.is_file():
        return False
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest() == file.sha256


def _download(url: str, destination: Path) -> None:
    received = 0
    # Os endereços são fixos, em models.py, e todos usam HTTPS.
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})  # noqa: S310
    with (
        urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response,  # noqa: S310
        destination.open("wb") as output,
    ):
        while chunk := response.read(CHUNK_SIZE):
            output.write(chunk)
            received += len(chunk)
            print(f"\r  {received / CHUNK_SIZE:.0f} MB", end="", flush=True)
        output.flush()
        _flush_to_disk(output.fileno())
    print()


def _flush_to_disk(descriptor: int) -> None:
    os.fsync(descriptor)


if __name__ == "__main__":
    try:
        download_models(load_settings().models_dir)
    except (OSError, CorruptedDownloadError) as error:
        sys.exit(f"Não foi possível baixar os modelos: {error}")

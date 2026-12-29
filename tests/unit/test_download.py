import hashlib
import io
import urllib.request
import zipfile
from pathlib import Path

import pytest

from infrastructure.translation import download
from infrastructure.translation.models import ModelFile, TranslationModel

CONTENT = b"modelo"
SHA256 = hashlib.sha256(CONTENT).hexdigest()


class FakeSite:
    """Responde no lugar da internet e conta os downloads."""

    def __init__(self, content: bytes) -> None:
        self.content = content
        self.downloads = 0

    def urlopen(self, request: urllib.request.Request, timeout: float) -> io.BytesIO:
        # Sem isso, o site do Argos responde 403.
        assert request.get_header("User-agent") == download.USER_AGENT
        self.downloads += 1
        return io.BytesIO(self.content)


def serve(monkeypatch: pytest.MonkeyPatch, content: bytes) -> FakeSite:
    site = FakeSite(content)
    monkeypatch.setattr(urllib.request, "urlopen", site.urlopen)
    return site


def model(*files: ModelFile) -> TranslationModel:
    return TranslationModel(folder="teste", tokenizer="", files=files)


SINGLE = model(ModelFile("model.bin", SHA256, "https://teste"))


def test_installs_and_does_not_download_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    site = serve(monkeypatch, CONTENT)

    download.install(SINGLE, tmp_path)
    download.install(SINGLE, tmp_path)

    assert [path.name for path in tmp_path.iterdir()] == ["model.bin"]
    assert (tmp_path / "model.bin").read_bytes() == CONTENT
    assert site.downloads == 1


def test_takes_every_file_from_a_zip_with_one_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w") as writing:
        writing.writestr("pasta/a", CONTENT)
        writing.writestr("pasta/b", CONTENT)
        writing.writestr("../fora.txt", "não pode sair daqui")
    site = serve(monkeypatch, package.getvalue())
    files = [ModelFile(name, SHA256, "https://teste", f"pasta/{name}") for name in ("a", "b")]

    download.install(model(*files), tmp_path)

    assert sorted(path.name for path in tmp_path.iterdir()) == ["a", "b"]
    assert site.downloads == 1


def test_a_different_file_is_never_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    serve(monkeypatch, b"adulterado")

    with pytest.raises(download.CorruptedDownloadError):
        download.install(SINGLE, tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_repairs_a_file_that_got_damaged_on_the_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Aconteceu na Sprint 2: mesmo tamanho, mas com um pedaço zerado.
    (tmp_path / "model.bin").write_bytes(b"mod\0\0\0")
    serve(monkeypatch, CONTENT)

    download.install(SINGLE, tmp_path)

    assert (tmp_path / "model.bin").read_bytes() == CONTENT

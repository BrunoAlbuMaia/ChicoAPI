"""Tradução com CTranslate2, sem internet."""

import os

# Estas bibliotecas reservam muita memória para fazer contas em paralelo. Os valores precisam
# vir antes de elas serem carregadas, e por isso ficam aqui.

# O numpy, que só é usado para descobrir o idioma: cerca de 220 MB a menos.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
# O CTranslate2 sem a MKL, da Intel: cerca de 900 MB a menos por modelo, e um pouco mais lento.
os.environ.setdefault("CT2_USE_MKL", "0")

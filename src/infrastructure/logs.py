"""Configura os logs. Nunca registrar o texto da pessoa."""

import logging

import structlog


def configure_logs(level: str, as_json: bool) -> None:
    """Uma linha por evento: colorida para ler no terminal ou em JSON para outro programa."""
    output: list[structlog.typing.Processor] = (
        [structlog.processors.format_exc_info, structlog.processors.JSONRenderer()]
        if as_json
        else [structlog.dev.ConsoleRenderer()]
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            *output,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelNamesMapping()[level]),
    )

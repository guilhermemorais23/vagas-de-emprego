"""Caixa de entrada: cada .json deixado em dados/entrada vira vaga ou currículo sozinho.

Vaga com texto já sai com os dois PDFs gravados na pasta do PC. Reenviar a mesma empresa e vaga
atualiza o que existe, sem mexer na situação da candidatura.
"""
import json
import logging
import threading
import time
from collections.abc import Callable
from pathlib import Path

INTERVALO = 3
ESPERA_COPIA = 20  # segundos: um arquivo ainda sendo copiado parece JSON quebrado

log = logging.getLogger("uvicorn.error")


def _guardar(arquivo: Path, pasta: Path):
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo.replace(pasta / f"{time.time_ns()}-{arquivo.name}")


def processar(entrada: Path, receber: Callable[[dict], None]):
    for arquivo in sorted(entrada.glob("*.json")):
        try:
            try:
                receber(json.loads(arquivo.read_text(encoding="utf-8-sig")))
            except ValueError as erro:  # JSON quebrado ou campos inválidos
                if time.time() - arquivo.stat().st_mtime > ESPERA_COPIA:
                    log.error("Arquivo recusado, veja em com-erro: %s (%s)", arquivo.name, erro)
                    _guardar(arquivo, entrada / "com-erro")
                continue
            _guardar(arquivo, entrada / "importados")
        except Exception:  # um arquivo com problema não pode parar os outros
            log.exception("Não consegui importar %s; tento de novo em seguida", arquivo.name)


def vigiar(entrada: Path, receber: Callable[[dict], None]) -> threading.Event:
    """Começa a vigiar a pasta e devolve o sinal que encerra."""
    entrada.mkdir(parents=True, exist_ok=True)
    parar = threading.Event()

    def ciclo():
        while not parar.is_set():
            processar(entrada, receber)
            parar.wait(INTERVALO)

    threading.Thread(target=ciclo, daemon=True).start()
    return parar

"""Sobe o sistema e mostra os endereços para abrir no PC e no celular."""
import os
import socket

import uvicorn

PORTA = int(os.getenv("CURRICULO_PORTA", "8000"))


def ip_na_rede() -> str | None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 80))  # não envia nada, só descobre a interface usada
            return s.getsockname()[0]
        except OSError:
            return None


if __name__ == "__main__":
    print(f"\n  No PC:      http://localhost:{PORTA}")
    if ip := ip_na_rede():
        print(f"  No celular: http://{ip}:{PORTA}  (mesmo Wi-Fi)\n")
    uvicorn.run("app.main:app", host="0.0.0.0", port=PORTA, log_level="warning")

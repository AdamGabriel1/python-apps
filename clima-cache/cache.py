"""Cache em memória com validade (TTL) e limite de tamanho."""

import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Optional


class TTLCache:
    def __init__(self, ttl_segundos: float, max_itens: int = 256,
                 relogio: Callable[[], float] = time.monotonic):
        self.ttl = ttl_segundos
        self.max_itens = max_itens
        self.relogio = relogio
        self._dados: "OrderedDict[str, tuple[float, Any]]" = OrderedDict()
        self._lock = threading.Lock()

    def obter(self, chave: str) -> Optional[Any]:
        with self._lock:
            item = self._dados.get(chave)
            if item is None:
                return None
            expira, valor = item
            if self.relogio() >= expira:
                del self._dados[chave]
                return None
            self._dados.move_to_end(chave)
            return valor

    def guardar(self, chave: str, valor: Any) -> None:
        with self._lock:
            self._dados[chave] = (self.relogio() + self.ttl, valor)
            self._dados.move_to_end(chave)
            while len(self._dados) > self.max_itens:
                self._dados.popitem(last=False)

    def __len__(self) -> int:
        with self._lock:
            return len(self._dados)

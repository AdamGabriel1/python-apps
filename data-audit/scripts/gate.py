"""Quality gate do projeto: compila o código e executa a suíte de testes.

Sai com 0 quando tudo passa. "Nenhum teste coletado" (código 5 do pytest) conta como aprovado,
para não bloquear as primeiras etapas de um projeto novo.
"""

from __future__ import annotations

import subprocess
import sys

NO_TESTS_COLLECTED = 5


def main() -> int:
    compiled = subprocess.run([sys.executable, "-m", "compileall", "-q", "src", "tests"], check=False)
    if compiled.returncode != 0:
        return compiled.returncode
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], check=False)
    if tests.returncode == NO_TESTS_COLLECTED:
        return 0
    return tests.returncode


if __name__ == "__main__":
    raise SystemExit(main())

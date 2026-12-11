"""
avvio.py - Punto d'ingresso unico per l'eseguibile MagazzinoFilamenti.exe.

  MagazzinoFilamenti.exe                  -> apre l'app del magazzino
  MagazzinoFilamenti.exe --minimized      -> avvia l'app direttamente nella tray
  MagazzinoFilamenti.exe <file G-code>    -> popup di conferma (uso da PrusaSlicer)

Il popup viene scelto quando tra gli argomenti c'e' un file esistente: PrusaSlicer
aggiunge sempre il percorso del G-code temporaneo come ultimo argomento.
"""

import os
import sys


def _file_gcode_negli_argomenti():
    for arg in sys.argv[1:]:
        if not arg.startswith("--") and os.path.isfile(arg):
            return arg
    return None


def main() -> int:
    percorso = _file_gcode_negli_argomenti()
    if percorso:
        sys.argv = [sys.argv[0], percorso]
        import popup_conferma  # import ritardato: ogni modulo configura il proprio log
        return popup_conferma.main()
    import magazzino_app
    return magazzino_app.main()


if __name__ == "__main__":
    sys.exit(main())

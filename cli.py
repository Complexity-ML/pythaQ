"""PythaQ CLI - Point d'entree en ligne de commande.

Usage:
    python -m pythaq.cli run program.pq    Execute un fichier .pq
    python -m pythaq.cli repl              REPL interactif
    python -m pythaq.cli compile program.pq  Affiche le bytecode
    python -m pythaq.cli check program.pq    Verifie syntaxe + types
    python -m pythaq.cli test              Lance les tests PythaQ
"""

import sys


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help", "help"):
        print_usage()
        return

    command = args[0]

    if command == "run":
        if len(args) < 2:
            print("Usage: pythaq run <fichier.pq>")
            return
        cmd_run(args[1])

    elif command == "repl":
        cmd_repl()

    elif command == "compile":
        if len(args) < 2:
            print("Usage: pythaq compile <fichier.pq>")
            return
        cmd_compile(args[1])

    elif command == "check":
        if len(args) < 2:
            print("Usage: pythaq check <fichier.pq>")
            return
        cmd_check(args[1])

    elif command == "test":
        cmd_test()

    else:
        # Peut-etre un fichier .pq directement
        if command.endswith(".pq"):
            cmd_run(command)
        else:
            print(f"Commande inconnue: {command}")
            print_usage()


def cmd_run(filepath: str):
    """Execute un fichier PythaQ."""
    from .lang.runtime import PythaQRuntime
    runtime = PythaQRuntime(output_stream=sys.stdout)
    success = runtime.execute_file(filepath)
    if not success:
        sys.exit(1)


def cmd_repl():
    """Lance le REPL."""
    from .lang.repl import run_repl
    run_repl()


def cmd_compile(filepath: str):
    """Affiche le bytecode d'un fichier."""
    from .lang.runtime import PythaQRuntime
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Fichier non trouve: {filepath}")
        sys.exit(1)

    runtime = PythaQRuntime()
    try:
        bytecode = runtime.disassemble(source, filepath)
        print(bytecode)
    except Exception as e:
        print(str(e))
        sys.exit(1)


def cmd_check(filepath: str):
    """Verifie un fichier sans l'executer."""
    from .lang.runtime import PythaQRuntime
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Fichier non trouve: {filepath}")
        sys.exit(1)

    runtime = PythaQRuntime()
    errors = runtime.check_source(source, filepath)
    if errors:
        for err in errors:
            print(str(err))
        sys.exit(1)
    else:
        print(f"\u2713 {filepath} : OK (aucune erreur)")


def cmd_test():
    """Lance les tests PythaQ."""
    from .lang.runtime import PythaQRuntime
    import sys
    test_code = '''
qubit q = |0>
apply H -> q
verify q
mandala q
measure q -> r
print "Test 1 OK: mesure =", r

qubit a = |0>
qubit b = |0>
apply H -> a
apply CNOT -> (a, b)
mandala a
measure a -> ra
measure b -> rb
print "Test 2 OK: Bell =", ra, rb
print ""
print "=== Tous les tests PythaQ OK ==="
'''
    runtime = PythaQRuntime(output_stream=sys.stdout)
    runtime.execute_source(test_code, "<test>")


def print_usage():
    print("""
PythaQ v2.0 - Langage Quantique Pythagoricien
==============================================

Usage: python -m pythaq.cli <commande> [args]

Commandes:
  run <fichier.pq>      Execute un programme PythaQ
  repl                  Lance le REPL interactif
  compile <fichier.pq>  Affiche le bytecode compile
  check <fichier.pq>    Verifie syntaxe et types
  test                  Lance les tests du package

Exemples:
  python -m pythaq.cli run hello.pq
  python -m pythaq.cli repl
""")


if __name__ == "__main__":
    main()

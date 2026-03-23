"""PythaQ Language - REPL (Read-Eval-Print Loop).

Shell interactif pour ecrire du PythaQ en direct.
"""

import sys
from .runtime import PythaQRuntime
from .errors import PythaQError


def run_repl():
    """Lance le REPL interactif PythaQ."""
    print("=" * 50)
    print("  PythaQ v2.0 - Langage Quantique Pythagoricien")
    print("  Tapez 'exit' ou Ctrl+C pour quitter")
    print("  Tapez 'help' pour l'aide")
    print("=" * 50)
    print()

    runtime = PythaQRuntime(output_stream=sys.stdout)
    # Accumuler les lignes pour les blocs multi-lignes
    buffer = []
    brace_depth = 0

    while True:
        try:
            prompt = ">>> " if not buffer else "... "
            line = input(prompt)

            if line.strip() == "exit":
                print("Au revoir !")
                break

            if line.strip() == "help":
                _print_help()
                continue

            if line.strip() == "memory":
                if runtime.vm:
                    print(runtime.vm.memory.get_state_summary())
                else:
                    print("  Aucun programme en cours")
                continue

            if line.strip() == "bytecode":
                if buffer:
                    source = "\n".join(buffer + [line])
                else:
                    source = line
                try:
                    print(runtime.disassemble(source))
                except PythaQError as e:
                    print(str(e))
                continue

            # Compter les accolades pour les blocs multi-lignes
            brace_depth += line.count("{") - line.count("}")
            buffer.append(line)

            if brace_depth > 0:
                continue

            # Executer le buffer complet
            source = "\n".join(buffer)
            buffer = []
            brace_depth = 0

            if source.strip():
                # Garder le meme VM pour la persistance des variables
                if runtime.vm is None:
                    runtime.execute_source(source)
                else:
                    # Re-executer en preservant l'etat de la VM
                    try:
                        from .lexer import Lexer
                        from .parser import Parser
                        from .compiler import Compiler
                        from .runtime import _compile_stdlib

                        lexer = Lexer(source)
                        tokens = lexer.tokenize()
                        parser = Parser(tokens)
                        ast = parser.parse()

                        compiler = Compiler()
                        program = compiler.compile(ast)

                        # Charger la stdlib
                        stdlib = _compile_stdlib()
                        for name, fn in stdlib.functions.items():
                            if name not in program.functions:
                                program.functions[name] = fn

                        # Executer SANS effacer l'etat (pile, globals, memoire)
                        runtime.vm.program = program
                        runtime.vm.stack = []
                        runtime.vm.call_stack = []
                        runtime.vm._halted = False

                        ip = 0
                        instrs = program.instructions
                        while ip < len(instrs) and not runtime.vm._halted:
                            instr = instrs[ip]
                            ip = runtime.vm._execute_instruction(
                                instr, ip, instrs
                            )

                    except PythaQError as e:
                        print(str(e))

        except KeyboardInterrupt:
            print("\nAu revoir !")
            break
        except EOFError:
            print("\nAu revoir !")
            break


def _print_help():
    print("""
  PythaQ - Aide rapide
  ====================

  Syntaxe :
    qubit q = |0>          Declarer un qubit
    register r[4] = |0000> Declarer un registre
    let x = 42             Variable classique
    apply H -> q           Appliquer une porte
    apply CNOT -> (q, r)   Porte 2 qubits
    apply RY(pi/4) -> q    Porte parametrique
    measure q -> result    Mesurer un qubit
    verify q               Verifier Pythagore
    mandala q              Afficher le mandala
    print "hello", x       Afficher des valeurs

  Portes :
    H, X, Y, Z, S, T          (1 qubit)
    CNOT, CZ, SWAP             (2 qubits)
    TOFFOLI                    (3 qubits)
    RX(theta), RY(theta), RZ(theta)  (parametriques)

  Controle :
    if x == 0 { ... }
    if x > 0 { ... } else { ... }
    for i in 0..10 { ... }

  Fonctions :
    fn name(param) -> type { ... }

  Commandes REPL :
    help       Cette aide
    memory     Etat de la memoire quantique
    bytecode   Afficher le bytecode
    exit       Quitter
""")

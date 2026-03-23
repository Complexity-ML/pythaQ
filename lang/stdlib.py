"""PythaQ Standard Library - Ecrit en PythaQ.

Les fonctions de la stdlib sont compilees et chargees automatiquement
avant l'execution du code utilisateur.

Le mandala est genere par des FORMULES PYTHAGORICIENNES, pas par du
code Python hardcode. C'est du vrai code PythaQ qui utilise les
intrinsics du langage (amplitude, probability, etc.) pour calculer
et afficher le mandala.

Configuration (redefinir dans votre .pq AVANT mandala) :
  let M_RAD = 20       // taille geante
  let M_THEME = 3      // forcer theme etoile

Constantes :
  M_RAD   = rayon / taille du mandala (defaut: 11)
  M_THEME = 0:auto, 1:pythagore, 2:diamant, 3:etoile, 4:celeste

Themes :
  - 1 qubit  : Triangle de Pythagore (a^2 + b^2 = c^2)
  - 2 qubits : Mandala Diamant (distance de Manhattan)
  - 3 qubits : Mandala Etoile (rayons stellaires pointes)
  - 4+ qubits: Mandala Celeste (geometrie circulaire + fond astral)

Fonctions publiques :
  bar()                  barre decorative
  frame(text)            texte encadre
  legend(q)              legende des probabilites
  mandala_pythagore(q)   theme triangle
  mandala_diamant(q)     theme losange
  mandala_etoile(q)      theme etoile
  mandala_celeste(q)     theme circulaire
"""

STDLIB_SOURCE = r'''
// ============================================================
// PythaQ Standard Library
// ============================================================

// === CONSTANTES CONFIGURABLES ===
// Defauts : M_RAD = 11, M_THEME = 0
// Redefinir avec let dans votre .pq avant mandala
// Exemple : let M_RAD = 20

// === HELPERS PUBLICS ===

fn bar() {
    let w = floor(M_RAD * 4 + 2)
    if w < 46 {
        w = 46
    }
    print "  ##" + repeat("=", w) + "##"
}

fn frame(text) {
    let w = floor(M_RAD * 4)
    if w < 44 {
        w = 44
    }
    let pad = w - len(text)
    if pad < 0 {
        pad = 0
    }
    print "  ## " + text + repeat(" ", pad) + " ##"
}

fn legend(q) {
    let ns = n_states(q)
    print ""
    print "  Composition quantique :"
    print ""
    let total = 0.0
    let bw = floor(M_RAD * 3)
    if bw < 30 {
        bw = 30
    }
    for i in 0..ns {
        let ip = probability(q, i)
        if ip > 0.001 {
            let label = basis_label(q, i)
            let bl = floor(ip * bw)
            print "    " + label + "  [" + repeat("#", bl) + repeat(".", bw - bl) + "]  " + fmt(ip * 100, 1) + "%"
        }
        total = total + ip
    }
    print ""
    bar()
    frame("Sum|ai|^2 = " + fmt(total, 6))
    if abs(total - 1) < 0.001 {
        frame("[V] PYTHAGORE VERIFIE")
    } else {
        frame("[X] ERREUR : norme != 1")
    }
    bar()
}

// ================================================================
// THEME 1 : TRIANGLE DE PYTHAGORE (1 qubit)
// |psi> = alpha|0> + beta|1>  =>  |alpha|^2 + |beta|^2 = 1
// ================================================================

fn mandala_pythagore(q) {
    let alpha = amplitude(q, 0)
    let beta = amplitude(q, 1)
    let p0 = alpha * alpha
    let p1 = beta * beta
    let norm = p0 + p1
    let theta = acos(alpha) * 2

    print ""
    bar()
    frame("")
    frame("M A N D A L A   P Y T H A G O R I C I E N")
    frame("")
    frame("Theoreme : |alpha|^2 + |beta|^2 = 1")
    frame("|psi> = alpha|0> + beta|1>")
    frame("")
    bar()
    print ""

    // === Cercle unitaire ===
    print "  Cercle unitaire : (alpha, beta) sur r = 1"
    print ""
    let cr = M_RAD
    let crows = floor(cr * 2 + 1)
    let ccols = floor(cr * 4 + 3)
    let cmid = floor(cr * 2 + 1)
    for cy in 0..crows {
        let cdy = cy - cr
        let cline = "      "
        for cx in 0..ccols {
            let cdx = (cx - cmid) * 0.5
            let cdist = sqrt(cdx * cdx + cdy * cdy)
            let cch = " "
            // Cercle
            if abs(cdist - cr) < 0.5 {
                cch = "."
            }
            // Axe horizontal
            if abs(cdy) < 0.5 {
                if abs(cdx) < cr + 0.3 {
                    cch = "-"
                }
            }
            // Axe vertical
            if abs(cdx) < 0.3 {
                if abs(cdy) < cr + 0.3 {
                    cch = "|"
                }
            }
            // Intersections
            if abs(cdist - cr) < 0.5 {
                if abs(cdy) < 0.5 {
                    cch = "o"
                }
                if abs(cdx) < 0.3 {
                    cch = "o"
                }
            }
            // Centre
            if cdist < 0.5 {
                cch = "+"
            }
            // Point d'etat (alpha, beta)
            let spx = alpha * cr
            let spy = beta * cr
            if abs(cdx - spx) < 0.6 {
                if abs(cdy - spy) < 0.6 {
                    cch = "@"
                }
            }
            cline = cline + cch
        }
        let clabel = ""
        if cy == 0 {
            clabel = "    |0>"
        }
        if cy == floor(cr) {
            clabel = "  alpha   a = " + fmt(alpha, 4)
        }
        if cy == floor(cr * 2) {
            clabel = "    |1>"
        }
        print cline + clabel
    }
    print repeat(" ", 6 + cmid) + "|"
    print repeat(" ", 4 + cmid) + "beta    b = " + fmt(beta, 4)
    print ""

    // === Triangle de Pythagore ===
    print "  Triangle : a^2 + b^2 = c^2"
    print ""
    let h = floor(M_RAD)
    for row in 0..h {
        let spaces = h + 8 - row
        let label = ""
        if row == 0 {
            label = "  c (hyp = 1)"
        }
        if row == 3 {
            label = "       theta = " + fmt(theta, 4) + " rad"
        }
        if row == 4 {
            label = "       " + fmt(theta / pi, 4) + " * pi"
        }
        if row == 0 {
            print repeat(" ", spaces) + "*" + label
        } else {
            print repeat(" ", spaces) + "/" + repeat(" ", row - 1) + "|" + label
        }
    }
    print repeat(" ", 8) + "/" + repeat("_", h - 1) + "|"
    print repeat(" ", 10) + "a = " + fmt(alpha, 4) + "    b = " + fmt(beta, 4)
    print ""

    // === Barres de probabilite ===
    let bw = floor(M_RAD * 4)
    if bw < 40 {
        bw = 40
    }
    let b0 = floor(p0 * bw)
    let b1 = floor(p1 * bw)
    print "  Probabilites :"
    print "  |0>  [" + repeat("#", b0) + repeat(".", bw - b0) + "]  " + fmt(p0 * 100, 1) + "%"
    print "  |1>  [" + repeat("#", b1) + repeat(".", bw - b1) + "]  " + fmt(p1 * 100, 1) + "%"
    print ""

    bar()
    frame("|a|^2 + |b|^2 = " + fmt(p0, 4) + " + " + fmt(p1, 4) + " = " + fmt(norm, 6))
    if abs(norm - 1) < 0.001 {
        frame("[V] PYTHAGORE VERIFIE")
    } else {
        frame("[X] ERREUR : norme = " + fmt(norm, 6))
    }
    bar()
}

// ================================================================
// THEME 2 : MANDALA DIAMANT (distance de Manhattan)
// Geometrie rhombique : |dx| + |dy|
// ================================================================

fn mandala_diamant(q) {
    let ns = n_states(q)
    let rad = M_RAD
    let rows = floor(rad * 2 + 1)
    let cols = floor(rad * 4 + 3)
    let mid_y = floor(rad)
    let mid_x = floor(rad * 2 + 1)
    let ring1 = rad / 3.0
    let ring2 = rad * 2.0 / 3.0

    print ""
    bar()
    frame("")
    frame("M A N D A L A   D I A M A N T")
    frame("")
    frame("Distance de Manhattan : |dx| + |dy|")
    frame(str(ns) + " secteurs rhombiques")
    frame("")
    bar()
    print ""

    for y in 0..rows {
        let dy = y - mid_y
        let line = "    "
        for x in 0..cols {
            let dx = (x - mid_x) * 0.5
            let rm = abs(dx) + abs(dy)

            let ch = " "

            // Fond astral
            let hv = sin(x * 12.9898 + y * 78.233) * 43758.5453
            let fh = hv - floor(hv)
            if fh > 0.97 {
                ch = "."
            }

            if rm < rad + 0.5 {
                if rm >= 0.8 {
                    let theta = atan2(dy, dx)
                    if theta < 0 {
                        theta = theta + 2 * pi
                    }
                    let sf = theta * ns / (2 * pi)
                    let sector = floor(sf)
                    if sector >= ns {
                        sector = ns - 1
                    }

                    let p = probability(q, sector)
                    let fill = sqrt(p) * (rad - 1)

                    // Anneaux
                    if abs(rm - ring1) < 0.35 {
                        ch = "."
                    }
                    if abs(rm - ring2) < 0.35 {
                        ch = "."
                    }

                    // Remplissage
                    if rm < fill {
                        let ring = rm - floor(rm)
                        if ring < 0.35 {
                            ch = "#"
                        } else {
                            ch = "*"
                        }
                    }

                    // Axes
                    if abs(dy) < 0.5 {
                        ch = "-"
                    }
                    if abs(dx) < 0.3 {
                        ch = "|"
                    }

                    // Bordure
                    if abs(rm - rad) < 0.5 {
                        ch = "+"
                    }
                }

                // Centre
                if rm < 0.8 {
                    ch = "@"
                }
            }

            line = line + ch
        }
        print line
    }

    legend(q)
}

// ================================================================
// THEME 3 : MANDALA ETOILE (rayons pointes)
// Longueur rayon = sqrt(probabilite) * R
// ================================================================

fn mandala_etoile(q) {
    let ns = n_states(q)
    let rad = M_RAD
    let rows = floor(rad * 2 + 1)
    let cols = floor(rad * 4 + 1)
    let mid_y = floor(rad)
    let mid_x = floor(rad * 2)
    let arc_r = rad / 4.0

    print ""
    bar()
    frame("")
    frame("M A N D A L A   E T O I L E")
    frame("")
    frame(str(ns) + " rayons stellaires pointes")
    frame("Longueur = sqrt(probabilite) * R")
    frame("")
    bar()
    print ""

    for y in 0..rows {
        let dy = y - mid_y
        let line = "    "
        for x in 0..cols {
            let dx = (x - mid_x) * 0.5
            let r = sqrt(dx * dx + dy * dy)

            let ch = " "

            // Fond astral
            let hv = sin(x * 12.9898 + y * 78.233) * 43758.5453
            let fh = hv - floor(hv)
            if fh > 0.96 {
                ch = "."
            }
            if fh > 0.995 {
                ch = "+"
            }

            if r >= 0.8 {
                if r < rad + 0.5 {
                    let theta = atan2(dy, dx)
                    if theta < 0 {
                        theta = theta + 2 * pi
                    }
                    let sf = theta * ns / (2 * pi)
                    let sector = floor(sf)
                    if sector >= ns {
                        sector = ns - 1
                    }
                    let frac = sf - sector
                    let cd = abs(frac - 0.5)

                    let p = probability(q, sector)
                    let ray = sqrt(p) * (rad - 1)

                    // Arc de connexion
                    if abs(r - arc_r) < 0.3 {
                        ch = "."
                    }

                    // Rayon pointe
                    if r < ray {
                        let mw = 0.5 * (ray - r) / ray
                        if cd < mw {
                            let ring = r - floor(r)
                            if ring < 0.35 {
                                ch = "#"
                            } else {
                                ch = "*"
                            }
                        }
                    }

                    // Cercle exterieur
                    if abs(r - rad) < 0.5 {
                        if cd < 0.08 {
                            ch = "+"
                        } else {
                            ch = "o"
                        }
                    }
                }
            }

            // Centre
            if r < 0.8 {
                ch = "@"
            }

            line = line + ch
        }
        print line
    }

    legend(q)
}

// ================================================================
// THEME 4 : MANDALA CELESTE (geometrie circulaire + fond astral)
// ================================================================

fn mandala_celeste(q) {
    let ns = n_states(q)
    let rad = M_RAD
    let rows = floor(rad * 2 + 1)
    let cols = floor(rad * 4 + 1)
    let mid_y = floor(rad)
    let mid_x = floor(rad * 2)
    let ring1 = rad / 3.0
    let ring2 = rad * 2.0 / 3.0
    let ring3 = rad - 0.5

    print ""
    bar()
    frame("")
    frame("M A N D A L A   C E L E S T E")
    frame("")
    frame("Geometrie circulaire : " + str(ns) + " secteurs")
    frame("Rayon = sqrt(probabilite) | Pythagore")
    frame("")
    bar()
    print ""

    for y in 0..rows {
        let dy = y - mid_y
        let line = "    "
        for x in 0..cols {
            let dx = (x - mid_x) * 0.5
            let r = sqrt(dx * dx + dy * dy)

            let ch = " "

            // Fond astral
            let hv = sin(x * 12.9898 + y * 78.233) * 43758.5453
            let fh = hv - floor(hv)
            if fh > 0.96 {
                ch = "."
            }
            if fh > 0.995 {
                ch = "+"
            }

            let theta = 0.0
            let sector = 0.0
            let ed = 0.0
            let p = 0.0
            let fill = 0.0
            let inside = 0

            if r >= 0.8 {
                if r < rad + 0.5 {
                    inside = 1
                    theta = atan2(dy, dx)
                    if theta < 0 {
                        theta = theta + 2 * pi
                    }
                    let sf = theta * ns / (2 * pi)
                    sector = floor(sf)
                    if sector >= ns {
                        sector = ns - 1
                    }
                    let frac = sf - sector
                    ed = frac
                    if frac > 0.5 {
                        ed = 1 - frac
                    }
                    p = probability(q, sector)
                    fill = sqrt(p) * (rad - 1)
                }
            }

            // Anneaux de reference
            if inside == 1 {
                if abs(r - ring1) < 0.4 {
                    ch = "."
                }
                if abs(r - ring2) < 0.4 {
                    ch = "."
                }
                if abs(r - ring3) < 0.4 {
                    ch = "."
                }
            }

            // Remplissage
            if inside == 1 {
                if r < fill {
                    let ring = r - floor(r)
                    if ring < 0.35 {
                        ch = "#"
                    } else {
                        ch = "*"
                    }
                }
            }

            // Diviseurs radiaux
            if inside == 1 {
                if ed * r < 0.35 {
                    ch = ":"
                }
            }

            // Cercle exterieur
            if inside == 1 {
                if abs(r - rad) < 0.5 {
                    ch = "o"
                }
            }

            // Centre
            if r < 0.8 {
                ch = "@"
            }

            line = line + ch
        }
        print line
    }

    legend(q)
}

// ================================================================
// DISPATCH - appele par le mot-cle "mandala q"
// ================================================================

fn __mandala(q) {
    let ns = n_states(q)
    let theme = M_THEME

    // Auto-detection par nombre de qubits
    if theme == 0 {
        if ns == 2 {
            theme = 1
        }
        if ns == 4 {
            theme = 2
        }
        if ns == 8 {
            theme = 3
        }
        if theme == 0 {
            theme = 4
        }
    }

    if theme == 1 {
        mandala_pythagore(q)
    }
    if theme == 2 {
        mandala_diamant(q)
    }
    if theme == 3 {
        mandala_etoile(q)
    }
    if theme == 4 {
        mandala_celeste(q)
    }
}
'''

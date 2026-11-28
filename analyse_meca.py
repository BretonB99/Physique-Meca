import os
import json
import copy
import math
import uuid
import urllib.request
import urllib.error
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from scipy.optimize import curve_fit

# --- CONFIGURATION ---
FICHIER_COMMANDES = "commandes.json"
NIVEAUX_VALIDES = ["seconde", "premiere", "terminale", "superieur"]

# Passerelle Cloud (à configurer plus tard avec Firebase / Supabase / GitHub)
CLOUD_CONFIG = {
    "provider": "local",  # "local", "firebase", "supabase", "github"
    "url": "",
    "token": ""
}

# --- ÉTAT GLOBAL DE LA SESSION ---
session = {
    "niveau": "terminale",
    "graphiques": {},
    "actif": None,
    "historique": [],
    "mode": "libre",        # "libre" ou "exercice"
    "exercice_actif": None,
    "eleve_info": {"nom": "", "prenom": "", "classe": ""},
    "commandes_autorisees": None  # None = toutes autorisées
}

def _init_graph_dict(titre="Nouveau graphique", x_label="x (m)", y_label="y (m)"):
    return {
        "id": str(uuid.uuid4())[:8],
        "titre": titre,
        "x_label": x_label,
        "y_label": y_label,
        "limites": None,
        "grille": True,
        "aspect_equal": False,
        "pointages": {},
        "vecteurs": [],
        "courbes": [],
        "textes": [],
        "aires": [],
        "constantes": {"g": 9.81, "m": 1.0}
    }

def _sauvegarder_etat():
    etat = copy.deepcopy(session["graphiques"])
    session["historique"].append((etat, session["actif"]))
    if len(session["historique"]) > 20:
        session["historique"].pop(0)

def _get_g(nom=None):
    cible = nom if nom else session["actif"]
    if not cible or cible not in session["graphiques"]:
        raise ValueError("Aucun graphique actif. Utilisez create_graph('nom') ou select_graph('nom').")
    return session["graphiques"][cible]
def _charger_doc():
    if not os.path.exists(FICHIER_COMMANDES):
        return {}
    try:
        with open(FICHIER_COMMANDES, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[Erreur JSON] Impossible de lire {FICHIER_COMMANDES} : {e}")
        return {}

def set_level(niveau):
    niveau = niveau.lower().strip()
    if niveau not in NIVEAUX_VALIDES:
        print(f"Niveau invalide. Choix possibles : {', '.join(NIVEAUX_VALIDES)}")
        return
    session["niveau"] = niveau
    print(f"Niveau scolaire réglé sur : {niveau.upper()}")

def get_level():
    print(f"Niveau actuel : {session['niveau'].upper()}")
    return session["niveau"]

def help(commande=None):
    doc = _charger_doc()
    if not doc:
        print("Documentation indisponible (commandes.json introuvable).")
        return

    autorisees = session["commandes_autorisees"]
    niveau_idx = NIVEAUX_VALIDES.index(session["niveau"])

    if commande:
        if commande not in doc:
            print(f"Commande '{commande}' inconnue.")
            return
        if autorisees is not None and commande not in autorisees:
            print(f"Commande '{commande}' verrouillée dans cet exercice.")
            return
        info = doc[commande]
        print(f"\n=== {commande} ===")
        print(f"Syntaxe     : {info.get('syntaxe', commande + '()')}")
        print(f"Description : {info.get('description', '')}")
        if "exemple" in info:
            print(f"Exemple     : {info['exemple']}")
        print()
        return

    print(f"\n--- COMMANDES DISPONIBLES (Niveau : {session['niveau'].upper()}) ---")
    par_cat = {}
    for cmd, info in doc.items():
        if autorisees is not None and cmd not in autorisees:
            continue
        niv_req = info.get("niveau", "seconde")
        if niv_req in NIVEAUX_VALIDES and NIVEAUX_VALIDES.index(niv_req) > niveau_idx:
            continue
        cat = info.get("categorie", "Général")
        par_cat.setdefault(cat, []).append((cmd, info.get("resume", "")))

    for cat, items in par_cat.items():
        print(f"\n[{cat}]")
        for cmd, res in sorted(items):
            print(f"  {cmd:<22} : {res}")
    print("\nTapez help('nom_commande') pour les détails.\n")
def create_graph(nom, titre=None, x_label="x (m)", y_label="y (m)"):
    _sauvegarder_etat()
    session["graphiques"][nom] = _init_graph_dict(titre or nom, x_label, y_label)
    session["actif"] = nom
    print(f"Graphique '{nom}' créé et sélectionné.")

def select_graph(nom):
    if nom not in session["graphiques"]:
        print(f"Le graphique '{nom}' n'existe pas.")
        return
    session["actif"] = nom
    print(f"Graphique '{nom}' sélectionné.")

def delete_graph(nom):
    if nom not in session["graphiques"]:
        print(f"Le graphique '{nom}' n'existe pas.")
        return
    _sauvegarder_etat()
    del session["graphiques"][nom]
    if session["actif"] == nom:
        session["actif"] = next(iter(session["graphiques"]), None)
    print(f"Graphique '{nom}' supprimé.")

def clone_graph(source, destination):
    if source not in session["graphiques"]:
        print(f"Graphique source '{source}' introuvable.")
        return
    _sauvegarder_etat()
    copie = copy.deepcopy(session["graphiques"][source])
    copie["id"] = str(uuid.uuid4())[:8]
    copie["titre"] = destination
    session["graphiques"][destination] = copie
    session["actif"] = destination
    print(f"Graphique '{source}' dupliqué vers '{destination}'.")

def list_graphs():
    if not session["graphiques"]:
        print("Aucun graphique en mémoire.")
        return
    for nom, g in session["graphiques"].items():
        marqueur = "*" if nom == session["actif"] else " "
        print(f" {marqueur} {nom} (id:{g['id']}) - {len(g['pointages'])} pointage(s), {len(g['vecteurs'])} vecteur(s)")

def undo():
    if not session["historique"]:
        print("Rien à annuler.")
        return
    session["graphiques"], session["actif"] = session["historique"].pop()
    print("Dernière action annulée.")

def clear_all():
    _sauvegarder_etat()
    session["graphiques"] = {}
    session["actif"] = None
    print("Session réinitialisée.")

def save_session(fichier="session_meca.json"):
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump({"niveau": session["niveau"], "actif": session["actif"], "graphiques": session["graphiques"]}, f, indent=2)
    print(f"Session sauvegardée dans '{fichier}'.")

def load_session(fichier="session_meca.json"):
    if not os.path.exists(fichier):
        print(f"Fichier '{fichier}' introuvable.")
        return
    _sauvegarder_etat()
    with open(fichier, "r", encoding="utf-8") as f:
        data = json.load(f)
    session["niveau"] = data.get("niveau", "terminale")
    session["graphiques"] = data.get("graphiques", {})
    session["actif"] = data.get("actif")
    print(f"Session chargée depuis '{fichier}'.")
def add_pointage(nom, t, x, y, couleur="blue", marqueur="o"):
    g = _get_g()
    _sauvegarder_etat()
    g["pointages"][nom] = {
        "t": list(map(float, t)),
        "x": list(map(float, x)),
        "y": list(map(float, y)),
        "couleur": couleur,
        "marqueur": marqueur
    }
    print(f"Pointage '{nom}' ajouté ({len(t)} points).")

def import_csv(fichier, nom="M", sep=";", t_col=0, x_col=1, y_col=2, skip_header=1):
    if not os.path.exists(fichier):
        print(f"Fichier '{fichier}' introuvable.")
        return
    t_list, x_list, y_list = [], [], []
    with open(fichier, "r", encoding="utf-8", errors="ignore") as f:
        for i, ligne in enumerate(f):
            if i < skip_header or not ligne.strip():
                continue
            parts = ligne.replace(",", ".").strip().split(sep)
            try:
                t_list.append(float(parts[t_col]))
                x_list.append(float(parts[x_col]))
                y_list.append(float(parts[y_col]))
            except (ValueError, IndexError):
                continue
    add_pointage(nom, t_list, x_list, y_list)

def import_avimeca(fichier, nom="M"):
    import_csv(fichier, nom=nom, sep="\t", t_col=0, x_col=1, y_col=2, skip_header=3)

def import_latis(fichier, nom="M"):
    import_csv(fichier, nom=nom, sep=";", t_col=0, x_col=1, y_col=2, skip_header=2)

def import_regressi(fichier, nom="M"):
    import_csv(fichier, nom=nom, sep="\t", t_col=0, x_col=1, y_col=2, skip_header=2)

def export_csv(fichier="export_pointage.csv", nom=None):
    g = _get_g()
    if not g["pointages"]:
        print("Aucun pointage à exporter.")
        return
    cible = nom if nom else next(iter(g["pointages"]))
    p = g["pointages"][cible]
    with open(fichier, "w", encoding="utf-8") as f:
        f.write("t;x;y\n")
        for t, x, y in zip(p["t"], p["x"], p["y"]):
            f.write(f"{t};{x};{y}\n")
    print(f"Pointage '{cible}' exporté vers '{fichier}'.")

def generate_parabola(nom="M", v0=10.0, angle_deg=45.0, x0=0.0, y0=0.0, g_val=9.81, dt=0.05, duree=1.5):
    rad = math.radians(angle_deg)
    t = np.arange(0, duree + dt, dt)
    x = x0 + v0 * math.cos(rad) * t
    y = y0 + v0 * math.sin(rad) * t - 0.5 * g_val * (t ** 2)
    add_pointage(nom, t, x, y)

def generate_circular(nom="M", rayon=1.0, omega=2.0, x_c=0.0, y_c=0.0, dt=0.05, duree=3.14):
    t = np.arange(0, duree + dt, dt)
    x = x_c + rayon * np.cos(omega * t)
    y = y_c + rayon * np.sin(omega * t)
    add_pointage(nom, t, x, y)
def _calculer_derivee(t, u):
    n = len(t)
    du = np.zeros(n)
    for i in range(1, n - 1):
        du[i] = (u[i + 1] - u[i - 1]) / (t[i + 1] - t[i - 1])
    if n >= 2:
        du[0] = (u[1] - u[0]) / (t[1] - t[0])
        du[-1] = (u[-1] - u[-2]) / (t[-1] - t[-2])
    return du

def get_kinematics(nom="M"):
    g = _get_g()
    if nom not in g["pointages"]:
        raise ValueError(f"Pointage '{nom}' introuvable.")
    p = g["pointages"][nom]
    t = np.array(p["t"])
    x = np.array(p["x"])
    y = np.array(p["y"])
    vx = _calculer_derivee(t, x)
    vy = _calculer_derivee(t, y)
    ax = _calculer_derivee(t, vx)
    ay = _calculer_derivee(t, vy)
    return t, x, y, vx, vy, ax, ay

def plot_velocity(nom="M", pas=1, echelle=0.1, couleur="green"):
    g = _get_g()
    _sauvegarder_etat()
    t, x, y, vx, vy, _, _ = get_kinematics(nom)
    for i in range(1, len(t) - 1, pas):
        g["vecteurs"].append({
            "type": "v", "x": float(x[i]), "y": float(y[i]),
            "dx": float(vx[i] * echelle), "dy": float(vy[i] * echelle),
            "couleur": couleur, "label": f"v{i}" if i == 1 else ""
        })
    print(f"Vecteurs vitesse tracés pour '{nom}' (échelle {echelle}).")

def plot_delta_v(nom="M", indices=None, echelle=0.2, couleur="red"):
    g = _get_g()
    _sauvegarder_etat()
    t, x, y, vx, vy, _, _ = get_kinematics(nom)
    cibles = indices if indices else range(2, len(t) - 2)
    for i in cibles:
        if 1 <= i < len(t) - 1:
            dvx = vx[i + 1] - vx[i - 1]
            dvy = vy[i + 1] - vy[i - 1]
            g["vecteurs"].append({
                "type": "dv", "x": float(x[i]), "y": float(y[i]),
                "dx": float(dvx * echelle), "dy": float(dvy * echelle),
                "couleur": couleur, "label": f"Δv{i}" if i == cibles[0] else ""
            })
    print(f"Vecteurs variation de vitesse Δv tracés pour '{nom}'.")

def plot_acceleration(nom="M", pas=1, echelle=0.05, couleur="purple"):
    g = _get_g()
    _sauvegarder_etat()
    t, x, y, _, _, ax, ay = get_kinematics(nom)
    for i in range(2, len(t) - 2, pas):
        g["vecteurs"].append({
            "type": "a", "x": float(x[i]), "y": float(y[i]),
            "dx": float(ax[i] * echelle), "dy": float(ay[i] * echelle),
            "couleur": couleur, "label": f"a{i}" if i == 2 else ""
        })
    print(f"Vecteurs accélération tracés pour '{nom}'.")

def plot_hodograph(nom="M", nom_graph="Hodographe"):
    t, _, _, vx, vy, _, _ = get_kinematics(nom)
    create_graph(nom_graph, titre=f"Hodographe de {nom}", x_label="vx (m/s)", y_label="vy (m/s)")
    g = _get_g()
    for i in range(1, len(t) - 1):
        g["vecteurs"].append({
            "type": "hodo", "x": 0.0, "y": 0.0,
            "dx": float(vx[i]), "dy": float(vy[i]),
            "couleur": "teal", "label": ""
        })
    print(f"Hodographe généré dans le graphique '{nom_graph}'.")
def set_mass(m):
    g = _get_g()
    g["constantes"]["m"] = float(m)
    print(f"Masse fixée à m = {m} kg.")

def set_gravity(g_val=9.81):
    g = _get_g()
    g["constantes"]["g"] = float(g_val)
    print(f"Intensité de la pesanteur fixée à g = {g_val} m/s².")

def plot_sum_forces(nom="M", pas=1, echelle=0.05, couleur="orange"):
    g = _get_g()
    _sauvegarder_etat()
    m = g["constantes"].get("m", 1.0)
    t, x, y, _, _, ax, ay = get_kinematics(nom)
    for i in range(2, len(t) - 2, pas):
        g["vecteurs"].append({
            "type": "F_tot", "x": float(x[i]), "y": float(y[i]),
            "dx": float(m * ax[i] * echelle), "dy": float(m * ay[i] * echelle),
            "couleur": couleur, "label": "ΣF" if i == 2 else ""
        })
    print(f"Somme des forces ΣF = m·a tracée (m = {m} kg).")

def plot_weight(nom="M", pas=1, echelle=0.05, couleur="brown"):
    g = _get_g()
    _sauvegarder_etat()
    m = g["constantes"].get("m", 1.0)
    g_val = g["constantes"].get("g", 9.81)
    p = g["pointages"][nom]
    for i in range(0, len(p["t"]), pas):
        g["vecteurs"].append({
            "type": "P", "x": float(p["x"][i]), "y": float(p["y"][i]),
            "dx": 0.0, "dy": float(-m * g_val * echelle),
            "couleur": couleur, "label": "P" if i == 0 else ""
        })
    print("Vecteur poids P tracé.")

def plot_energies(nom="M", nom_graph="Bilan_Energetique"):
    g_src = _get_g()
    m = g_src["constantes"].get("m", 1.0)
    g_val = g_src["constantes"].get("g", 9.81)
    t, _, y, vx, vy, _, _ = get_kinematics(nom)
    v2 = vx**2 + vy**2
    ec = 0.5 * m * v2
    epp = m * g_val * (y - np.min(y))
    em = ec + epp

    create_graph(nom_graph, titre=f"Énergies de {nom}", x_label="t (s)", y_label="Énergie (J)")
    g_dest = _get_g()
    g_dest["courbes"].extend([
        {"x": t.tolist(), "y": ec.tolist(), "couleur": "blue", "label": "Ec (J)"},
        {"x": t.tolist(), "y": epp.tolist(), "couleur": "green", "label": "Epp (J)"},
        {"x": t.tolist(), "y": em.tolist(), "couleur": "red", "label": "Em (J)"}
    ])
    print(f"Courbes Ec, Epp et Em générées dans '{nom_graph}'.")

def check_kepler_areas(nom="M", centre=(0.0, 0.0), dt_indices=2):
    g = _get_g()
    _sauvegarder_etat()
    p = g["pointages"][nom]
    x, y = np.array(p["x"]), np.array(p["y"])
    xc, yc = centre
    aires = []
    for k in range(0, len(x) - dt_indices, dt_indices):
        pts = [(xc, yc)] + [(float(x[j]), float(y[j])) for j in range(k, k + dt_indices + 1)]
        # Formule du lacet (Shoelace) pour l'aire balayée
        aire = 0.5 * abs(sum(pts[i][0]*pts[(i+1)%len(pts)][1] - pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts))))
        aires.append(aire)
        if k % (dt_indices * 2) == 0:
            g["aires"].append({"points": pts, "couleur": "gold", "alpha": 0.35})
    print(f"Aires balayées calculées : moyenne = {np.mean(aires):.4e} m², écart-type = {np.std(aires):.4e}")
def plot_time_graphs(nom="M"):
    t, x, y, vx, vy, _, _ = get_kinematics(nom)
    create_graph(f"{nom}_x_t", titre=f"x(t) pour {nom}", x_label="t (s)", y_label="x (m)")
    _get_g()["courbes"].append({"x": t.tolist(), "y": x.tolist(), "couleur": "blue", "label": "x(t)"})

    create_graph(f"{nom}_y_t", titre=f"y(t) pour {nom}", x_label="t (s)", y_label="y (m)")
    _get_g()["courbes"].append({"x": t.tolist(), "y": y.tolist(), "couleur": "green", "label": "y(t)"})

    create_graph(f"{nom}_vx_t", titre=f"vx(t) pour {nom}", x_label="t (s)", y_label="vx (m/s)")
    _get_g()["courbes"].append({"x": t.tolist(), "y": vx.tolist(), "couleur": "orange", "label": "vx(t)"})

    create_graph(f"{nom}_vy_t", titre=f"vy(t) pour {nom}", x_label="t (s)", y_label="vy (m/s)")
    _get_g()["courbes"].append({"x": t.tolist(), "y": vy.tolist(), "couleur": "red", "label": "vy(t)"})
    print(f"Graphiques horaires créés : {nom}_x_t, {nom}_y_t, {nom}_vx_t, {nom}_vy_t.")

def fit_model(nom="M", modele="affine", axe="y_x"):
    g = _get_g()
    _sauvegarder_etat()
    p = g["pointages"][nom]
    t, x, y = np.array(p["t"]), np.array(p["x"]), np.array(p["y"])

    if axe == "y_x":
        X, Y = x, y
    elif axe == "x_t":
        X, Y = t, x
    elif axe == "y_t":
        X, Y = t, y
    else:
        raise ValueError("Axe invalide. Utilisez 'y_x', 'x_t' ou 'y_t'.")

    x_fit = np.linspace(np.min(X), np.max(X), 200)

    if modele == "affine":
        a, b = np.polyfit(X, Y, 1)
        y_fit = a * x_fit + b
        eq = f"y = {a:.3f}x + {b:.3f}"
    elif modele == "parabole":
        a, b, c = np.polyfit(X, Y, 2)
        y_fit = a * (x_fit**2) + b * x_fit + c
        eq = f"y = {a:.3f}x² + {b:.3f}x + {c:.3f}"
    elif modele == "sinus":
        def f_sin(u, A, w, phi, offset):
            return A * np.sin(w * u + phi) + offset
        popt, _ = curve_fit(f_sin, X, Y, p0=[(np.max(Y)-np.min(Y))/2, 2.0, 0.0, np.mean(Y)], maxfev=5000)
        y_fit = f_sin(x_fit, *popt)
        eq = f"y = {popt[0]:.2f}·sin({popt[1]:.2f}x + {popt[2]:.2f}) + {popt[3]:.2f}"
    else:
        raise ValueError("Modèle inconnu. Choix : 'affine', 'parabole', 'sinus'.")

    g["courbes"].append({"x": x_fit.tolist(), "y": y_fit.tolist(), "couleur": "black", "label": f"Modèle : {eq}"})
    print(f"Ajustement réussi : {eq}")
def set_title(titre):
    _get_g()["titre"] = titre

def set_labels(x_label, y_label):
    g = _get_g()
    g["x_label"] = x_label
    g["y_label"] = y_label

def set_limits(xmin, xmax, ymin, ymax):
    _get_g()["limites"] = [xmin, xmax, ymin, ymax]

def set_equal_aspect(actif=True):
    _get_g()["aspect_equal"] = bool(actif)

def add_text(x, y, texte, couleur="black"):
    _get_g()["textes"].append({"x": float(x), "y": float(y), "texte": texte, "couleur": couleur})

def show_graph(nom=None):
    g = _get_g(nom)
    fig, ax = plt.subplots(figsize=(8, 5))

    for aire in g["aires"]:
        poly = Polygon(aire["points"], closed=True, facecolor=aire["couleur"], alpha=aire["alpha"], edgecolor="orange")
        ax.add_patch(poly)

    for p_nom, p in g["pointages"].items():
        ax.plot(p["x"], p["y"], marker=p["marqueur"], linestyle="None", color=p["couleur"], label=f"Pointage {p_nom}")

    for c in g["courbes"]:
        ax.plot(c["x"], c["y"], color=c["couleur"], label=c.get("label", ""))

    for v in g["vecteurs"]:
        ax.quiver(v["x"], v["y"], v["dx"], v["dy"], angles="xy", scale_units="xy", scale=1,
                  color=v["couleur"], width=0.005, label=v["label"] if v["label"] else "_nolegend_")

    for txt in g["textes"]:
        ax.text(txt["x"], txt["y"], txt["texte"], color=txt["couleur"], fontsize=10, fontweight="bold")

    ax.set_title(g["titre"])
    ax.set_xlabel(g["x_label"])
    ax.set_ylabel(g["y_label"])
    if g["limites"]:
        ax.set_xlim(g["limites"][0], g["limites"][1])
        ax.set_ylim(g["limites"][2], g["limites"][3])
    if g["aspect_equal"]:
        ax.set_aspect("equal", adjustable="box")
    if g["grille"]:
        ax.grid(True, linestyle="--", alpha=0.6)

    handles, labels = ax.get_legend_handles_labels()
    if labels:
        ax.legend()

    plt.tight_layout()
    plt.show()
def _resoudre_commandes_autorisees(cmd_config):
    if not cmd_config:
        return None
    doc = _charger_doc()
    autorisees = set()
    for cat, val in cmd_config.items():
        if val is True:
            for c, info in doc.items():
                if info.get("categorie") == cat:
                    autorisees.add(c)
        elif isinstance(val, list):
            autorisees.update(val)
    # Commandes vitales toujours accessibles en mode exercice
    autorisees.update(["help", "show_graph", "undo", "list_graphs", "submit_answer", "submit_exercise", "exit_exercise"])
    return list(autorisees)

def create_exercise(data, code=None):
    code_ex = code if code else f"{str(uuid.uuid4())[:3].upper()}-{str(uuid.uuid4())[:3].upper()}"
    exercice_obj = {
        "code": code_ex,
        "titre": data.get("titre", "Exercice de mécanique"),
        "niveau": data.get("niveau", "terminale"),
        "consigne": data.get("consigne", ""),
        "cmd": data.get("cmd", {}),
        "graphiques_init": data.get("graphiques", {}),
        "questions": data.get("questions", []),
        "soumissions": {}
    }
    os.makedirs("exercices", exist_ok=True)
    with open(f"exercices/{code_ex}.json", "w", encoding="utf-8") as f:
        json.dump(exercice_obj, f, indent=2, ensure_ascii=False)
    print(f"\n[EXERCICE CRÉÉ] Code d'accès : {code_ex}")
    print(f"Titre : {exercice_obj['titre']} | Niveau : {exercice_obj['niveau']}")
    return code_ex

def start_exercise(code, nom="Élève", prenom="", classe=""):
    chemin = f"exercices/{code}.json"
    if not os.path.exists(chemin):
        print(f"Exercice '{code}' introuvable.")
        return
    with open(chemin, "r", encoding="utf-8") as f:
        ex = json.load(f)

    _sauvegarder_etat()
    session["mode"] = "exercice"
    session["exercice_actif"] = ex
    session["eleve_info"] = {"nom": nom, "prenom": prenom, "classe": classe}
    session["niveau"] = ex.get("niveau", "terminale")
    session["graphiques"] = copy.deepcopy(ex.get("graphiques_init", {}))
    session["actif"] = next(iter(session["graphiques"]), None)
    session["commandes_autorisees"] = _resoudre_commandes_autorisees(ex.get("cmd"))
    session["reponses_eleve"] = {}

    print(f"\n=== MODE EXERCICE : {ex['titre']} ({code}) ===")
    if ex["consigne"]:
        print(f"Consigne : {ex['consigne']}")
    for idx, q in enumerate(ex.get("questions", []), 1):
        print(f"  Q{idx} : {q.get('enonce', '')}")
    print("Tapez help() pour voir uniquement les commandes autorisées.\n")

def submit_answer(num_question, valeur):
    if session["mode"] != "exercice":
        print("Vous n'êtes pas dans un exercice.")
        return
    session["reponses_eleve"][str(num_question)] = valeur
    print(f"Réponse enregistrée pour la question {num_question}.")

def _evaluer_copie(ex, graphiques_eleve, reponses_eleve):
    score, total = 0, 0
    details = []
    for idx, q in enumerate(ex.get("questions", []), 1):
        total += 1
        attendu = q.get("attendu")
        tol = q.get("tolerance", 0.05)
        rep = reponses_eleve.get(str(idx))
        ok = False
        if isinstance(attendu, (int, float)) and isinstance(rep, (int, float)):
            ok = abs(rep - attendu) <= abs(attendu * tol)
        elif str(rep).strip().lower() == str(attendu).strip().lower():
            ok = True
        if ok:
            score += 1
        details.append({"question": idx, "valide": ok, "reponse": rep})
    return score, total, details

def submit_exercise():
    if session["mode"] != "exercice" or not session["exercice_actif"]:
        print("Aucun exercice en cours.")
        return
    ex = session["exercice_actif"]
    score, total, details = _evaluer_copie(ex, session["graphiques"], session.get("reponses_eleve", {}))
    identite = f"{session['eleve_info']['prenom']} {session['eleve_info']['nom']} ({session['eleve_info']['classe']})".strip()

    chemin = f"exercices/{ex['code']}.json"
    if os.path.exists(chemin):
        with open(chemin, "r", encoding="utf-8") as f:
            ex_disk = json.load(f)
        ex_disk["soumissions"][identite] = {
            "score": f"{score}/{total}",
            "details": details,
            "graphiques": session["graphiques"]
        }
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(ex_disk, f, indent=2, ensure_ascii=False)

    print(f"\n[COPIE ENVOYÉE] Score automatique : {score}/{total}")
    for d in details:
        statut = "OK" if d["valide"] else "À revoir"
        print(f"  - Question {d['question']} : {statut} (Votre réponse : {d['reponse']})")

def exit_exercise():
    session["mode"] = "libre"
    session["exercice_actif"] = None
    session["commandes_autorisees"] = None
    print("Retour en mode libre. Toutes les commandes sont déverrouillées.")

def show_dashboard(code):
    chemin = f"exercices/{code}.json"
    if not os.path.exists(chemin):
        print(f"Exercice '{code}' introuvable.")
        return
    with open(chemin, "r", encoding="utf-8") as f:
        ex = json.load(f)
    print(f"\n=== TABLEAU DE BORD : {ex['titre']} ({code}) ===")
    soumissions = ex.get("soumissions", {})
    if not soumissions:
        print("Aucune copie reçue pour le moment.")
        return
    for eleve, res in soumissions.items():
        print(f" - {eleve:<25} | Score : {res['score']} | Graphiques : {len(res['graphiques'])}")
    print()
def _construire_environnement():
    toutes_fonctions = {
        "help": help, "set_level": set_level, "get_level": get_level,
        "create_graph": create_graph, "select_graph": select_graph,
        "delete_graph": delete_graph, "clone_graph": clone_graph,
        "list_graphs": list_graphs, "undo": undo, "clear_all": clear_all,
        "save_session": save_session, "load_session": load_session,
        "add_pointage": add_pointage, "import_csv": import_csv,
        "import_avimeca": import_avimeca, "import_latis": import_latis,
        "import_regressi": import_regressi, "export_csv": export_csv,
        "generate_parabola": generate_parabola, "generate_circular": generate_circular,
        "get_kinematics": get_kinematics, "plot_velocity": plot_velocity,
        "plot_delta_v": plot_delta_v, "plot_acceleration": plot_acceleration,
        "plot_hodograph": plot_hodograph, "set_mass": set_mass,
        "set_gravity": set_gravity, "plot_sum_forces": plot_sum_forces,
        "plot_weight": plot_weight, "plot_energies": plot_energies,
        "check_kepler_areas": check_kepler_areas, "plot_time_graphs": plot_time_graphs,
        "fit_model": fit_model, "set_title": set_title, "set_labels": set_labels,
        "set_limits": set_limits, "set_equal_aspect": set_equal_aspect,
        "add_text": add_text, "show_graph": show_graph,
        "create_exercise": create_exercise, "start_exercise": start_exercise,
        "submit_answer": submit_answer, "submit_exercise": submit_exercise,
        "exit_exercise": exit_exercise, "show_dashboard": show_dashboard
    }

    autorisees = session["commandes_autorisees"]
    if autorisees is not None:
        toutes_fonctions = {k: v for k, v in toutes_fonctions.items() if k in autorisees}

    env = {"__builtins__": None, "True": True, "False": False, "None": None, "range": range, "len": len, "list": list, "dict": dict}
    env.update(toutes_fonctions)
    return env

def executer_commande(ligne_brute):
    cmd = ligne_brute.strip()
    if not cmd or cmd.startswith("#"):
        return True
    if cmd in ["exit", "quit", "exit()", "quit()"]:
        return False

    env = _construire_environnement()

    # Raccourci sans parenthèses (ex: "help", "undo", "show_graph")
    if cmd in env and callable(env[cmd]):
        cmd = f"{cmd}()"

    try:
        exec(cmd, env, {})
    except Exception as e:
        print(f"[Erreur] {e}")
    return True

def lancer_terminal():
    print("=========================================================")
    print("  ANALYSE MÉCANIQUE - TERMINAL PÉDAGOGIQUE (v2.0)")
    print("  Tapez help() pour la liste des commandes, exit pour quitter.")
    print("=========================================================\n")

    buffer = ""
    while True:
        try:
            prefixe = f"[{session['mode'].upper()}:{session['actif'] or 'aucun'}] > " if not buffer else "... "
            ligne = input(prefixe)
            buffer += ("\n" + ligne) if buffer else ligne

            # Gestion des saisies multi-lignes (parenthèses/accolades ouvertes)
            if buffer.count("(") > buffer.count(")") or buffer.count("{") > buffer.count("}") or buffer.count("[") > buffer.count("]"):
                continue

            continuer = executer_commande(buffer)
            buffer = ""
            if not continuer:
                print("Fermeture du terminal.")
                break
        except (KeyboardInterrupt, EOFError):
            print("\nFermeture du terminal.")
            break

if __name__ == "__main__":
    lancer_terminal()

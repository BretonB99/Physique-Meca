# Analyse Mécanique — Terminal Pédagogique

**Analyse Mécanique** est un environnement en ligne de commande (terminal) conçu pour l'enseignement de la physique-chimie au lycée (Seconde, Première, Terminale) et dans le supérieur.

Il offre une interface unifiée :
* **Pour l'enseignant** : exécution directe en local dans un terminal Python pour préparer des séances, projeter des tracés et créer des exercices verrouillés avec correction automatique.
* **Pour les élèves** : accès immédiat sans installation depuis un navigateur web via **GitHub Pages** et **Pyodide** (Python en WebAssembly), reproduisant fidèlement le terminal du professeur.

---

## Fonctionnalités principales

* **Cinématique et Dynamique** : tracé des vecteurs vitesse \(\vec{v}\), variation de vitesse \(\Delta\vec{v}\), accélération \(\vec{a}\), hodographe, somme des forces \(\sum\vec{F} = m\vec{a}\), poids \(\vec{P}\), bilan énergétique (\(E_c\), \(E_{pp}\), \(E_m\)) et loi des aires de Kepler.
* **Import multi-formats** : compatibilité native avec les exports **CSV**, **Aviméca**, **Latis-Pro** et **Regressi**, ainsi que la génération de trajectoires théoriques (parabolique, circulaire).
* **Modélisation mathématique** : ajustement de courbes (affine, parabolique, sinusoïdale) et tracé automatique des équations horaires x(t), y(t), \(v_x(t)\), \(v_y(t)\).
* **Niveaux scolaires adaptatifs** : filtrage dynamique de l'aide (`set_level('seconde' | 'premiere' | 'terminale' | 'superieur')`).
* **Mode Exercice & Évaluation** : création d'activités avec code d'accès (`create_exercise`), verrouillage des commandes par catégorie, auto-correction des réponses (`submit_answer`) et tableau de bord enseignant (`show_dashboard`).

---

## Installation et utilisation

### 1. Poste Enseignant (Terminal local)

1. Clonez ce dépôt :
   ```bash
   git clone https://github.com<votre-utilisateur>/<nom-du-depot>.git
   cd <nom-du-depot>
   ```
2. Installez les dépendances Python :
   ```bash
   pip install -r requirements.txt
   ```
3. Lancez le terminal :
   ```bash
   python analyse_meca.py
   ```

### 2. Accès Élèves (En ligne via GitHub Pages)

1. Activez **GitHub Pages** dans les paramètres du dépôt (**Settings → Pages → Branch `main` / `/root`**).
2. Partagez l'URL générée aux élèves (`https://<votre-utilisateur>.github.io/<nom-du-depot>/`).
3. Aucune installation n'est requise côté élève : le moteur Python et les graphiques s'exécutent directement dans le navigateur.

---

## Exemple rapide dans le terminal

```python
create_graph("chute", titre="Chute parabolique")
generate_parabola("M", v0=10, angle_deg=45)
plot_velocity("M", pas=2, echelle=0.1)
plot_delta_v("M", echelle=0.25)
fit_model("M", modele="parabole")
show_graph()
```

---

## Structure du projet

* `analyse_meca.py` : moteur principal de calcul physique, d'exécution sécurisée et de gestion des exercices.
* `commandes.json` : base documentaire des commandes, syntaxes, niveaux et catégories.
* `index.html` : portail web élève intégrant le terminal interactif (Pyodide) et le rendu graphique.
* `requirements.txt` : bibliothèques Python requises pour l'exécution locale.
* `LICENSE` : licence libre MIT.

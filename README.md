# ULM Hybrid Lab — application interactive

Cette application transforme le notebook `propulsion_ULM_hybride` en interface utilisateur. L'utilisateur manipule les paramètres et consulte les résultats dans le navigateur ; il n'a pas besoin de voir ni de saisir du code pendant l'utilisation.

## Étape 1 — Installer les outils
1. Installer Python 3.10 ou plus récent.
2. Installer Visual Studio Code.
3. Dans VS Code, installer l'extension **Python** (Microsoft).

## Étape 2 — Ouvrir le projet
1. Télécharger et extraire `ULM_Hybride_Application.zip`.
2. Dans VS Code : **File > Open Folder**.
3. Choisir le dossier `ULM_Hybride_Application`.
4. Ouvrir **Terminal > New Terminal**.

## Étape 3 — Créer l'environnement Python
Dans le terminal, exécuter :

Windows PowerShell :
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Si l'activation PowerShell est bloquée, utiliser l'invite de commandes :
```bat
.venv\Scripts\activate.bat
```

## Étape 4 — Installer les dépendances
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Étape 5 — Démarrer l'application
```bash
python -m streamlit run ulm_app/app.py
```
Le navigateur ouvre automatiquement l'application. Si ce n'est pas le cas, copier l'adresse locale affichée dans le terminal (généralement `http://localhost:8501`).

## Étape 6 — Utiliser l'application
1. Dans le panneau gauche, choisir une architecture puis la masse maximale, la durée et la distance.
2. Page **1 · Vue d'ensemble** : bouton **Excel** en haut (classeur de 6 feuilles : synthèse, détails des calculs, masses, hypothèses, mission, composants) ; masse de la cellule, charge utile et altitude modifiables, ainsi que les rendements, densités, paramètres de batterie, carburant et réserves (menu « Hypothèses du modèle ») ; l'altitude fixe la masse volumique de l'air (atmosphère standard) ; vitesse, masse estimée, marge de masse, puissances au décollage, en montée et en croisière, carburant et énergie électrique consommés. Un bouton **Détail du calcul** au-dessus de chaque grandeur affiche les étapes du calcul. La répartition des masses est en dessous.
3. Page **2 · Architecture et composants** : schéma énergétique, puis un ou deux composants réels par famille (photo, nom, référence, courte description, lien vers le site officiel ou la page de caractéristiques). Un composant sans photo est présenté avec son nom, sa référence et ses caractéristiques ; sans référence, il est ignoré.
4. Page **3 · Simulation de vol** : cliquer sur **🚀 Lancer la mission**. L'animation démarre seule ; dans le schéma, les composants en marche sont verts et ceux à l'arrêt sont rouges. Le bouton **⬇ Télécharger la simulation** enregistre un fichier HTML interactif qui s'ouvre dans n'importe quel navigateur, sans Internet.

## Composants réels et images
`ulm_app/composants.py` contient le catalogue (23 composants : moteurs thermiques Rotax, Jabiru et Hirth ; moteurs électriques EMRAX, Pipistrel, Safran, Geiger et Yuneec ; batteries) avec puissance, masse, caractéristiques et lien avec les caractéristiques et les liens de chaque fiche. Pour chaque famille, l'application garde les composants dont la puissance ou la capacité satisfait l'exigence du modèle, privilégie ceux encore en production, puis affiche les deux premiers dont la photo est disponible.

Les images sont téléchargées depuis Internet au premier affichage (API Wikipédia ou image de la page du constructeur) et enregistrées dans `ulm_app/assets/images/`. Pour tout télécharger d'un coup : `python ulm_app/composants.py`. Vous pouvez aussi déposer vos propres fichiers dans ce dossier, nommés comme l'identifiant du composant (par exemple `rotax_912ul.jpg`).

Limites : les données du catalogue sont à revérifier auprès des constructeurs ; les masses des fiches n'incluent pas toujours contrôleur, câbles, supports et refroidissement ; les images appartiennent à leurs auteurs et doivent être créditées dans un rapport.

## Apparence
Le thème clair est imposé par `.streamlit/config.toml` : les cartes restent lisibles même si le navigateur ou Windows est en mode sombre. Redémarrez l'application après toute modification de ce fichier.

## Organisation des fichiers
- `ulm_app/app.py` : interface visuelle Streamlit.
- `ulm_app/core.py` : calculs issus du notebook original.
- `ulm_app/charts.py` : schéma, répartition des masses et animation.
- `ulm_app/composants.py` : catalogue de composants réels et téléchargement des images.
- `requirements.txt` : bibliothèques nécessaires.

## Important
Le modèle reste un modèle simplifié d'avant-projet. Les résultats dépendent des hypothèses définies dans `core.py`. Ils ne constituent pas une conception détaillée, une analyse de sécurité, ni une certification aéronautique. Une validation par des spécialistes est indispensable avant toute utilisation réelle.


## Lancement de la simulation
Dans l'onglet **Simulation de vol**, cliquer sur **🚀 Lancer la mission**. L'animation démarre automatiquement : l'avion suit le profil (décollage, montée, croisière, descente), les puissances, le carburant et la batterie se mettent à jour, et les liaisons actives de l'architecture changent de couleur. Chaque nouveau clic relance la mission depuis le décollage. Les boutons **Pause** et **Reprendre** sont sous le graphique ; **Réinitialiser** masque la simulation.

Dans VS Code, vous pouvez aussi appuyer sur **F5** (configuration « Lancer l'application ULM ») au lieu de taper la commande Streamlit.

Cette animation est une simulation numérique simplifiée du profil de mission (décollage, montée, croisière, descente), et non un simulateur 3D ni un modèle certifié. Une simulation aéronautique réaliste nécessiterait des données validées sur l'aérodynamique, les moteurs, les hélices, la dynamique de vol et la gestion énergétique.

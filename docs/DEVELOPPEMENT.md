# Développer Subly

## Lancer depuis les sources

Python 3.12 ou plus récent est requis (projet testé avec Python 3.14).

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python main.py
```

Pour exécuter l'application sans la tester ni la compiler, `requirements.txt` suffit.

## Compiler

Depuis Windows, pour les deux systèmes :

```powershell
.venv\Scripts\python tools\build.py        # dist\Subly\Subly.exe, FFmpeg inclus
.venv\Scripts\python tools\installers.py   # les deux installeurs et SHA256SUMS.txt
```

La première fois, `tools/downloads.py` télécharge environ 280 Mo dans `.tools\` (FFmpeg, Inno Setup, Python et Qt pour Linux). Chaque fichier est comparé à une empreinte SHA-256 fixée dans le code. Rien n'est installé ni écrit hors du projet.

## Tester

```powershell
.venv\Scripts\python -m pytest
```

| Dossier | Contenu |
|---|---|
| `tests/core` | Exécute les scripts d'origine et Subly sur des dossiers identiques, dont 340 générés aléatoirement, puis compare commandes, fichiers et contenus. |
| `tests/integration` | Même comparaison avec le vrai FFmpeg, octet par octet, puis contrôle des pistes avec FFprobe. |
| `tests/ui` | Pilote la fenêtre : clics, clavier, glisser-déposer, traitements réels, annulation, fermeture. |
| `tests/packaging` | Pilote `Subly.exe` jusqu'à un film terminé, sans Python ni FFmpeg dans le `PATH`. Déballe l'installeur Windows et exécute celui de Linux dans Git Bash. Ignoré si rien n'est compilé. |

`tools/screenshots.py DOSSIER [--light] [--bundled-icons]` produit une image de chaque page pour relire le design.

## Architecture

```
main.py                    point d'entrée
subly/core/                règles métier, sans aucune dépendance à Qt
  movies.py tvshows.py sync.py rename.py    un module par script
  clean.py                                  noms devinés
  language.py episodes.py muxing.py formats.py renaming.py    règles communes
  workspace.py                              sélection de fichiers et de dossiers
  ffmpeg.py                                 exécution, progression, annulation
subly/services/            réglages, détection de FFmpeg, FFprobe
subly/ui/                  contrôleurs Qt et traitements en arrière-plan
subly/ui/qml/              interface Qt Quick (Subly/ composants, pages/ écrans)
assets/                    logo, icône, police d'icônes pour les systèmes sans celle de Windows 11
packaging/                 recettes des installeurs
tools/                     compilation, installeurs, captures d'écran
reference/original_scripts/  les quatre scripts, inchangés
```

Chaque module métier sépare deux étapes : `plan()` décide quoi faire, et c'est ce que montre l'aperçu ; `execute()` le fait.

`reference/original_scripts` fait foi. Ne modifiez pas ces fichiers : un test contrôle leur empreinte.

## Différences avec les scripts

Pour un MP4, les règles de détection, de nommage, de mapping, de codec, de métadonnées et de suppression sont les mêmes. Deux règles ont été ajoutées à la demande : la séparation entre films et épisodes, et l'acceptation des autres formats vidéo. Les situations où un script s'arrêtait sur une erreur Python sont traitées autrement :

- **Nom déjà pris (TV Show subtitles).** Le script supprimait l'épisode source, puis plantait au renommage en laissant un `.temp.mp4`. Subly signale le conflit et ne touche à rien.
- **Nom déjà pris (Rename episodes).** Le script s'arrêtait au premier conflit. Subly l'annonce dans l'aperçu, laisse ce fichier intact et continue avec les autres.
- **Annulation.** Elle n'existait pas. Subly arrête FFmpeg et supprime le fichier incomplet.

Règles d'origine conservées qui peuvent surprendre :

- Rename episodes ne traite que les extensions en minuscules (`.mp4`, `.mkv`, `.srt`) ;
- la langue doit être un mot séparé : `Show S01E01 en.srt` est reconnu, `Show S01E01_en.srt` ne l'est pas ;
- `1x01` est reconnu par Rename episodes, mais pas par TV Show subtitles ;
- si FFmpeg échoue, il peut laisser un fichier de sortie incomplet, comme avec les scripts.

Un SRT importé depuis un autre dossier que celui de la vidéo suit les mêmes règles de nom, et il est aussi supprimé après réussite.

## Publier une version

1. Changer `__version__` dans `subly/__init__.py` (par exemple `2.2.0`).
2. Ajouter une section `## 2.2.0 - AAAA-MM-JJ` en haut de `CHANGELOG.md` : elle devient le texte de la version sur GitHub.
3. Compiler et tester :

   ```powershell
   .venv\Scripts\python tools\build.py
   .venv\Scripts\python tools\installers.py
   .venv\Scripts\python -m pytest
   ```

4. Enregistrer les changements avec `git commit`, puis publier :

   ```powershell
   .venv\Scripts\python tools\release.py
   ```

`tools/release.py` contrôle que tout est enregistré, que la version est nouvelle et que les installeurs correspondent à cette version. Il crée ensuite le tag `v2.2.0`, l'envoie et publie les installeurs. Les liens du README mènent toujours à la dernière version.

La numérotation suit `MAJEUR.MINEUR.CORRECTIF` : une rupture, une nouveauté ou une correction.

La connexion à GitHub est propre au projet (`.tools\gh-config`, jamais envoyé). Si elle manque, `tools/release.py` affiche la commande à lancer.

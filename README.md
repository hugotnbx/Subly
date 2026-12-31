<div align="center">

<img src="assets/Subly_logo_transparent.png" alt="Logo de Subly" width="120">

# Subly

Ajoute, resynchronise et range les sous-titres de tes films et séries.

**[⬇ Télécharger pour Windows](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-windows-x64-setup.exe)** &nbsp;·&nbsp;
**[⬇ Télécharger pour Linux](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-x86_64.run)** &nbsp;·&nbsp;
[Toutes les versions](https://github.com/hugotnbx/Subly/releases) &nbsp;·&nbsp;
[Nouveautés](CHANGELOG.md)

</div>

![Page d'accueil de Subly](docs/images/accueil.png)

## Installer

FFmpeg est inclus : il n'y a rien d'autre à installer. Aucun droit d'administrateur n'est demandé.

### Windows

Windows 10 (1809 ou plus récent) ou Windows 11, 64 bits.

1. Télécharge [`Subly-windows-x64-setup.exe`](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-windows-x64-setup.exe).
2. Lance le fichier et suis les étapes.
3. Si Windows affiche « Windows a protégé votre ordinateur », clique sur **Informations complémentaires**, puis sur **Exécuter quand même**. Ce message apparaît parce que l'installeur n'est pas signé.

Pour désinstaller : **Paramètres > Applications > Applications installées > Subly**.

### Linux

64 bits (Intel ou AMD), glibc 2.34 ou plus récent : Ubuntu 22.04, Debian 12, Fedora 35 ou plus récents.

> L'installeur Linux n'a pas encore été essayé sur une vraie machine Linux.

1. Télécharge [`Subly-linux-x86_64.run`](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-x86_64.run).
2. Dans le dossier du téléchargement, lance :

   ```sh
   sh Subly-linux-x86_64.run
   ```

3. Ouvre Subly depuis le menu des applications. S'il manque des bibliothèques système, le script donne la commande pour les installer.

Pour désinstaller : `~/.local/share/subly-app/uninstall.sh`

### Mettre à jour ou revenir à une version précédente

Ferme Subly, puis lance l'installeur de la version voulue : il remplace celle qui est installée et garde tes réglages. Chaque version reste disponible sur la page [Releases](https://github.com/hugotnbx/Subly/releases), avec ses nouveautés et un fichier `SHA256SUMS.txt` pour vérifier les téléchargements.

## Utiliser

| Page | Ce qu'elle fait |
|---|---|
| **Movies subtitles** | Ajoute à un film ses sous-titres anglais et français : `Film en.srt` et `Film fr.srt` vont avec `Film.mkv`. |
| **TV Show subtitles** | Fait la même chose pour les épisodes, associés par leur numéro `S01E01`. |
| **Fix subtitles time** | Avance ou retarde les sous-titres intégrés à un MP4. |
| **Rename episodes** | Donne aux épisodes des noms réguliers : `Série - S01E01.mp4`. |
| **Clean file names** | Devine le vrai nom : `Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt` devient `Adults (2025) - S01E01 en.srt`. |

![Page Clean file names](docs/images/noms.png)

> **Attention, les fichiers d'origine sont supprimés.** Quand l'ajout de sous-titres réussit, la vidéo et les SRT d'origine sont supprimés définitivement. En cas d'échec ou d'annulation, ils sont conservés. Subly demande toujours confirmation avant.

- **Films ou épisodes :** un fichier avec `S01E01` dans son nom n'apparaît que dans TV Show subtitles, tous les autres que dans Movies subtitles.
- **Formats :** MP4, MKV, AVI, MOV, WMV, WebM et d'autres. Le résultat est toujours un MP4, converti seulement si nécessaire. Les sous-titres déjà intégrés à la vidéo d'origine ne sont pas repris.
- **Plein écran :** touche `F11`.
- **Vie privée :** aucun journal n'est écrit sur le disque, seuls les réglages sont enregistrés.

## Pour les développeurs

Compiler, tester, comprendre le code et publier une version : [docs/DEVELOPPEMENT.md](docs/DEVELOPPEMENT.md).

Les licences des composants inclus (FFmpeg, Qt, Python, icônes) sont dans [THIRD-PARTY.txt](packaging/THIRD-PARTY.txt).

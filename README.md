# PetitesVoitures

Jeu de voitures radiocommandées pour le LAN. Unreal Engine 5.8, C++.

| Dossier | Contenu |
|---|---|
| `Source/PetitesVoitures/Vehicle` | Modèle de véhicule (fonction pure), simulation sur le thread physique, pawn, personnalisation |
| `Source/PetitesVoitures/Circuit` | Construction d'un circuit depuis sa fiche, objets destructibles |
| `Source/PetitesVoitures/Race` | Course, règles des modes, objets à ramasser, bots, films |
| `Source/PetitesVoitures/Game` | Modes de jeu Unreal, joueur, caméras de réalisation |
| `Source/PetitesVoitures/Net` | Découverte LAN, diffusion, sonde de mesure réseau |
| `Source/PetitesVoitures/UI` | Menus et affichage de course (Slate) |
| `Tools/circuits`, `Tools/cars` | Fiches JSON et maillages des circuits et des voitures |
| `Tools/assets` | Téléchargement ou génération des objets, matériaux et sons, puis import |
| `Scripts` | Compilation, production, essais, paquet |

`Content/Circuits` et `Content/Cars` sont écrits par `Tools/circuits/build.py` et `Tools/cars/cars.py` : modifier les scripts, pas les JSON.

## Installer

```powershell
.\Scripts\setup-fsr.ps1        # module AMD FSR
.\Scripts\setup-assets.ps1     # ComfyUI et ses modèles, pour générer
.\Scripts\generate-assets.ps1  # télécharge et génère ce qui manque (plusieurs heures, reprenable)
.\Scripts\build.ps1
.\Scripts\import-assets.ps1    # prépare dans Blender puis importe dans /Game
```

## Jouer

```powershell
.\Scripts\play.ps1             # le menu ; -Circuit apartment héberge aussitôt, -Join rejoint depuis un autre PC
.\Scripts\broadcast.ps1        # donne l'adresse web où regarder la course (-Game : avec l'exécutable du paquet)
.\Scripts\package.ps1          # jeu autonome, sans les circuits privés (-Private pour les garder)
```

- **Serveur du paquet** : `Serveur.cmd [circuits][?Bots=5?Laps=3]`, sans image ni joueur local ; attend un pilote, enchaîne les circuits (tous par défaut).
- **Serveur dédié de l'éditeur** : `UnrealEditor-Cmd.exe PetitesVoitures.uproject /Engine/Maps/Entry -server`.
- **Serveur dédié autonome** (`package.ps1 -Server`) : exige un moteur compilé depuis les sources, celui du launcher ne le permet pas.
- **Options de partie** : `?Circuit=apartment?Mode=0?Laps=3?Bots=5` (`Mode` : rang dans `EPVMode`).
- **Rejoindre à la main** : `pv.Lan.Find` puis `pv.Lan.Join 0`, ou `open <ip>` dans la console.

## Essayer

```powershell
.\Scripts\unit-test.ps1
.\Scripts\net-test.ps1 -Clients 4 -LagMs 50 -LossPct 2  # serveur dédié et clients automatiques, lignes PVNET
.\Scripts\bot-test.ps1 -Circuits '*'                    # les bots bouclent-ils chaque circuit ?
.\Scripts\render.ps1 -Circuit apartment                 # planche d'images dans Saved\tour.jpg
```

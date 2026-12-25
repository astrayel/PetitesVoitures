# PetitesVoitures

Jeu de voitures radiocommandées pour le LAN. Unreal Engine 5.8, C++.

| Dossier | Contenu |
|---|---|
| `Source/PetitesVoitures/Vehicle` | Modèle de véhicule (fonction pure), simulation sur le thread physique, pawn |
| `Source/PetitesVoitures/Net` | Découverte LAN, sonde de mesure réseau |
| `Source/PetitesVoitures/Game` | Mode de jeu et arène du prototype |
| `Scripts` | Compilation et essais |

## Compiler et essayer

```powershell
.\Scripts\build.ps1
.\Scripts\play.ps1          # héberge et conduit ; -Join sur un autre PC pour rejoindre
.\Scripts\net-test.ps1 -Clients 4 -LagMs 50 -LossPct 2
```

`net-test.ps1` lance un serveur dédié et des clients automatiques, puis affiche les lignes `PVNET` de chaque journal.

- **Serveur dédié sans build source** : `UnrealEditor-Cmd.exe PetitesVoitures.uproject /Engine/Maps/Entry -server`.
- **Serveur dédié autonome** (cible `PetitesVoituresServer`) : exige un moteur compilé depuis les sources, le moteur du launcher ne le permet pas.
- **Rejoindre** : `pv.Lan.Find` puis `pv.Lan.Join 0`, ou `open <ip>` dans la console.
- **Commandes** : flèches ou manette, espace pour le frein à main, R pour se retourner.

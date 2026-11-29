# Prédire le prochain Grand Prix

Dans Box Box, ouvrez **Prédictions** et cliquez sur **Actualiser le prochain GP**. Le Grand Prix se sélectionne automatiquement. L’API ML se lance avec `python -m uvicorn api.ml_main:app --host 127.0.0.1 --port 8001`.

La même mise à jour est disponible depuis la racine du projet.

```powershell
python src/models/refresh_upcoming_race.py
```

Après une mise à jour via le terminal, rechargez Box Box et sélectionnez le Grand Prix.

Le script choisit le prochain GP avec un horaire publié. Il importe les résultats manquants depuis Jolpica, récupère la grille publiée auprès d’OpenF1 et exécute les scripts de features dans un dossier temporaire. L’API lit `data/processed/upcoming_race_features.csv` et le sélecteur lit `frontend/upcoming_race.json`. Si la grille complète est indisponible, la course affiche **En attente de la grille**. Les modèles sauvegardés sont réutilisés.

Les grilles et les features déjà enregistrées restent disponibles dans le sélecteur après l’actualisation du prochain GP. Ces données restent locales à chaque copie du projet.

## Pour expliquer le code en présentation

1. `upcoming_race_data.py` lit les API. **Jolpica** fournit le calendrier et les résultats historiques. **OpenF1** fournit les positions de départ. Ce fichier relie aussi les pilotes et les écuries aux identifiants du projet.
2. `refresh_upcoming_race.py`, fonction `refresh()`, enchaîne les étapes. Elle prépare les lignes avant course et réutilise les scripts de features du projet. Elle écrit le CSV pour les modèles et le JSON pour le site.
3. Quand on clique sur **Afficher la prédiction**, `prediction_service.py` lit les features du GP sélectionné et transmet ces données au modèle choisi. La position finale de ce GP n'entre jamais dans ce calcul.

Si l'enseignant demande où commencer dans le code, ouvrez `refresh()`. Le bouton **Actualiser le prochain GP** et la commande PowerShell lancent cette même fonction.

## Disponibilité et test

Une dernière pénalité, un forfait ou un départ des stands peut être absent du flux publié. Relancez le script si une grille corrigée paraît. Lorsqu’un abandon récent est seulement renseigné comme `Retired`, le taux mécanique de l’écurie reste manquant pour cette fenêtre. Les modèles appliquent leur traitement habituel des valeurs manquantes.

Si OpenF1 restreint l’accès, le bouton signale l’indisponibilité de la source et utilise la dernière grille enregistrée pour le même GP, si elle existe.

Pour vérifier une manche précise, passez l’année et le numéro de manche, par exemple `python src/models/refresh_upcoming_race.py --race 2026 22` pour le Qatar. Ce test remplace la prévision affichée par celle de la manche choisie.

[Calendrier et résultats Jolpica](https://github.com/jolpica/jolpica-f1/blob/main/docs/README.md) · [Grille OpenF1](https://openf1.org/docs/#starting-grid)

Les causes d’abandon vérifiées pour le rattrapage de 2026 proviennent des comptes rendus de [Malaisie](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-bahrain-2026.4kwHL7ygJLqVlSMHhAj6ce), [Singapour](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-singapore-2026.3lLHolVW3aIRAl7Ohxlxf6), [Austin](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-the-united-states-2026.4FopoItrER6KX395f6ZENu), [Mexico](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-mexico-city-2026.5jvq4rkRMEYHkdIE7IXwxK), [São Paulo](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-at-the-2026-sao-paulo-grand-prix.6WRrgNQ7FDoFnwzxR9Vjw7) et [Las Vegas](https://www.formula1.com/en/latest/article/what-the-teams-said-race-day-in-las-vegas-2026.2UjFcltnN1WABnZawPqeyP).

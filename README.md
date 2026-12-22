# Météo

Appli Android météo épurée. Pour chaque lieu, elle utilise le modèle le plus fin disponible (AROME en France, ICON-CH en Suisse, UKV au Royaume-Uni, HRRR aux États-Unis…), puis l'IFS du centre européen au-delà de sa portée.

- Choix des modèles : `app/src/main/assets/models.js`
- Interface : `app/src/main/assets/index.html`
- Pluie au quart d’heure, radar (Rain Viewer), qualité de l’air (CAMS), villes favorites
- L'APK est compilé par GitHub Actions et publié dans *Releases*.

Données : [Open-Meteo](https://open-meteo.com) (CC BY 4.0, usage non commercial) et les services météo nationaux.

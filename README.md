# Météo

Appli Android météo épurée. Pour chaque lieu, elle utilise le modèle le plus fin disponible (AROME en France, ICON-CH en Suisse, UKV au Royaume-Uni, HRRR aux États-Unis…), puis l'IFS du centre européen au-delà de sa portée.

- Choix des modèles : `app/src/main/assets/models.js`
- Interface : `app/src/main/assets/index.html`
- Pluie au quart d’heure, radar passé (Rain Viewer), prolongé d’1 h, puis modèles sur 12 h, dans le monde entier, qualité de l’air (CAMS), villes favorites
- L'APK est compilé par GitHub Actions et publié dans *Releases*.

Données : [Open-Meteo](https://open-meteo.com) (CC BY 4.0, usage non commercial) et les services météo nationaux.

Carte : [OpenFreeMap](https://openfreemap.org), © OpenMapTiles, © OpenStreetMap. Bibliothèques : MapLibre GL JS (BSD-3) et `@openmeteo/weather-map-layer` (GPL-2.0, dans `assets/lib/om`).

En France, avec une clé personnelle gratuite du [portail API de Météo-France](https://portail-api.meteofrance.fr) saisie dans l'appli : radar à 500 m et prévision de pluie PIAF sur 3 h (`app/src/main/assets/mf.js`, lecture HDF5 par jsfive). Aucune clé n'est stockée dans ce dépôt.

Qualité de l'air : estimation CAMS partout, et en France mesures horaires des stations de fond ([LCSQA, Geod'air](https://www.data.gouv.fr/datasets/5b98b648634f415309d52a50), Licence Ouverte), lues par morceaux (`app/src/main/assets/air.js`).

Phrase de pluie : elle part de ce que voit le radar sur place et à moins de 15 km (`look` dans `radar-core.js`), puis suit la prévision.

Pluie sur 15 jours : prévision habituelle pendant 6 jours, puis moyenne des 51 scénarios de l'ECMWF (API ensemble d'Open-Meteo), avec la fourchette de 8 scénarios sur 10.

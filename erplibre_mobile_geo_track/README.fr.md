

# Traces GPS dans ERPLibre Mobile

Place les traces GPS de `geo_track` dans l'application ERPLibre Mobile
d'`erplibre_mobile_pairing`. Installé automatiquement avec
`erplibre_mobile_pairing` et `geo_track`. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i erplibre_mobile_geo_track` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

- Menu **Traces GPS** de l'application : l'action **Traces GPS** de
  `geo_track`, carte en premier, puis liste et formulaire. Sa vue de
  recherche filtre sur **Mes traces** et sur la date de début, et regroupe
  par utilisateur ou par jour.
- Deux chiffres au tableau de bord, calculés à chaque lecture avec les
  droits du lecteur : **Traces aujourd'hui**, les traces dont `started_at`
  suit le minuit d'aujourd'hui dans le fuseau horaire de l'utilisateur (UTC
  s'il n'en a pas), et **Km aujourd'hui**, la somme de leur `distance_m` en
  km. Chaque chiffre est un bouton qui ouvre ces traces, carte en premier.
- **Qui voit quelles traces** : les règles de `geo_track`. Un utilisateur
  voit et compte les traces qu'il a enregistrées, un administrateur toutes
  les traces ; avec `project_task_geo` ou `crm_lead_geo`, un gestionnaire
  de projet ou des ventes aussi les traces des tâches ou des opportunités
  qu'il peut lire.
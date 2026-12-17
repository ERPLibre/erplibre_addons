

# Traces GPS dans ERPLibre Mobile

Place les traces GPS de `geo_track` dans l'application ERPLibre Mobile
d'`erplibre_mobile_pairing`. Installé automatiquement avec
`erplibre_mobile_pairing` et `geo_track`. Sur une base où les deux sont
déjà installés, l'installer une fois (`-i erplibre_mobile_geo_track` ou
Applications) : Odoo n'installe un module automatique qu'en même temps que
l'une de ses dépendances, jamais lors d'une mise à jour (`-u`).

- Menu **Traces GPS** de l'application : l'action **Traces GPS** de
  `geo_track`, carte en premier, puis liste et formulaire. Elle s'ouvre
  sur **Mes traces**, un filtre à retirer ou à élargir par **Toutes les
  traces** ; la vue de recherche filtre aussi sur la date de début, et
  regroupe par utilisateur ou par jour.
- Deux chiffres au tableau de bord, calculés à chaque lecture, tous deux
  sur les propres traces du lecteur (`create_uid`) : **Mes traces
  aujourd'hui**, les traces dont `started_at` suit le minuit d'aujourd'hui
  dans le fuseau horaire de l'utilisateur (UTC s'il n'en a pas), et **Mes
  km aujourd'hui**, la somme de leur `distance_m` en km. Chaque chiffre est
  un bouton qui ouvre ces traces, carte en premier.
- **Qui voit quelles traces** : le groupe **Traces GPS / Utilisateur** de
  `geo_track`. Le menu et les deux chiffres n'existent que pour ses
  membres ; le menu montre toutes les traces, les chiffres ne comptent que
  celles du lecteur.
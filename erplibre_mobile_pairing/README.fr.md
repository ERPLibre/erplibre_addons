

# Appairage mobile ERPLibre

Appaire l’application mobile ERPLibre à un utilisateur Odoo, une fiche
d’appareil et une clé d’API à durée limitée par téléphone ; `readme/` décrit
l’appairage, ses réglages et son usage. Le module est aussi l’application
**ERPLibre Mobile** d’Odoo : une entrée du menu principal, avec l’icône de
l’application du téléphone, qui regroupe ce que le serveur sait des
téléphones.

## Menus

- **Tableau de bord**, la page sur laquelle s’ouvre l’application.
- **Appareils jumelés** : les appareils que l’utilisateur peut lire,
  filtrés sur les actifs ; la même liste que Paramètres › Utilisateurs et
  sociétés › Appareils mobiles, qui reste comme raccourci de
  l’administrateur.
- **Configuration › Paramètres**, administrateurs seulement : le bloc
  ERPLibre Mobile des paramètres généraux.

Les modules qui étendent l’application ajoutent leurs sous-menus entre
Appareils jumelés et Configuration.

## Tableau de bord

Un enregistrement que tous les utilisateurs ouvrent ; ses chiffres sont
calculés à chaque affichage, avec les droits du lecteur.

- **Téléphones actifs**, **Appairages en attente**, **Révoqués depuis
  7 jours** : les appareils par état, le dernier selon la date de
  révocation. Chaque chiffre est un bouton qui ouvre les appareils qu’il
  compte.
- **Dernière synchro** : la `last_activity` la plus récente des appareils,
  que le téléphone met à jour à chaque synchronisation.
- **Dernière synchro par utilisateur** : pour chaque utilisateur, le
  téléphone actif synchronisé en dernier, avec la version de son
  application.
- **Refus d’appairage (24 h)**, administrateurs seulement : les requêtes en
  échec sur les routes d’appairage au cours des dernières 24 heures, telles
  que les compte leur limitation.

Le serveur n’enregistre aucune erreur de synchronisation : aucun chiffre
n’en montre.

## Droits d’accès

Tout utilisateur interne (`base.group_user`) ouvre l’application et lit ses
propres appareils ; un administrateur (`base.group_system`) lit tous les
appareils, les refus d’appairage et le menu Configuration. Les utilisateurs
portail et publics ne voient pas l’application.
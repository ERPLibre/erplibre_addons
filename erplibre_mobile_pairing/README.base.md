<!---------------------------->
<!-- multilingual suffix: en, fr -->
<!-- no suffix: en -->
<!---------------------------->

<!-- [en] -->

# ERPLibre Mobile Pairing

Pairs the ERPLibre mobile application with an Odoo user, one device record
and one expiring API key per phone; `readme/` describes the pairing, its
settings and its use. The module is also the **ERPLibre Mobile**
application of Odoo: an entry of the main menu, with the phone app's icon,
that groups what the server knows of the phones.

## Menus

- **Dashboard**, the page the application opens on.
- **Paired devices**: the devices the user can read, filtered on the
  active ones; the same list as Settings › Users & Companies › Mobile devices, which
  stays as an administrator's shortcut.
- **Configuration › Settings**, administrators only: the ERPLibre Mobile
  block of the general settings.

The modules that extend the application add their own submenus between
Paired devices and Configuration.

## Dashboard

One record that every user opens; its figures are computed at each display,
with the reader's rights.

- **Active phones**, **Pending pairings**, **Revoked in the last 7 days**:
  devices by state, the last one by revocation date. Each figure is a
  button that opens the devices it counts.
- **Last sync**: the latest `last_activity` of the devices, which the phone
  sets at each synchronization.
- **Last sync per user**: for each user, the active phone that synchronized
  last, with its app version.
- **Pairing refusals (24 h)**, administrators only: failed requests on the
  pairing routes over the last 24 hours, as counted by their rate limit.

The server records no synchronization error: no figure shows one.

## Access rights

Every internal user (`base.group_user`) opens the application and reads
their own devices; an administrator (`base.group_system`) reads every
device, the pairing refusals and the Configuration menu. Portal and public
users do not see the application.

<!-- [fr] -->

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

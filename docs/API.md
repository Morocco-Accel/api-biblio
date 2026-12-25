# Documentation de l'API Biblio

Cette documentation décrit chaque point d'accès de l'API : son rôle, ce qu'il attend en entrée, ce qu'il renvoie, les erreurs possibles et la logique métier appliquée. Elle sert de référence pour ajouter, modifier ou supprimer une fonctionnalité.

**Noms bilingues.** Les livres (`titre`, `description`), les catégories (`nom`), les éditeurs (`nom`), les auteurs (`nom`, `prenom`) et les utilisateurs (`nom`, `prenom`) existent en français (`*_fr`, obligatoire pour les noms et titres) et en arabe (`*_ar`, facultatif, `null` si absent). Exemple : `titre_fr` et `titre_ar`. Les filtres de recherche (`titre`, `nom`, `prenom`, `categorie`, `auteur`) cherchent dans les deux langues.

La documentation interactive reste disponible sur le serveur lancé : `/docs` (Swagger UI), `/redoc`, et la spécification brute `/openapi.json`.

---

## Sommaire

1. [Principes généraux](#1-principes-généraux)
2. [Authentification et rôles](#2-authentification-et-rôles)
3. [Erreurs et codes HTTP](#3-erreurs-et-codes-http)
4. [Authentification et inscription](#4-authentification-et-inscription)
5. [Compte personnel](#5-compte-personnel)
6. [Administration des utilisateurs](#6-administration-des-utilisateurs)
7. [Catalogue : livres](#7-catalogue--livres)
8. [Catalogue : éditeurs, catégories, auteurs](#8-catalogue--éditeurs-catégories-auteurs)
9. [Exemplaires](#9-exemplaires)
10. [Favoris](#10-favoris)
11. [Emprunts](#11-emprunts)
12. [Amendes](#12-amendes)
13. [Réservations](#13-réservations)
14. [Paniers](#14-paniers)
15. [Commandes](#15-commandes)
16. [Statistiques](#16-statistiques)
17. [Règles métier transversales](#17-règles-métier-transversales)
18. [Guide : ajouter, modifier, supprimer](#18-guide--ajouter-modifier-supprimer)

---

## 1. Principes généraux

- **Format** : toutes les requêtes et réponses sont en JSON (`Content-Type: application/json`).
- **Identifiants** : entiers positifs (`id_livre`, `id_emprunt`, etc.).
- **Dates** : format `AAAA-MM-JJ` (exemple : `2026-12-09`).
- **Montants** : nombres décimaux avec au plus 2 décimales, sous forme de nombre ou de chaîne (exemple : `9.50`). Ils sont toujours positifs ou nuls.
- **Noms de champs** : en français, en minuscules, avec `_` (exemple : `date_retour_prevue`).
- **Corps partiels (PATCH)** : seuls les champs envoyés sont modifiés. Un champ marqué comme obligatoire ne peut pas être envoyé avec la valeur `null` (réponse `422`).
- **Mots de passe** : 8 à 72 octets (limite de bcrypt). Le hash n'est jamais renvoyé.
- **Listes** : les listes de livres et d'utilisateurs sont paginées (`page`, `taille`). Les autres listes renvoient l'ensemble des éléments visibles par l'appelant.

---

## 2. Authentification et rôles

### 2.1 Jetons

| Jeton | Durée | Usage |
|---|---|---|
| `access_token` | 15 minutes | Envoyé dans l'en-tête `Authorization: Bearer <access_token>` pour toutes les routes protégées. |
| `refresh_token` | 7 jours | Accepté uniquement par `POST /auth/refresh` et `POST /auth/logout`. |

- Chaque utilisation du `refresh_token` le **remplace** par un nouveau (rotation).
- Réutiliser un `refresh_token` déjà remplacé ou révoqué **révoque toutes les sessions** de l'utilisateur (protection contre le vol de jeton).
- Les `refresh_token` sont stockés sous forme de hash SHA-256 en base.

### 2.2 Rôles

| Rôle | Description | Espace de connexion |
|---|---|---|
| `adherent` | Lecteur. Consulte le catalogue, gère ses favoris, réservations, paniers et commandes, consulte ses emprunts et amendes. | `POST /auth/adherent/login` |
| `admin` | Gestionnaire. Gère le catalogue, les exemplaires, les emprunts, les amendes, les réservations et les commandes. Gère les adhérents. | `POST /auth/admin/login` |
| `super_admin` | Administrateur principal. Tout ce que fait un admin, plus la création d'admins et la modification des rôles. | `POST /auth/admin/login` |

Dans cette documentation, **Staff** désigne `admin` ou `super_admin`.

Un compte ne peut se connecter que par son espace : un adhérent qui saisit le bon mot de passe sur `/auth/admin/login` reçoit `403`, et inversement.

### 2.3 Première connexion (mot de passe temporaire)

Les comptes créés par un administrateur reçoivent un mot de passe temporaire et doivent le changer.

- Tant que le mot de passe n'est pas changé, **toutes les routes renvoient `403`** avec le message « Vous devez changer votre mot de passe avant de continuer ».
- Exceptions autorisées : `GET /compte/moi`, `PATCH /compte/moi`, `DELETE /compte/moi` et `POST /compte/changer-mot-de-passe`.
- Le flag est visible dans `doit_changer_mot_de_passe` de `GET /compte/moi`.

### 2.4 Niveaux d'accès utilisés dans ce document

| Libellé | Signification |
|---|---|
| **Public** | Aucun jeton requis. |
| **Connecté** | Jeton valide et compte actif, sans contrainte de mot de passe. |
| **Actif** | Connecté, et mot de passe déjà changé. |
| **Staff** | Actif et rôle `admin` ou `super_admin`. |
| **Super** | Actif et rôle `super_admin`. |
| **Propriétaire ou Staff** | Actif, et soit propriétaire de la ressource, soit Staff. Sinon la réponse est `404` (la ressource n'est pas révélée). |

---

## 3. Erreurs et codes HTTP

Toutes les erreurs ont la forme `{"detail": "..."}`. Les erreurs de validation de format (type ou longueur) renvoient une liste détaillée fournie par FastAPI.

| Code | Quand | Exemple |
|---|---|---|
| `400` | Mauvaise donnée de sécurité | Mot de passe actuel incorrect. |
| `401` | Jeton absent, invalide ou expiré | « Jeton invalide ou expiré » |
| `403` | Rôle insuffisant, compte désactivé, mot de passe à changer, action interdite | « Accès réservé aux administrateurs » |
| `404` | Ressource inexistante **ou non visible** pour l'appelant | « Emprunt introuvable » |
| `409` | Conflit avec l'état actuel (doublon, stock, ressource déjà utilisée, transition impossible) | « Un livre existe déjà avec cet ISBN » |
| `422` | Donnée invalide : format, ou référence qui n'existe pas, ou règle métier (dates, prix manquant) | « Éditeur introuvable » |

Les `204 No Content` sont renvoyés sans corps lors d'une suppression réussie.

---

## 4. Authentification et inscription

### POST `/auth/adherent/login`
- **Accès** : Public
- **Rôle** : connexion d'un adhérent.
- **Entrée** (`LoginRequest`) :
  - `email` (texte, format email, obligatoire)
  - `password` (texte, 1 à 72 caractères, obligatoire)
- **Sortie** (`TokenResponse`) : `access_token`, `refresh_token`.
- **Erreurs** : `401` identifiants incorrects (même message pour un email inconnu et un mauvais mot de passe) ; `403` compte désactivé ; `403` le compte n'est pas un adhérent.
- **Logique** : vérifie l'email (normalisé en minuscules), le mot de passe, puis que le compte est actif, puis que le rôle est autorisé. Émet une nouvelle paire de jetons.

### POST `/auth/admin/login`
- **Accès** : Public
- **Rôle** : connexion d'un `admin` ou `super_admin`.
- **Entrée et sortie** : identiques à `/auth/adherent/login`.
- **Erreurs** : identiques, avec `403` si le compte est un adhérent.

### POST `/auth/refresh`
- **Accès** : Public (le jeton sert d'authentification)
- **Entrée** : `{"refresh_token": "..."}`
- **Sortie** : nouvelle paire `access_token` / `refresh_token`.
- **Erreurs** : `401` « Session invalide ou expirée, reconnectez-vous ».
- **Logique** : vérifie le jeton (type, signature, expiration, hash en base). Marque l'ancien comme révoqué. Si un jeton déjà révoqué est présenté, toutes les sessions de l'utilisateur sont révoquées.

### POST `/auth/logout`
- **Accès** : Public
- **Entrée** : `{"refresh_token": "..."}`
- **Sortie** : `204`, sans corps.
- **Logique** : révoque le `refresh_token`. Un jeton inconnu ou déjà révoqué est ignoré sans erreur.

### POST `/auth/inscription/adherent`
- **Accès** : Public
- **But** : création d'un compte adhérent par la personne elle-même.
- **Entrée** (`UtilisateurCreate`) :
  - `nom` (1 à 100 caractères, obligatoire)
  - `prenom` (1 à 100 caractères, obligatoire)
  - `email` (format email, 255 max, obligatoire, unique)
  - `mot_de_passe` (8 à 72 octets, obligatoire)
  - `telephone` (20 max, optionnel)
  - `pic_profile` (URL ou chemin, 500 max, optionnel)
- **Sortie** (`UtilisateurRead`) : `201`.
- **Erreurs** : `409` email déjà utilisé ; `422` format invalide.
- **Logique** : crée un adhérent avec le mot de passe choisi. Pas de changement de mot de passe exigé.

### POST `/auth/inscription/admin`
- **Accès** : Super
- **But** : créer un compte `admin` avec un mot de passe temporaire.
- **Entrée** (`CompteTemporaireCreate`) : `nom`, `prenom`, `email` (obligatoires), `telephone`, `pic_profile` (optionnels). Le rôle n'est jamais pris dans le corps.
- **Sortie** (`TemporaryAccountRead`) : `utilisateur` (`UtilisateurRead`) et `mot_de_passe_temporaire`. **Le mot de passe n'est affiché qu'une seule fois.**
- **Erreurs** : `403` si l'appelant n'est pas `super_admin` ; `409` email déjà utilisé.
- **Logique** : génère un mot de passe aléatoire de 16 caractères, crée le compte avec `doit_changer_mot_de_passe = true`.

---

## 5. Compte personnel

### GET `/compte/moi`
- **Accès** : Connecté
- **Sortie** (`UtilisateurRead`) : `id_utilisateur`, `nom`, `prenom`, `email`, `role`, `pic_profile`, `telephone`, `date_inscription`, `actif`, `doit_changer_mot_de_passe`.
- **Logique** : renvoie le compte du jeton. Ne renvoie jamais le hash du mot de passe.

### PATCH `/compte/moi`
- **Accès** : Connecté
- **But** : modifier son propre profil.
- **Entrée** (`UtilisateurUpdate`, tous champs optionnels) : `nom` et `prenom` (non vides si envoyés), `telephone` (20 max), `pic_profile` (500 max).
- **Sortie** : `UtilisateurRead` mis à jour.
- **Erreurs** : `422` si `nom` ou `prenom` est envoyé à `null`.
- **Logique** : seuls les champs envoyés sont modifiés. L'email, le rôle, le statut et le mot de passe ne se modifient pas ici.

### DELETE `/compte/moi`
- **Accès** : Connecté
- **But** : supprimer son propre compte.
- **Sortie** : `204`.
- **Erreurs** : `403` pour le `super_admin` (il ne peut pas supprimer son propre compte) ; `409` si le compte a un historique.
- **Logique** : refusé s'il existe des emprunts, réservations, paniers ou commandes liés au compte (pour garder l'historique). Sinon, le compte et ses favoris, ses sessions (jetons de rafraîchissement) sont supprimés.

### POST `/compte/changer-mot-de-passe`
- **Accès** : Connecté
- **Entrée** (`PasswordChange`) :
  - `current_password` (1 à 72 caractères, obligatoire)
  - `new_password` (8 à 72 octets, obligatoire)
- **Sortie** : `UtilisateurRead` (avec `doit_changer_mot_de_passe = false`).
- **Erreurs** : `400` mot de passe actuel incorrect ; `422` nouveau mot de passe trop court ou trop long.
- **Logique** : vérifie l'ancien mot de passe, enregistre le nouveau hash, lève le flag de première connexion.

---

## 6. Administration des utilisateurs

Ces routes sont réservées au **Staff**. Un `admin` ne voit que les adhérents. Un `super_admin` voit les admins et les adhérents. Un compte hors de sa portée est traité comme **inexistant** (`404`).

### POST `/admin/utilisateurs`
- **Accès** : Staff
- **But** : créer un adhérent avec un mot de passe temporaire.
- **Entrée** : `CompteTemporaireCreate` (`nom`, `prenom`, `email` obligatoires ; `telephone`, `pic_profile` optionnels).
- **Sortie** : `201`, `TemporaryAccountRead` (le mot de passe temporaire n'est renvoyé qu'ici).
- **Erreurs** : `409` email déjà utilisé.

### GET `/admin/utilisateurs`
- **Accès** : Staff
- **Paramètres de requête** (tous optionnels) :
  - `nom`, `prenom`, `email`, `telephone` : recherche partielle, insensible à la casse.
  - `status` : `actif` ou `inactif`.
  - `role` : limité aux rôles visibles par l'appelant.
  - `page` (défaut 1), `taille` (défaut 10, maximum 100).
- **Sortie** (`UtilisateurPage`) : `items`, `total`, `page`, `taille`, `pages`.

### GET `/admin/utilisateurs/{id_utilisateur}`
- **Accès** : Staff
- **Sortie** : `UtilisateurRead`.
- **Erreurs** : `404` si inexistant ou hors de portée.

### PATCH `/admin/utilisateurs/{id_utilisateur}`
- **Accès** : Staff
- **Entrée** (`UtilisateurAdminUpdate`, tous optionnels) : `nom`, `prenom`, `telephone`, `pic_profile`, `role`, `actif`.
- **Sortie** : `UtilisateurRead`.
- **Erreurs** :
  - `403` « Seul le super administrateur peut changer le rôle d'un compte » (un `admin` tente de changer un rôle).
  - `403` « Le rôle super administrateur ne peut pas être attribué ».
  - `403` « Vous ne pouvez pas modifier votre propre rôle ou statut ».
  - `404` compte hors de portée.
  - `422` `role` ou `actif` envoyé à `null`.
- **Logique** : seuls les champs envoyés changent. Le rôle ne peut être changé que par un `super_admin`, et jamais en `super_admin`. Désactiver un compte (`actif: false`) empêche sa connexion.

### DELETE `/admin/utilisateurs/{id_utilisateur}`
- **Accès** : Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` le compte a un historique (emprunts, réservations, paniers ou commandes).
- **Logique** : suppression réservée aux comptes sans historique. Les favoris et sessions partent avec le compte.

---

## 7. Catalogue : livres

Les lectures sont publiques. Les écritures sont réservées au Staff, car elles sont séparées dans le code (voir le [guide](#17-guide--ajouter-modifier-supprimer)).

### GET `/catalogue/livres`
- **Accès** : Public
- **Paramètres de requête** (tous optionnels, combinés en ET) :
  - `prix_min`, `prix_max` : bornes sur `prix_vente`. `prix_min` ne peut pas être supérieur à `prix_max` (`422`).
  - `categorie` : nom de catégorie, recherche partielle.
  - `auteur` : nom ou prénom d'auteur, recherche partielle. Un livre est renvoyé une seule fois même s'il a plusieurs auteurs correspondants.
  - `titre` : recherche partielle, dans le titre français et arabe.
  - `isbn` : correspondance exacte. Les tirets et espaces sont ignorés.
  - `page` (défaut 1), `taille` (défaut 12, maximum 100).
- **Sortie** (`LivrePage`) : `items` (liste de `LivreRead`), `total`, `page`, `taille`, `pages`.

### GET `/catalogue/livres/{id_livre}`
- **Accès** : Public
- **Sortie** (`LivreRead`) : `id_livre`, `isbn`, `titre_fr`, `titre_ar`, `description_fr`, `description_ar`, `quantite_totale`, `annee_publication`, `prix_vente`, `stock_vente`, `editeur` (nom, pays), `categorie` (nom), `auteurs` (nom, prénom, nationalité).
- **Erreurs** : `404` livre introuvable.

### POST `/catalogue/livres`
- **Accès** : Staff
- **Entrée** (`LivreCreate`) :
  - `isbn` (10 ou 13 chiffres, obligatoire, unique)
  - `titre_fr` (1 à 255, obligatoire) ; `titre_ar` (facultatif)
  - `description` (texte libre, optionnel)
  - `quantite_totale` (entier ≥ 0, défaut 1) : nombre d'exemplaires physiques prévus.
  - `annee_publication` (0 à 9999, optionnel)
  - `prix_vente` (≥ 0, optionnel) : sans prix, le livre ne peut pas être vendu.
  - `stock_vente` (entier ≥ 0, défaut 0) : stock vendable.
  - `id_editeur`, `id_categorie` (optionnels, doivent exister).
  - `auteur_ids` (liste d'identifiants d'auteurs, défaut `[]`, tous doivent exister).
- **Sortie** : `201`, `LivreRead`.
- **Erreurs** : `409` ISBN déjà utilisé ; `422` éditeur, catégorie ou auteur introuvable.

### PATCH `/catalogue/livres/{id_livre}`
- **Accès** : Staff
- **Entrée** (`LivreUpdate`, tous optionnels) : `titre_fr` (non vide), `titre_ar`, `description_fr`, `description_ar`, `quantite_totale`, `annee_publication`, `prix_vente`, `stock_vente`, `id_editeur`, `id_categorie`, `auteur_ids`.
- **Sortie** : `LivreRead`.
- **Erreurs** : `404` ; `422` `titre_fr`, `quantite_totale` ou `stock_vente` envoyé à `null`, ou référence introuvable.
- **Logique** : `auteur_ids` **remplace** la liste complète des auteurs (liste vide = aucun auteur). `prix_vente: null` retire le prix. L'ISBN ne se modifie pas.

### DELETE `/catalogue/livres/{id_livre}`
- **Accès** : Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` le livre a un historique : emprunt sur l'un de ses exemplaires, réservation, ligne de panier ou ligne de commande.
- **Logique** : supprime aussi ses exemplaires, ses favoris et ses liaisons avec les auteurs.

---

## 8. Catalogue : éditeurs, catégories, auteurs

Ces trois ressources suivent le même modèle :

| Méthode | Route | Accès | Sortie | Erreurs |
|---|---|---|---|---|
| GET | `/editeurs` | Actif | Liste | — |
| GET | `/editeurs/{id}` | Actif | Une ressource | `404` |
| POST | `/editeurs` | Staff | `201` | `422` |
| PATCH | `/editeurs/{id}` | Staff | Ressource modifiée | `404`, `422` |
| DELETE | `/editeurs/{id}` | Staff | `204` | `404`, `409` |

Les mêmes routes existent pour `/categories/{id_categorie}` et `/auteurs/{id_auteur}`.

### Éditeurs
- **Entrée** (`EditeurCreate`) : `nom` (1 à 150, obligatoire), `pays` (80 max, optionnel).
- **Sortie** (`EditeurRead`) : `id_editeur`, `nom`, `pays`.
- **Suppression** : refusée (`409`) si au moins un livre utilise l'éditeur.

### Catégories
- **Entrée** (`CategorieCreate`) : `nom` (1 à 100, obligatoire).
- **Sortie** (`CategorieRead`) : `id_categorie`, `nom`.
- **Unicité** : le nom est unique sans tenir compte de la casse. Un doublon renvoie `409` à la création comme à la modification.
- **Suppression** : refusée (`409`) si des livres utilisent la catégorie.

### Auteurs
- **Entrée** (`AuteurCreate`) : `nom` (obligatoire), `prenom`, `nationalite` (optionnels).
- **Sortie** (`AuteurRead`) : `id_auteur`, `nom`, `prenom`, `nationalite`.
- **Suppression** : autorisée. Les liaisons avec les livres sont retirées.

---

## 9. Exemplaires

Un exemplaire est une copie physique d'un livre, identifiée par un code-barres. Les exemplaires servent aux emprunts.

### GET `/exemplaires`
- **Accès** : Actif
- **Paramètre** : `id_livre` (optionnel) pour ne lister que les exemplaires d'un livre.
- **Sortie** : liste d'`ExemplaireRead`.

### GET `/exemplaires/{id_exemplaire}`
- **Accès** : Actif
- **Sortie** : `ExemplaireRead` : `id_exemplaire`, `code_barre`, `etat`, `statut`, `id_livre`.
- **Erreurs** : `404`.

### POST `/exemplaires`
- **Accès** : Staff
- **Entrée** (`ExemplaireCreate`) :
  - `code_barre` (1 à 30, obligatoire, unique)
  - `id_livre` (obligatoire, doit exister)
  - `etat` : `neuf`, `bon`, `use`, `abime` (défaut `bon`)
  - `statut` : `disponible`, `emprunte`, `reserve`, `perdu` (défaut `disponible`)
- **Sortie** : `201`, `ExemplaireRead`.
- **Erreurs** : `409` code-barres déjà utilisé ; `422` livre introuvable.

### PATCH `/exemplaires/{id_exemplaire}`
- **Accès** : Staff
- **Entrée** (`ExemplaireUpdate`) : `code_barre`, `etat`, `statut` (optionnels, non nuls si envoyés). Le livre d'un exemplaire ne peut pas changer.
- **Erreurs** : `404` ; `409` code-barres déjà pris par un autre exemplaire ; `422` valeur `null`.

### DELETE `/exemplaires/{id_exemplaire}`
- **Accès** : Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` l'exemplaire a déjà été emprunté (même une fois).

---

## 10. Favoris

Chaque adhérent a sa propre liste de livres favoris. Un compte ne voit et ne modifie que la sienne.

### GET `/favoris`
- **Accès** : Actif
- **Sortie** : liste de `FavoriRead` : `date_ajout`, `livre` (`LivreRead` complet). Le plus récemment ajouté est en premier.

### POST `/favoris`
- **Accès** : Actif
- **Entrée** (`FavoriCreate`) : `id_livre` (entier ≥ 1, obligatoire).
- **Sortie** : `201`, `FavoriRead`.
- **Erreurs** : `404` livre introuvable ; `409` déjà dans les favoris.

### DELETE `/favoris/{id_livre}`
- **Accès** : Actif
- **Sortie** : `204`.
- **Erreurs** : `404` le livre n'est pas dans les favoris.
- **Logique** : l'identifiant utilisé est celui du **livre**, pas celui du favori.

---

## 11. Emprunts

Un emprunt relie un adhérent à un exemplaire pour une durée limitée. Seul le Staff crée, modifie et clôture les emprunts. Un adhérent consulte les siens.

### GET `/emprunts`
- **Accès** : Actif
- **Paramètre** : `id_utilisateur` (Staff seulement) pour filtrer par compte. Un adhérent ne voit que ses emprunts, quelle que soit la valeur envoyée.
- **Sortie** : liste d'`EmpruntRead` : `id_emprunt`, `id_utilisateur`, `id_exemplaire`, `date_emprunt`, `date_retour_prevue`, `date_retour_effective`, `amendes` (liste d'`AmendeRead`).

### GET `/emprunts/{id_emprunt}`
- **Accès** : Propriétaire ou Staff
- **Erreurs** : `404`.

### POST `/emprunts`
- **Accès** : Staff
- **Entrée** (`EmpruntCreate`) :
  - `id_utilisateur` (obligatoire)
  - `id_exemplaire` (obligatoire)
  - `date_emprunt` (optionnelle, défaut : aujourd'hui)
  - `date_retour_prevue` (obligatoire, ≥ `date_emprunt`)
- **Sortie** : `201`, `EmpruntRead`.
- **Erreurs** :
  - `422` compte introuvable ou désactivé ;
  - `422` exemplaire introuvable ;
  - `422` date de retour antérieure à la date d'emprunt ;
  - `409` exemplaire non disponible (`statut` différent de `disponible`, ou déjà prêté).
- **Logique** : l'exemplaire passe à `emprunte`. Un second emprunt actif du même exemplaire est impossible, y compris en cas de requêtes simultanées (contrainte d'unicité en base).

### PATCH `/emprunts/{id_emprunt}`
- **Accès** : Staff
- **Entrée** (`EmpruntUpdate`) : `date_retour_prevue` seulement (obligatoire si envoyé, non nul).
- **Erreurs** : `409` emprunt déjà clôturé ; `422` date antérieure à la date d'emprunt.

### POST `/emprunts/{id_emprunt}/retour`
- **Accès** : Staff
- **Entrée** (`EmpruntReturn`) : `date_retour_effective` (obligatoire).
- **Sortie** : `EmpruntRead`.
- **Erreurs** : `409` emprunt déjà clôturé ; `422` date antérieure à la date d'emprunt.
- **Logique** : enregistre la date de retour. L'exemplaire repasse à `disponible` s'il était `emprunte`. Un retard n'entraîne **pas** d'amende automatique : le Staff en crée une via `POST /amendes`.

### DELETE `/emprunts/{id_emprunt}`
- **Accès** : Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` l'emprunt a des amendes.
- **Logique** : si l'emprunt est encore ouvert, son exemplaire redevient `disponible`.

---

## 12. Amendes

Une amende est une somme due pour un emprunt (retard, dégradation, perte).

### GET `/amendes`
- **Accès** : Actif
- **Paramètres** (optionnels) : `id_utilisateur` (Staff seulement), `id_emprunt`, `payee` (`true` ou `false`).
- **Sortie** : liste d'`AmendeRead` : `id_amende`, `id_emprunt`, `montant`, `payee`.
- **Logique** : un adhérent ne voit que les amendes liées à ses emprunts.

### GET `/amendes/{id_amende}`
- **Accès** : Propriétaire (de l'emprunt) ou Staff
- **Erreurs** : `404`.

### POST `/amendes`
- **Accès** : Staff
- **Entrée** (`AmendeCreate`) : `id_emprunt` (obligatoire), `montant` (≥ 0, obligatoire).
- **Sortie** : `201`, `AmendeRead`.
- **Erreurs** : `422` emprunt introuvable.

### PATCH `/amendes/{id_amende}`
- **Accès** : Staff
- **Entrée** (`AmendeUpdate`) : `montant`, `payee` (optionnels, non nuls si envoyés).
- **Usage typique** : `{"payee": true}` pour marquer une amende comme payée.

### DELETE `/amendes/{id_amende}`
- **Accès** : Staff
- **Sortie** : `204`.

---

## 13. Réservations

Une réservation demande un livre qui n'est pas disponible tout de suite. Un adhérent réserve pour lui-même. Le Staff fait avancer le statut.

Statuts : `en_attente`, `prete`, `annulee`, `honoree`.

### GET `/reservations`
- **Accès** : Actif
- **Paramètre** : `id_utilisateur` (Staff seulement).
- **Sortie** : liste de `ReservationRead` : `id_reservation`, `id_utilisateur`, `id_livre`, `date_reservation`, `statut`.

### GET `/reservations/{id_reservation}`
- **Accès** : Propriétaire ou Staff
- **Erreurs** : `404`.

### POST `/reservations`
- **Accès** : Actif (la réservation est créée pour l'appelant)
- **Entrée** (`ReservationCreate`) : `id_livre` (entier ≥ 1).
- **Sortie** : `201`, `ReservationRead` (statut `en_attente`).
- **Erreurs** : `422` livre introuvable ; `409` une réservation `en_attente` ou `prete` existe déjà pour ce livre.

### PATCH `/reservations/{id_reservation}`
- **Accès** : Staff
- **Entrée** (`ReservationUpdate`) : `statut` (obligatoire si envoyé, non nul).
- **Erreurs** : `409` la réservation est déjà `honoree` (état final).

### DELETE `/reservations/{id_reservation}`
- **Accès** : Propriétaire ou Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` réservation honorée (ne peut pas être supprimée).
- **Usage** : un adhérent annule sa réservation par cette route.

---

## 14. Paniers

Un panier contient les livres qu'un adhérent veut acheter ou réserver. Un compte n'a **qu'un seul panier actif** à la fois. La validation transforme le panier en commande et en réservations.

Statuts : `actif`, `valide`, `abandonne`.

Types de ligne : `achat` (le livre est acheté) et `reservation` (le livre est réservé pour emprunt, un seul exemplaire).

### POST `/paniers`
- **Accès** : Actif
- **Entrée** : aucune.
- **Sortie** : `201`, `PanierRead` (vide).
- **Erreurs** : `409` un panier actif existe déjà.

### GET `/paniers/moi`
- **Accès** : Actif
- **Sortie** : `PanierRead` du panier actif.
- **Erreurs** : `404` aucun panier actif.

### GET `/paniers`
- **Accès** : Actif
- **Paramètre** : `id_utilisateur` (Staff seulement).
- **Sortie** : liste de `PanierRead`, du plus récent au plus ancien.

### GET `/paniers/{id_panier}`
- **Accès** : Propriétaire ou Staff
- **Sortie** : `PanierRead` : `id_panier`, `id_utilisateur`, `statut`, `date_creation`, `lignes` (liste de `LignePanierRead`, avec `id_ligne_panier`, `id_livre`, `type_action`, `quantite`, `livre`).

### DELETE `/paniers/{id_panier}`
- **Accès** : Propriétaire ou Staff
- **Sortie** : `204`.
- **Erreurs** : `409` un panier validé ne peut pas être supprimé (il reste comme trace).

### POST `/paniers/{id_panier}/valider`
- **Accès** : Propriétaire ou Staff
- **Entrée** : aucune.
- **Sortie** : `201`, `PanierValideRead` :
  - `panier` : le panier, désormais `valide` ;
  - `commande` : la commande créée pour les achats (ou `null` s'il n'y a que des réservations) ;
  - `reservations` : liste des réservations créées.
- **Erreurs** :
  - `409` panier non actif ;
  - `422` panier vide ;
  - `422` un livre n'a pas de prix de vente ;
  - `409` stock insuffisant pour un achat ;
  - `409` une réservation est déjà en cours pour un des livres.
- **Logique** : **toutes les vérifications passent avant toute écriture**. Si l'une échoue, le panier reste actif et rien n'est créé. Les achats deviennent une commande (prix copiés depuis les livres, stock décrémenté). Les réservations deviennent des réservations `en_attente`. Le panier passe à `valide`.

### POST `/paniers/{id_panier}/lignes`
- **Accès** : Propriétaire ou Staff
- **Entrée** (`LignePanierCreate`) :
  - `id_livre` (entier ≥ 1, obligatoire)
  - `type_action` : `achat` ou `reservation` (obligatoire)
  - `quantite` (≥ 1, défaut 1). Pour une `reservation`, la quantité doit être 1.
- **Sortie** : `201`, `LignePanierRead`.
- **Erreurs** : `409` panier non actif ; `409` le livre est déjà dans le panier ; `422` livre introuvable ; `422` réservation avec une quantité différente de 1.
- **Logique** : un livre n'apparaît qu'une fois par panier. Le stock n'est **pas** vérifié ici, seulement à la validation.

### PATCH `/paniers/{id_panier}/lignes/{id_ligne}`
- **Accès** : Propriétaire ou Staff
- **Entrée** (`LignePanierUpdate`) : `quantite` (≥ 1, obligatoire si envoyé).
- **Erreurs** : `404` ligne introuvable ; `409` panier non actif ; `422` réservation avec une quantité ≠ 1.

### DELETE `/paniers/{id_panier}/lignes/{id_ligne}`
- **Accès** : Propriétaire ou Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` panier non actif.

---

## 15. Commandes

Une commande regroupe des achats. Son montant est calculé à partir des prix des livres **au moment de la commande**. Le client ne peut jamais envoyer de prix.

Statuts : `en_attente`, `payee`, `expediee`, `livree`, `annulee`.

Transitions autorisées :

| Depuis | Vers |
|---|---|
| `en_attente` | `payee`, `annulee` |
| `payee` | `expediee`, `annulee` |
| `expediee` | `livree` |
| `livree`, `annulee` | aucune (états finaux) |

Un adhérent ne peut que **annuler** sa commande, et seulement quand elle est `en_attente`. Le Staff fait avancer les autres statuts.

### POST `/commandes`
- **Accès** : Actif (la commande est créée pour l'appelant)
- **Entrée** (`CommandeCreate`) : `lignes` (liste d'au moins une ligne). Chaque ligne : `id_livre` (≥ 1, obligatoire) et `quantite` (≥ 1, défaut 1). **Aucun prix n'est accepté** : un champ `prix_unitaire` envoyé est ignoré.
- **Sortie** : `201`, `CommandeRead` : `id_commande`, `id_utilisateur`, `date_commande`, `statut`, `montant_total`, `lignes` (avec `prix_unitaire` et `livre`).
- **Erreurs** :
  - `422` un livre apparaît deux fois ;
  - `422` livre introuvable ;
  - `422` livre sans prix de vente ;
  - `409` stock insuffisant.
- **Logique** : le prix est copié depuis le livre, le stock est décrémenté immédiatement, `montant_total` = somme de `prix_unitaire × quantite`.

### GET `/commandes`
- **Accès** : Actif
- **Paramètre** : `id_utilisateur` (Staff seulement).
- **Sortie** : liste de `CommandeRead`, de la plus récente à la plus ancienne.

### GET `/commandes/{id_commande}`
- **Accès** : Propriétaire ou Staff
- **Erreurs** : `404`.

### PATCH `/commandes/{id_commande}`
- **Accès** : Propriétaire ou Staff (avec les restrictions ci-dessus)
- **Entrée** (`CommandeUpdate`) : `statut` (obligatoire si envoyé, non nul).
- **Sortie** : `CommandeRead`.
- **Erreurs** :
  - `403` un adhérent tente un statut autre que `annulee`, ou annule une commande qui n'est pas `en_attente` ;
  - `409` transition impossible (exemple : `en_attente` vers `expediee`).
- **Logique** : passer à `annulee` **rend le stock** de chaque ligne.

### DELETE `/commandes/{id_commande}`
- **Accès** : Staff
- **Sortie** : `204`.
- **Erreurs** : `409` seule une commande `annulee` peut être supprimée.

### POST `/commandes/{id_commande}/lignes`
- **Accès** : Propriétaire ou Staff
- **Entrée** (`LigneCommandeCreate`) : `id_livre` (obligatoire), `quantite` (≥ 1, défaut 1).
- **Sortie** : `201`, `LigneCommandeRead`.
- **Erreurs** : `409` commande non `en_attente` ; `409` livre déjà présent dans la commande ; `409` stock insuffisant ; `422` livre introuvable ou sans prix.
- **Logique** : décrémente le stock, recalcule le montant total.

### PATCH `/commandes/{id_commande}/lignes/{id_ligne}`
- **Accès** : Propriétaire ou Staff
- **Entrée** (`LigneCommandeUpdate`) : `quantite` (≥ 1).
- **Erreurs** : `404` ligne introuvable ; `409` commande non `en_attente` ; `409` stock insuffisant pour l'augmentation.
- **Logique** : ajuste le stock de la différence (augmentation = décrément, diminution = restitution), recalcule le montant.

### DELETE `/commandes/{id_commande}/lignes/{id_ligne}`
- **Accès** : Propriétaire ou Staff
- **Sortie** : `204`.
- **Erreurs** : `404` ; `409` commande non `en_attente`.
- **Logique** : restitue le stock et recalcule le montant.

---

## 16. Statistiques

Chiffres du tableau de bord. Réservés au **Staff** (`admin` et `super_admin`) : un adhérent reçoit `403`.

### GET `/statistiques/emprunts-en-cours`
- **Accès** : Staff
- **But** : emprunts non rendus (`date_retour_effective` vide), et ceux dont la date de retour prévue est dépassée.
- **Sortie** : `en_cours` (nombre d'emprunts ouverts), `en_retard` (sous-ensemble dont `date_retour_prevue` est antérieure à aujourd'hui).

### GET `/statistiques/emprunts-par-mois`
- **Accès** : Staff
- **But** : nombre d'emprunts commencés par mois, sur les 12 derniers mois (mois en cours inclus).
- **Sortie** : liste de 12 éléments, du plus ancien au plus récent : `mois` (`YYYY-MM`), `nombre`. Un mois sans emprunt vaut `0`.

### GET `/statistiques/etat-du-fonds`
- **Accès** : Staff
- **But** : répartition des exemplaires par statut.
- **Sortie** : `total` (nombre d'exemplaires), `items` : `statut` (`disponible`, `emprunte`, `reserve`, `perdu`), `nombre`, `pourcentage` (arrondi à l'unité). Chaque statut figure, même à `0`.

### GET `/statistiques/livres-les-plus-empruntes`
- **Accès** : Staff
- **But** : top 5 des livres les plus empruntés, tous temps confondus.
- **Sortie** : liste de 5 éléments au maximum : `id_livre`, `titre`, `nombre_emprunts`. À égalité, l'ordre suit `id_livre`.

---

## 17. Règles métier transversales

1. **Stock vendable** : décrémenté à la création de la commande (ou de la ligne), restitué à l'annulation ou à la suppression de ligne. L'ajout d'un livre au panier ne réserve rien.
2. **Un seul panier actif par compte**, garanti par la base de données.
3. **Un seul emprunt actif par exemplaire**, garanti par la base de données.
4. **Historique protégé** : tout ce qui a un historique (emprunts, réservations, paniers, commandes) ne peut pas être supprimé sans risque de perte. Les suppressions renvoient `409` dans ce cas.
5. **Cascades** : supprimer un livre supprime ses exemplaires, favoris et liaisons auteurs. Supprimer un compte supprime ses favoris et ses sessions.
6. **Validation atomique** : la validation d'un panier vérifie tout avant d'écrire. Aucune commande ni réservation partielle.
7. **Pas de fuite d'information** : une ressource qu'un adhérent ne doit pas voir renvoie `404`, comme si elle n'existait pas.
8. **Prix** : fixés par le serveur au moment de la commande, jamais par le client.

---

## 18. Guide : ajouter, modifier, supprimer

Cette section explique comment faire évoluer l'API en respectant l'architecture du projet.

### 17.1 Architecture en couches

```
Route (src/routers/)  →  Service (src/services/)  →  Modèle (src/models/)
        ↕                       ↕
   Schéma (src/schemas/)   Règles métier, exceptions
```

- **Routeur** : reçoit la requête, applique le contrôle d'accès, appelle le service, traduit les exceptions en codes HTTP. Doit rester fin.
- **Service** : contient toutes les règles métier. Lève des exceptions métier, sans connaître HTTP.
- **Schéma** : décrit ce qui entre et ce qui sort (validation Pydantic).
- **Modèle** : représente une table MySQL.
- **Dossier = règle d'accès** : tout ce qui est dans `src/routers/public/` est accessible sans jeton. Tout ce qui est dans `src/routers/private/` exige un jeton valide. Les rôles se vérifient ensuite par route (`ActiveUser`, `AdminUser`, `SuperAdminUser`).

### 17.2 Ajouter une ressource

Exemple : ajouter une ressource `Note` (avis d'un adhérent sur un livre).

1. **Modèle** : créer `src/models/note.py` (classe héritant de `Base`, noms de colonnes en français). Exporter la classe dans `src/models/__init__.py`. Ajouter la relation côté `Livre` et `Utilisateur` si nécessaire.
2. **Migration** : générer puis relire la migration.
   ```
   uv run alembic revision --autogenerate -m "add note"
   uv run alembic upgrade head
   ```
   Ne jamais modifier une migration déjà appliquée : en créer une nouvelle.
3. **Schéma** : créer `src/schemas/note.py` avec :
   - `NoteCreate` (`BaseModel`) : les champs obligatoires et leurs contraintes ;
   - `NoteUpdate` (`PatchModel`) : tous les champs optionnels, et `CHAMPS_OBLIGATOIRES` pour ceux qui ne peuvent pas être `null` ;
   - `NoteRead` (`ReadSchema`) : ce qui est renvoyé. Ne jamais y mettre de donnée sensible.
4. **Service** : créer `src/services/note.py` avec les fonctions `lister_…`, `obtenir_…`, `creer_…`, `modifier_…`, `supprimer_…`. Définir les exceptions métier (`NoteDejaExistante`, etc.). Vérifier les règles avant toute écriture, puis `db.commit()`.
5. **Routeur** : créer `src/routers/private/notes.py`.
   - Choisir le contrôle d'accès : `ActiveUser` (lecture ou action de l'utilisateur), `AdminUser` (gestion), `SuperAdminUser`.
   - Pour une ressource appartenant à un utilisateur, vérifier `peut_agir_sur(...)` et renvoyer `404` si refusé.
   - Traduire chaque exception métier en `HTTPException` avec le bon code (`404`, `409`, `422`, `403`).
   - Renvoyer `204` pour les suppressions.
6. **Enregistrement** : importer le routeur et l'inclure dans `src/routers/private/__init__.py`.
7. **Vérification** : lancer le serveur (`uv run fastapi dev main.py`) et contrôler la nouvelle route dans `/docs`. Tester les cas nominaux et les erreurs.

### 17.3 Modifier une ressource

| Ce que l'on change | Fichiers à toucher | Points d'attention |
|---|---|---|
| Ajouter un champ en lecture seule | Modèle, migration, `*Read` | Ne pas l'exposer s'il est sensible. |
| Ajouter un champ modifiable | Modèle, migration, `*Create` et `*Update`, service | Dans `*Update`, mettre le champ en `CHAMPS_OBLIGATOIRES` si la colonne est `NOT NULL`. |
| Changer une règle métier | Service uniquement | Ne pas déplacer la règle dans le routeur. |
| Changer un code d'erreur | Routeur | Le service lève la même exception. |
| Ajouter une valeur à un statut ou à un enum | Modèle `enums.py`, `schemas/common.py` (Literal), contrainte CHECK dans une migration | Les deux listes doivent rester identiques. |
| Changer les droits d'une route | Routeur (dépendance) | Vérifier aussi les routes voisines. |

**Modification partielle (PATCH)** : seuls les champs présents dans la requête sont modifiés. Utiliser `data.model_dump(exclude_unset=True)`. Un champ `null` sur un champ `NOT NULL` est refusé automatiquement par `PatchModel`.

### 17.4 Supprimer une ressource

Avant de supprimer, décider quel historique doit être protégé :

1. **Vérifier les dépendances dans le service** : chercher si des lignes d'autres tables pointent vers la ressource. Exemple : `supprimer_livre` refuse si une réservation, une ligne de panier ou de commande, ou un emprunt existe.
2. **Lever une exception métier** (ex. `LivreUtilise`) si un historique existe. Le routeur répond `409` avec un message clair.
3. **Sinon**, supprimer. Les relations en cascade (`cascade="all, delete-orphan"`) et les clés étrangères `ON DELETE CASCADE` suppriment les dépendances sans historique.
4. **Ne jamais supprimer** un enregistrement qui doit rester pour la comptabilité (commande payée, emprunt rendu, réservation honorée) : préférer un changement de statut.

### 17.5 Conventions à respecter

- Noms de colonnes, de routes, de classes et de messages d'erreur **en français**.
- Messages destinés à l'utilisateur **en français**, sans détail technique.
- Ne jamais renvoyer `mot_de_passe_hash` ni un `refresh_token` en clair.
- Ne jamais mettre une valeur en dur dans le code : utiliser `src/core/config.py`.
- Le client ne doit jamais fixer un prix, un rôle, un identifiant de propriétaire ou un statut système : ces valeurs sont décidées par le serveur.
- Une route qui écrit doit appeler `db.commit()` à la fin, après toutes les vérifications.

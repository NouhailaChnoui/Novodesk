# NovoDesk — Système de Gestion des Tickets (Novopharma)

Application de gestion de tickets d'assistance IT : Django REST Framework
(backend API) + pages HTML/JS statiques (frontend), authentification par
JWT, MySQL comme base de données.

Ce document décrit l'installation, la configuration, ainsi que toutes les
modifications apportées au projet existant.

---

## 1. Installation

### Prérequis
- Python 3.10+
- MySQL / MariaDB (phpMyAdmin ou équivalent)
- Un compte email (Gmail ou autre SMTP) si vous voulez tester l'envoi réel
  d'emails — sinon, en développement, les emails s'affichent simplement dans
  la console (voir section 4).

### Étapes

```bash
# 1. Se placer dans le dossier du projet
cd ticket_system_complet

# 2. (Recommandé) Créer un environnement virtuel
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Créer la base de données MySQL (via phpMyAdmin ou en ligne de commande)
#    Nom de la base : ticketit_novopharma
mysql -u root -p -e "CREATE DATABASE ticketit_novopharma CHARACTER SET utf8mb4;"

# 5. Appliquer les migrations
python manage.py makemigrations
python manage.py migrate

# 6. Créer un compte Administrateur (le seul moyen de créer le premier compte)
python manage.py createsuperuser
#    -> répondre aux questions (username, email, mot de passe)
#    -> le rôle "Administrateur" est attribué automatiquement à tout
#       superutilisateur, aucune étape supplémentaire n'est nécessaire.

# 7. Lancer le serveur
python manage.py runserver
```

L'application est ensuite accessible sur `http://127.0.0.1:8000/login.html`.

---

## 2. Configuration de la base de données

Le fichier `config/settings.py` lit désormais la configuration de la base de
données depuis des variables d'environnement (avec des valeurs par défaut
raisonnables pour le développement) :

| Variable      | Défaut               | Description                     |
|---------------|----------------------|----------------------------------|
| `DB_NAME`     | `ticketit_novopharma`| Nom de la base de données        |
| `DB_USER`     | `root`               | Utilisateur MySQL                |
| `DB_PASSWORD` | *(vide)*             | Mot de passe MySQL               |
| `DB_HOST`     | `localhost`          | Hôte MySQL                       |
| `DB_PORT`     | `3306`               | Port MySQL                       |

Vous pouvez soit définir ces variables d'environnement, soit modifier
directement `config/settings.py`.

---

## 3. Compte Administrateur et création des utilisateurs

**L'inscription publique a été définitivement supprimée.** Il n'existe plus
de page "S'inscrire" ni de route `/api/auth/register/`.

- Le **premier** compte Administrateur se crée uniquement via
  `python manage.py createsuperuser` (voir étape 6 ci-dessus).
- Tous les comptes suivants (Administrateur, Technicien, Employé) sont créés
  **exclusivement** par un Administrateur, depuis l'espace Admin →
  "Utilisateurs" → "+ Nouvel utilisateur".
- À la création d'un compte, un email est envoyé automatiquement à
  l'utilisateur avec son nom d'utilisateur, son mot de passe (généré
  automatiquement si vous ne le renseignez pas) et le lien de connexion.

---

## 4. Configuration des emails

Toutes les notifications importantes (nouveau ticket, assignation,
changement de statut, demande de validation, création de compte...)
génèrent à la fois une notification dans l'application ET un email — même si
l'utilisateur est hors ligne.

**En développement**, `EMAIL_BACKEND` pointe par défaut vers la console :
les emails s'affichent directement dans le terminal qui exécute
`runserver`, ce qui permet de tester tout le flux de notifications sans
configurer de serveur SMTP réel.

**Pour un envoi réel** (production ou test réel), définissez les variables
d'environnement suivantes avant de lancer le serveur :

```bash
export EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
export EMAIL_HOST=smtp.gmail.com
export EMAIL_PORT=587
export EMAIL_USE_TLS=True
export EMAIL_HOST_USER=votre_email@gmail.com
export EMAIL_HOST_PASSWORD=votre_mot_de_passe_application   # mot de passe d'application Gmail, pas votre mot de passe normal
export DEFAULT_FROM_EMAIL="NovoDesk <votre_email@gmail.com>"
export FRONTEND_LOGIN_URL=http://127.0.0.1:8000/login.html
```

---

## 5. Résumé des modifications apportées

### Statuts des tickets
- Le statut **Résolu** a été supprimé. Seuls **Ouvert**, **En cours** et
  **Fermé** existent désormais (modèle, vues, formulaires, filtres,
  templates HTML).

### Workflow de validation de clôture
- Quand un technicien clique sur **Terminer** (`POST /api/tickets/{id}/terminer/`),
  le ticket **n'est plus fermé directement**. Une demande de validation est
  envoyée au créateur du ticket (notification in-app + email).
- Le créateur peut **Valider** (`POST /api/tickets/{id}/valider/`) → le
  ticket passe automatiquement à **Fermé**, et le technicien est notifié
  (in-app + email).
- Le créateur peut aussi **Refuser** (`POST /api/tickets/{id}/refuser/`,
  avec un motif optionnel) → le ticket reste **En cours**, et le technicien
  est notifié du refus.
- Un Administrateur conserve la possibilité de fermer un ticket directement
  (`POST /api/tickets/{id}/fermer/`), en dehors de ce workflow, pour les cas
  exceptionnels.

### Départements
- Nouveau modèle `Departement` (nom, **téléphone local**, description).
- CRUD complet dans l'espace Administrateur (page "Départements").
- Sélection d'un département lors de la création/modification d'un
  utilisateur.

### Création des comptes
- L'auto-inscription (Register / S'inscrire) a été supprimée : page HTML,
  route API et service frontend correspondants ont été retirés.
- Les comptes sont créés uniquement par l'Administrateur, avec envoi
  automatique d'un email (username + mot de passe + lien de connexion).

### Modification du profil
- Utilisateur / Employé / Technicien ne peuvent modifier que leur **Email**
  et leur **mot de passe**. Username, département, rôle, nom... sont
  affichés en lecture seule et ne peuvent pas être modifiés depuis
  l'espace personnel, même si les données sont envoyées dans la requête
  (protection appliquée aussi côté serveur, pas seulement dans l'interface).
- L'Administrateur peut modifier l'intégralité de son propre profil, ainsi
  que celui de tous les utilisateurs, employés et techniciens (page
  "Utilisateurs" → "Modifier").

### Notifications
- Toutes les actions importantes génèrent une notification in-app ET un
  email (voir `tickets/emails.py` pour la logique centralisée d'envoi).

### Historique
- Un ticket fermé disparaît immédiatement du Dashboard et de la liste des
  tickets actifs, et n'apparaît que dans **Historique**.
- Historique : recherche, filtres, et **export Excel réel** (fichier
  `.xlsx` généré côté serveur avec `openpyxl`, téléchargeable depuis
  `GET /api/tickets/historique/export/`).

### Affectation des tickets
- L'attribution d'un ticket à un technicien envoie immédiatement une
  notification in-app et un email au technicien concerné.

### Icônes
- Toutes les icônes ajoutées manuellement (émojis, SVG dessinés à la main)
  ont été remplacées par des icônes professionnelles
  [Bootstrap Icons](https://icons.getbootstrap.com/) (chargées via CDN).

### Historique Technicien
- Le bouton **Restaurer** a été définitivement supprimé (page Historique
  et action API `restaurer`).

### Sécurité
- Authentification JWT, permissions par rôle (Administrateur / Technicien /
  Employé) appliquées à chaque endpoint (voir `tickets/permissions.py`),
  validation des formulaires, protection CSRF, protection contre les
  injections SQL (ORM Django), protection XSS, hash sécurisé des mots de
  passe (PBKDF2 par défaut Django), gestion des sessions/tokens JWT avec
  expiration et rotation des refresh tokens.

---

## 6. Nouveaux endpoints API (résumé)

| Méthode | URL                                     | Description                                 |
|---------|------------------------------------------|----------------------------------------------|
| POST    | `/api/tickets/{id}/terminer/`            | Technicien : demande de validation de clôture |
| POST    | `/api/tickets/{id}/valider/`             | Utilisateur : valide la clôture (ferme le ticket) |
| POST    | `/api/tickets/{id}/refuser/`             | Utilisateur : refuse la clôture               |
| GET     | `/api/tickets/historique/`               | Liste des tickets fermés (avec filtres)       |
| GET     | `/api/tickets/historique/export/`        | Export Excel (.xlsx) de l'historique          |
| GET/POST/PATCH/DELETE | `/api/departements/`        | CRUD départements (lecture ouverte à tous, écriture réservée à l'Admin) |
| PATCH   | `/api/users/update_profile/`             | Auto-modification du profil (email seul pour non-admin, complet pour l'admin) |
| POST    | `/api/users/change_password/`            | Changement de mot de passe                    |

La route `POST /api/auth/register/` a été supprimée.

---

## 7. Structure du projet

```
ticket_system_complet/
├── config/                  # Configuration Django (settings, urls, wsgi/asgi)
├── tickets/                 # Application principale (API DRF)
│   ├── models.py             # User, Departement, Ticket, Categorie, Commentaire, Notification, HistoriqueTicket
│   ├── serializers.py        # Sérialiseurs DRF
│   ├── views.py              # Vues / ViewSets (logique métier)
│   ├── permissions.py        # Permissions par rôle (IsAdmin, IsTechnicien, ...)
│   ├── emails.py              # Envoi centralisé des emails
│   ├── urls.py                # Routes API
│   └── admin.py               # Interface d'administration Django
├── ticket_system/frontend/  # Pages HTML/JS statiques (login, dashboards)
├── media/                   # Fichiers uploadés (pièces jointes, avatars)
├── requirements.txt
└── manage.py
```
# Novodesk
# Novodesk

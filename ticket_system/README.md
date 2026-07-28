# 🎫 Système de Gestion des Tickets IT
### Projet de Fin d'Année — Ingénierie Informatique et Réseaux 2025-2026

---

## 📁 Structure du Projet

```
ticket_system/
├── backend/
│   ├── models.py          # Modèles Django (User, Ticket, Categorie, etc.)
│   ├── serializers.py     # Sérialiseurs DRF
│   ├── views.py           # Vues API (ViewSets + Actions)
│   ├── urls.py            # Routes API
│   └── settings.py        # Configuration Django + MySQL
├── frontend/
│   ├── types.ts           # Types TypeScript
│   ├── api.service.ts     # Service API (toutes les requêtes)
│   ├── login.html         # Page de connexion
│   ├── admin-dashboard.html    # Dashboard Administrateur
│   ├── employe-dashboard.html  # Dashboard Employé
│   └── tech-dashboard.html     # Dashboard Technicien IT
└── database/
    └── schema.sql         # Schéma MySQL (importable via phpMyAdmin)
```

---

## 🚀 Installation

### Prérequis
- Python 3.10+
- Node.js 18+ (pour TypeScript)
- XAMPP / WAMP (pour MySQL + phpMyAdmin)

### 1. Base de données (phpMyAdmin)
1. Démarrer XAMPP → Apache + MySQL
2. Ouvrir phpMyAdmin → `http://localhost/phpmyadmin`
3. Cliquer **Importer** → sélectionner `database/schema.sql`
4. Cliquer **Exécuter**

### 2. Backend Django

```bash
# Créer un projet Django
django-admin startproject config .
python manage.py startapp tickets

# Copier les fichiers backend dans tickets/
# Copier settings.py dans config/

# Installer les dépendances
pip install django djangorestframework djangorestframework-simplejwt django-cors-headers mysqlclient Pillow

# Configurer settings.py (voir DATABASE section)
# Mettre votre mot de passe phpMyAdmin dans PASSWORD

# Migrations
python manage.py makemigrations
python manage.py migrate

# Créer un superuser admin
python manage.py createsuperuser

# Lancer le serveur
python manage.py runserver
```

L'API sera disponible sur : `http://localhost:8000/api/`

### 3. Frontend

Ouvrir directement les fichiers HTML dans le navigateur, ou utiliser un serveur local :

```bash
# Avec Python
python -m http.server 3000

# Ou avec VS Code Live Server
```

Puis ouvrir : `http://localhost:3000/login.html`

---

## 🔌 Endpoints API

| Méthode | URL | Description |
|---------|-----|-------------|
| POST | `/api/auth/login/` | Connexion (JWT) |
| POST | `/api/auth/register/` | Inscription |
| POST | `/api/auth/refresh/` | Rafraîchir token |
| GET | `/api/users/` | Liste utilisateurs (admin) |
| GET | `/api/users/me/` | Profil courant |
| GET | `/api/users/techniciens/` | Liste techniciens |
| GET/POST | `/api/tickets/` | Lister / Créer tickets |
| GET/PATCH/DELETE | `/api/tickets/{id}/` | Détail / Modifier / Supprimer |
| POST | `/api/tickets/{id}/assigner/` | Assigner à technicien |
| POST | `/api/tickets/{id}/fermer/` | Fermer ticket |
| POST | `/api/tickets/{id}/commenter/` | Ajouter commentaire |
| GET | `/api/categories/` | Liste catégories |
| GET | `/api/notifications/` | Mes notifications |
| GET | `/api/statistiques/` | Stats globales (admin) |

---

## 👥 Rôles et Accès

| Rôle | Dashboard | Fonctionnalités |
|------|-----------|-----------------|
| **Admin** | admin-dashboard.html | Tout gérer: tickets, users, catégories, stats |
| **Technicien** | tech-dashboard.html | Kanban, traiter tickets, commenter |
| **Employé** | employe-dashboard.html | Créer tickets, suivre mes demandes |

---

## 🔒 Sécurité
- Authentification JWT (Access token 8h, Refresh token 7j)
- Hashage bcrypt des mots de passe (Django)
- Protection CSRF intégrée
- CORS configuré pour localhost:3000

---

## 🛠️ Technologies
- **Backend**: Python 3.x + Django 4.x + Django REST Framework
- **Frontend**: HTML5 + CSS3 + JavaScript + TypeScript
- **Base de données**: MySQL (via phpMyAdmin)
- **Auth**: JWT (SimpleJWT)

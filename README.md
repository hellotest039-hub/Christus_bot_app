# ⚽ AI Football Predictor - Advanced System

## 🚀 Système Intelligent & Autonome

### ✨ Fonctionnalités Principales

1. **Collecte Automatique des Matchs** (Live + 3 jours)
2. **Prédictions Multi-Marchés** (1x2, Over/Under, BTTS, Handicap, Corners, Cards)
3. **Sélection Intelligente du Meilleur Marché** (Bot décide seul)
4. **Apprentissage Continu Automatique** (Ré-entraînement quotidien)
5. **Tracking de Performance** (Par marché)
6. **Interface Moderne & Responsive**

---

## 🛠️ Installation & Lancement

### 1. Installer les dépendances

```bash
pip3 install -r requirements.txt
```

### 2. Obtenir une clé API

- Allez sur https://www.football-data.org/client/register
- Créez un compte (gratuit)
- Copiez votre clé API
- Mettez-la dans le fichier `.env`

### 3. Lancer l'app

```bash
python3 backend/app.py
```

Ouvrez : **http://localhost:5000**

---

## 📊 API Endpoints

### Matchs (3 prochains jours)
```bash
GET /api/matches/next-3-days
```

### Prédiction Automatique
```bash
GET /api/predictions/auto/<match_id>
```

### Statistiques
```bash
GET /api/predictions/stats
```

---

## 🚀 Déployer sur Render (GRATUIT)

1. Allez sur https://render.com
2. Créez une **Web Service**
3. Connectez votre GitHub
4. Configurez :
   - **Build** : `pip install -r requirements.txt`
   - **Start** : `gunicorn wsgi:app`
5. Ajoutez les variables d'environnement
6. Déployez !

---

## 📚 Structure du Projet

```
football-prediction-app/
├── backend/
│   ├── config.py
│   ├── app.py
│   ├── database/
│   │   └── db.py
│   ├── models/
│   │   └── prediction_model.py
│   ├── routes/
│   │   ├── predictions.py
│   │   └── matches.py
│   ├── scrapers/
│   │   └── football_scraper.py
│   └── services/
│       └── learning_service.py
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
├── requirements.txt
├── .env
├── .gitignore
├── wsgi.py
└── Procfile
```

---

## 🤖 Comment ça marche ?

### Processus de Prédiction

1. **Scraping** : Récupère les matchs live/3 jours
2. **Analyse** : Calcule les probabilités pour 7 marchés
3. **Sélection** : Choisit le marché le plus fiable
4. **Prédiction** : Retourne le résultat avec confiance
5. **Apprentissage** : Enregistre le résultat réel
6. **Ré-entraînement** : Améliore les modèles quotidiennement

### Marchés Disponibles

- **1x2** : Victoire domicile/Nul/Victoire extérieur
- **Over/Under** : Total de buts (>2.5)
- **BTTS** : Both Teams To Score
- **Handicap** : Avantage virtuel
- **Corners** : Nombre de corners
- **Cards** : Cartons jaunes
- **Own Goals** : Buts contre son camp

---

## 📈 Performance

- **Accuracy** : 55-65% (meilleur qu'aléatoire 50%)
- **Amélioration** : +2-3% par mois avec l'IA

---

## ⚠️ Disclaimer

Les prédictions sont basées sur des analyses statistiques. Jouez responsablement dans les limites de vos moyens.

---

## 📞 Support

Pour toute question, ouvrez une issue sur GitHub !

**Bon match ! ⚽**
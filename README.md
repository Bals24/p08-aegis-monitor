# Aegis Monitor

**Plateforme de surveillance d'infrastructures avec intelligence artificielle et notifications par email.**

Aegis Monitor est une plateforme de monitoring qui permet de suivre la disponibilité de sites web, de détecter les éventuelles pannes et d'en analyser les causes grâce à une intelligence artificielle locale. Lorsqu'un problème est détecté, une alerte est automatiquement envoyée par email au propriétaire du site concerné.

## Fonctionnalités

- **Authentification utilisateur** : inscription et connexion sécurisée grâce à JWT.
- **Persistance des données** : sauvegarde des sites surveillés dans une base de données afin de conserver les informations.
- **Notifications par email** : envoi automatique d'alertes au propriétaire lorsqu'un site rencontre une panne.
- **Diagnostic IA** : analyse automatique des incidents à l'aide d'Ollama et du modèle Qwen 2.5 3B.
- **Métriques en temps réel** : utilisation de Prometheus et Grafana pour suivre et visualiser les performances.
- **Tableau de bord moderne** : interface claire et épurée développée avec Tailwind CSS.
- **Déploiement Docker** : lancement de l'application et de ses services avec une seule commande.

## Installation rapide

### Prérequis

Avant de commencer, vérifiez que vous disposez des éléments suivants :

- **Docker** et **Docker Compose** installés.
- **8 Go de RAM** minimum (16 Go recommandés pour le module d'intelligence artificielle).
- Un compte **Gmail** pour configurer les notifications par email.

### 1. Cloner le projet

```bash
git clone https://github.com/Bals24/p08-aegis-monitor.git
cd p08-aegis-monitor
```
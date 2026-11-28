# Notion DB Schema — "Newsletter Leads ExpertiaX"

**Action requise :** Créer manuellement dans le workspace Notion de Yanis avant le déploiement du workflow n8n.

---

## Récupérer l'ID de la DB après création

1. Ouvrir la DB dans Notion (pleine page, pas en inline)
2. Copier l'URL : `https://www.notion.so/workspace/Newsletter-Leads-ExpertiaX-**xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx**?v=...`
3. L'ID est le bloc de **32 caractères** (hex) avant le `?v=`
4. Formater avec tirets (UUID) : `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`
5. Définir cette valeur dans l'env var `EXPERTIAX_NOTION_DB_ID`

---

## Propriétés à créer (dans cet ordre)

| Nom Notion              | Type API Notion  | Options / Format                                                      |
|-------------------------|------------------|-----------------------------------------------------------------------|
| **Email**               | `title`          | Champ titre de la page — email normalisé (lowercase, trimmed)         |
| **Token confirmation**  | `rich_text`      | UUID v4 (36 chars avec tirets)                                        |
| **Statut**              | `select`         | Options : `En attente`, `Confirmé`, `Désabonné`, `Bounced`            |
| **Date inscription**    | `date`           | ISO datetime avec timezone — ex. `2026-05-14T10:30:00.000Z`          |
| **Date confirmation**   | `date`           | ISO datetime — nullable, rempli lors de la confirmation               |
| **Source**              | `select`         | Options : `Checklist CCaaS`, `Footer`, `Blog`, `Autre`                |
| **Lead magnet**         | `select`         | Options : `Checklist migration CCaaS`, `Aucun`                        |
| **Consent RGPD**        | `checkbox`       | Toujours `true` à la création (validé côté n8n)                       |
| **IP inscription**      | `rich_text`      | IPv4 ou IPv6 — extrait de `x-forwarded-for` ou `metadata.ip`         |
| **User agent**          | `rich_text`      | Tronqué à 500 chars côté n8n avant écriture                           |
| **Tentatives renvoi**   | `number`         | Compteur `0` à la création, incrémenté à chaque resend confirm        |

---

## Structure JSON des propriétés (Notion API v1)

Pour référence lors de l'intégration côté API Notion ou débogage n8n :

```json
{
  "Email": { "title": [{ "text": { "content": "email@domaine.com" } }] },
  "Token confirmation": { "rich_text": [{ "text": { "content": "uuid-v4-ici" } }] },
  "Statut": { "select": { "name": "En attente" } },
  "Date inscription": { "date": { "start": "2026-05-14T10:30:00.000Z" } },
  "Date confirmation": { "date": null },
  "Source": { "select": { "name": "Checklist CCaaS" } },
  "Lead magnet": { "select": { "name": "Checklist migration CCaaS" } },
  "Consent RGPD": { "checkbox": true },
  "IP inscription": { "rich_text": [{ "text": { "content": "1.2.3.4" } }] },
  "User agent": { "rich_text": [{ "text": { "content": "Mozilla/5.0..." } }] },
  "Tentatives renvoi": { "number": 0 }
}
```

---

## Notes de configuration Notion

- **Partage API** : Aller dans `Settings → Connections → Develop or manage integrations` et ajouter l'intégration `Notion account` à cette DB.
- **Vue par défaut** : Créer une vue "Tableau" filtrée par `Statut = En attente` pour suivi quotidien.
- **Vue secondaire** : Tableau `Statut = Confirmé`, trié par `Date confirmation` décroissant.
- **Alerte** : Si `Tentatives renvoi > 3` sur un lead, investiguer manuellement (potentiel problème de délivrabilité).

---

## Valeurs des Select Statut (évolution future)

| Valeur       | Déclencheur                                      |
|--------------|--------------------------------------------------|
| En attente   | Création via workflow Subscribe                  |
| Confirmé     | Clic lien confirm + workflow Confirm (Mission 02b) |
| Désabonné    | Futur workflow Unsubscribe (Mission 04)          |
| Bounced      | Futur webhook SMTP bounce handler                |

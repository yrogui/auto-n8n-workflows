# Workflows n8n de production

> Workflows n8n en production, exportés puis assainis pour publication : inscription à une newsletter en double opt-in avec livraison d'un lead magnet, et supervision des erreurs. Chaque workflow s'importe directement dans n8n.

**Segment portfolio :** Automatisation · **Auteur :** Yassine Rogui · [expertiax.com](https://expertiax.com)

---

## Contenu

| Dossier | Workflows | Ce qu'ils démontrent |
|---|---|---|
| [`newsletter-double-opt-in/`](workflows/newsletter-double-opt-in) | `newsletter-subscribe`, `newsletter-confirm` | Tunnel RGPD complet, idempotence, machine à états, e-mails transactionnels |
| [`error-handling/`](workflows/error-handling) | `error-handler-telegram` | Supervision centralisée des erreurs, alerte spécifique en cas de quota OpenAI atteint |
| [`tools/`](tools) | `sanitize_n8n.py` | Préparer un export n8n pour publication, sans fuite de données |

## 1. Newsletter en double opt-in

```mermaid
flowchart TD
    F[Formulaire du site] -->|POST| S1[Validation<br/>honeypot · consentement · e-mail]
    S1 -->|invalide| R0[Réponse neutre 200]
    S1 --> S2[Recherche du lead<br/>CRM Notion]
    S2 -->|nouveau| S3[Lead créé « En attente »<br/>jeton UUID v4] --> S4[E-mail de confirmation]
    S2 -->|en attente| S5[Compteur de renvois +1] --> S4
    S2 -->|confirmé / désabonné| R1[Réponse adaptée]
    S4 -.->|clic sur le lien| C1[Validation stricte<br/>du jeton UUID v4]
    C1 --> C2[Recherche par jeton<br/>+ contrôle d'expiration]
    C2 -->|valide| C3[Lead « Confirmé »] --> C4[Livraison du PDF<br/>en pièce jointe]
    C2 -->|expiré · inconnu · déjà confirmé| R2[Page de retour dédiée]
```

**Choix de conception**

| Choix | Raison |
|---|---|
| Réponse 200 neutre sur entrée invalide | Ne donne aucune information exploitable à un robot |
| Pot de miel (honeypot) et consentement obligatoire | Anti-spam sans captcha côté workflow, conformité RGPD |
| Filtrage en JavaScript plutôt qu'avec le filtre Notion natif | Comportement stable d'une version de n8n à l'autre |
| Machine à états (`Switch on Status` / `Switch on State`) | Chaque cas (nouveau, renvoi, déjà inscrit, expiré, invalide) a sa propre réponse : aucun e-mail en double |
| Jeton UUID v4 vérifié par expression régulière stricte | Rejette tout jeton malformé avant tout accès au CRM |
| Durée de validité paramétrable (variable d'environnement) | Expiration réglable sans modifier le workflow |

Le schéma de la base Notion attendue est décrit dans [`notion-schema.md`](workflows/newsletter-double-opt-in/notion-schema.md).

## 2. Supervision des erreurs

Le workflow est déclaré comme *Error Workflow* dans les paramètres des autres workflows. À chaque échec, il formate le contexte (workflow, nœud, message, lien vers l'exécution) et l'envoie sur Telegram. Un dépassement de quota OpenAI déclenche une alerte distincte, parce que ce cas demande une action humaine, pas une simple relance.

## Importer un workflow

1. n8n → **Workflows** → **Import from File**.
2. Recréer les credentials signalés « à configurer » (Notion, SMTP, Telegram).
3. Remplacer les valeurs génériques (`NOTION_DATABASE_ID`, `TELEGRAM_CHAT_ID`, `contact@example.com`).
4. Tester avec l'URL de test du webhook, puis activer.

## Assainir un export avant publication

```bash
python3 tools/sanitize_n8n.py export.json workflows/mon-workflow.json --map remplacements.local.json
```

Le script remplace les credentials, neutralise les identifiants de webhook, masque les jetons, identifiants Notion, e-mails et numéros, puis **vérifie que le graphe reste cohérent** après renommage. Les remplacements propres à un client sont lus dans un fichier `*.local.json`, exclu du dépôt par `.gitignore`.

#!/usr/bin/env python3
"""Assainit un export de workflow n8n avant de le publier.

Ce que fait le script, sans configuration :
  - remplace chaque credential par un emplacement « à configurer » ;
  - neutralise les webhookId et retire les métadonnées d'instance
    (pinData, meta, versionId, staticData, tags, id…) ;
  - masque les jetons Telegram (y compris collés dans une URL api.telegram.org/bot…), identifiants de conversation, identifiants
    Notion, adresses e-mail et numéros de téléphone français ;
  - vérifie que le graphe reste cohérent après renommage
    (aucune connexion ne pointe vers un nœud disparu).

Remplacements propres à un projet (noms de clients, domaines, adresses) :
fournis dans un fichier JSON local, à ne jamais versionner.

  [["Nom Réel", "Nom Démo"], ["client\\.example", "demo.example"]]

Usage :
  python3 sanitize_n8n.py export.json sortie.json [--map remplacements.local.json]
"""
import argparse
import json
import pathlib
import re

GENERIC_RULES = [
    (r"(?<!\d)\d{8,10}:[A-Za-z0-9_-]{30,}", "TELEGRAM_BOT_TOKEN"),
    (r"(?<!\d)\d{8,10}:AA[A-Za-z0-9_-]*(?:\.\.\.)?", "TELEGRAM_BOT_TOKEN"),
    (r"-100\d{6,}", "TELEGRAM_CHAT_ID"),
    (r"(chat_?[iI]d[\"']?\s*[:=]\s*[\"']?)-?\d{6,}", r"\1TELEGRAM_CHAT_ID"),
    (r"\b[0-9a-f]{32}\b", "NOTION_DATABASE_ID"),
    (r"\+33 ?[1-9](?:[ .]?\d{2}){4}", "+33 1 00 00 00 00"),
    (r"\b0[1-9](?:[ .]?\d{2}){4}\b", "01 00 00 00 00"),
    (r"[A-Za-z0-9._%+-]+@(?!example\.com)[A-Za-z0-9.-]+\.[a-z]{2,}", "contact@example.com"),
]
DROP_TOP = {"pinData", "meta", "versionId", "staticData", "tags", "id", "shared",
            "triggerCount", "updatedAt", "createdAt", "active", "isArchived"}


def build_rules(map_file):
    rules = []
    if map_file:
        rules += [(a, b) for a, b in json.loads(pathlib.Path(map_file).read_text())]
    return rules + GENERIC_RULES


def scrub(obj, rules):
    if isinstance(obj, dict):
        # paramètre nommé {"name": "chat_id", "value": "123456789"}
        if str(obj.get("name", "")).lower() in ("chat_id", "chatid") and str(obj.get("value", "")).lstrip("=-").isdigit():
            obj = {**obj, "value": "TELEGRAM_CHAT_ID"}
        out = {}
        for key, value in obj.items():
            if key == "credentials" and isinstance(value, dict):
                out[key] = {t: {"id": "REPLACE_ME", "name": f"{t} (à configurer)"} for t in value}
            elif key in ("chatId", "chat_id") and isinstance(value, (str, int)) and str(value).lstrip("=-").isdigit():
                out[key] = "TELEGRAM_CHAT_ID"
            elif key == "webhookId":
                out[key] = "REPLACE_ME"
            elif key == "cachedResultUrl":
                continue
            else:
                out[scrub(key, rules)] = scrub(value, rules)
        return out
    if isinstance(obj, list):
        return [scrub(x, rules) for x in obj]
    if isinstance(obj, str):
        for pattern, repl in rules:
            obj = re.sub(pattern, repl, obj)
    return obj


def check_graph(workflow):
    names = {n["name"] for n in workflow.get("nodes", [])}
    for source, outputs in workflow.get("connections", {}).items():
        assert source in names, f"connexion orpheline : {source}"
        for branch in outputs.values():
            for targets in branch:
                for target in targets or []:
                    assert target["node"] in names, f"cible orpheline : {target['node']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("--map", help="fichier JSON local de remplacements [[motif, remplacement], …]")
    args = parser.parse_args()

    workflow = json.loads(pathlib.Path(args.source).read_text())
    for key in DROP_TOP:
        workflow.pop(key, None)
    workflow = scrub(workflow, build_rules(args.map))
    check_graph(workflow)
    pathlib.Path(args.destination).write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n")
    print(f"OK : {args.destination} ({len(workflow.get('nodes', []))} nœuds)")


if __name__ == "__main__":
    main()

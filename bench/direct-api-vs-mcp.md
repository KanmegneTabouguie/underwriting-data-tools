# Preuve : appel API direct (brut) vs outil MCP (minimisé)

Tokenizer `o200k_base` (proxy GPT-4o/4.1 ; Claude diffère ~±). Les payloads « API directs »
sont de **vraies réponses** fraîchement récupérées (pas les fixtures réduites).

| Outil | API direct (brut) | MCP minimisé | Écart |
|-------|------------------:|-------------:|------:|
| `geocode` (BAN réel) | 220 | 66 | **−70 %** |
| `screen_entity` (fixture yente) | 183 | 87 | **−52 %** |
| `fx_convert` (Frankfurter réel) | 29 | 60 | **+107 %** |

Reproduire : `curl` les deux endpoints publics puis tokeniser (voir le bloc shell dans
MISSION-008 / l'historique) ; `screen` ne peut pas être `curl`é (moteur yente local).

## Ce que ça prouve — honnêtement

1. **Oui, un gain réel quand la réponse brute est volumineuse** : géocodage **−70 %**,
   sanctions **−52 %**. Le modèle ne voit que les champs utiles typés, pas le payload complet.
2. **Non, ce n'est PAS universel** : `fx_convert` **+107 %** — l'API Frankfurter est déjà
   minuscule, et notre résultat ajoute la provenance (`source`, `fetched_at`, champs typés).
   Là, la valeur n'est pas le coût mais la **fiabilité + le déterminisme**.
3. **La vraie cause du gain = la MINIMISATION faite dans l'outil**, pas « MCP » en soi : on
   pourrait minimiser avec une simple fonction. L'apport propre de MCP = **contrat standard,
   réutilisation, sécurité centralisée**.

## Le gain MCP non encore mesuré (côté *prompt*)
Un *vrai* « appel API direct » par un LLM l'oblige à construire la requête HTTP → il faut mettre
la **doc de l'API, les URLs, l'auth, les formats** dans le contexte (souvent des centaines de
tokens **par appel**). Avec le *tool-calling* (que MCP standardise), le modèle reçoit un **schéma
compact une seule fois** (103–213 tokens à la découverte) puis appelle avec des arguments
structurés. Ce gain-là est structurel — il se mesurera avec un vrai agent (**Projet #2**).

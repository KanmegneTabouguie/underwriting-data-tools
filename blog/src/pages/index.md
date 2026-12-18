---
layout: ../layouts/Post.astro
title: "Un serveur MCP pour les données de souscription"
description: "Huit outils en lecture seule pour interroger des sources externes et contrôler les réponses."
---

<p class="lead">J'ai construit un « serveur MCP » : un pont entre un agent IA et le monde réel
(adresses, entreprises, sanctions). Voici pourquoi ce n'est pas juste « brancher une API »,
expliqué simplement, pour tout le monde.</p>

## Présentation du projet

### Le problème, en une phrase

Un agent IA sait **parler**, mais il ne sait rien **faire** tout seul. Pour aider un assureur,
il doit pouvoir vérifier une adresse, retrouver une entreprise, ou contrôler si un client figure
sur une liste de sanctions. Il a donc besoin d'**outils**.

### C'est quoi un « serveur MCP » ?

[MCP (*Model Context Protocol*)](https://modelcontextprotocol.io/) est une façon standard de
donner des outils à un agent IA.

> Imaginez une prise électrique universelle : n'importe quel agent peut s'y brancher et utiliser
> les mêmes outils, sans câblage sur mesure.

Mon serveur expose **8 outils** pour l'assurance. Chacun s'appuie sur une source publique
officielle (les liens pointent vers leur documentation) :

- **Géocoder** une adresse française, où se situe le risque ? ([BAN / API Adresse](https://adresse.data.gouv.fr/api-doc/adresse))
- **Retrouver** une entreprise par nom ou SIREN ([Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs))
- **Estimer** l'exposition météo, inondation, tempête, chaleur ([Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api))
- **Convertir** un montant entre devises ([Frankfurter](https://frankfurter.dev/))
- **Lister** les jours fériés d'un pays ([Nager.Date](https://date.nager.at/Api))
- **Contrôler** sanctions et personnes politiquement exposées, PEP ([OpenSanctions](https://www.opensanctions.org/) via [yente](https://www.opensanctions.org/docs/yente/))
- **Identifier** une entité juridique et sa maison mère, code LEI ([GLEIF](https://www.gleif.org/en/lei-data/gleif-api))
- **Détecter** la presse négative, *adverse media* ([GDELT](https://www.gdeltproject.org/data.html))

![Appels réels des outils : une adresse géocodée (BAN) et un change (Frankfurter), résultats typés et sourcés](/underwriting-data-tools/proof/tool-output.png)

## Architecture du système

Le client démarre un processus local et communique sur stdio. Les outils de risque interrogent des hôtes autorisés. Le filtrage sensible dépend de services locaux activés séparément. Le cache Redis est facultatif.

[Document de conception](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/architecture.md) · [Schéma original](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/architecture.png)

<div id="architecture-explorer"></div>

### Interfaces et dépendances

| Interface | Adaptateur | Exemple associé |
|---|---|---|
| `HttpPort` | `ResilientHttpClient` | `BAN · Frankfurter` |
| `Cache` | `RedisCache` | `NullCache` |
| `ScreeningPort` | `YenteAdapter` | `screen_entity` |

[Suivre le parcours](#arch-workflow) · [Voir la séquence](#arch-sequence)

## Décisions d’architecture

<div id="decisions"></div>

[Références du projet](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/docs/adr/0000-index.md)

<details><summary>stdio</summary>

Pour un client local, stdio évite un serveur HTTP à exploiter. Un client distant aurait besoin d’un autre transport.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/mcp_server/server.py)

</details>

<details><summary>Lecture seule</summary>

Le client consulte des données. Créer une opération métier exigerait un circuit d’autorisation supplémentaire.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/mcp_server/server.py)

</details>

<details><summary>Autorisations</summary>

Vérifier le nom et la permission évite de donner tout le catalogue à chaque appelant. Il faut maintenir cette correspondance.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/authz.py)

</details>

<details><summary>Contrats typés</summary>

Une source peut ajouter des champs. Le schéma garde une interface stable mais demande une adaptation si une donnée indispensable change.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/domain/geocode.py)

</details>

<details><summary>Cache Redis</summary>

Le cache évite des lectures répétées. La durée de validité détermine combien de temps une donnée ancienne peut rester visible.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/infrastructure/cache.py)

</details>

<details><summary>Filtrage local</summary>

Le service local limite les transferts de noms vers des tiers. Il faut maintenir son index et vérifier sa disponibilité.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/infrastructure/yente.py)

</details>

<details><summary>Canaux de sortie</summary>

Deux formats facilitent la compatibilité. Un client qui transmet les deux au modèle paie deux fois une partie du contexte.

[Voir le code](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/pipeline.py)

</details>

## Pourquoi un serveur MCP ? (le vrai problème qu'il règle)

### Sans lui : on réécrit sans cesse la même chose

Chaque nouvel agent (devis, sinistres, conformité…) a besoin des **mêmes briques** : géocoder
une adresse, retrouver une entreprise, gérer les erreurs réseau, mettre en cache, respecter les
limites. Sans serveur partagé, on **recopie ce code dans chaque projet**. Résultat : des versions
qui divergent, un bug corrigé à un endroit mais pas ailleurs, et personne ne sait quelle est la
« bonne » version.

Avec un serveur MCP : **on l'écrit une fois, tout le monde l'utilise.** Un bug corrigé = corrigé
partout. Un outil amélioré = amélioré pour tous les agents. (C'est le principe *« ne te répète
pas »*.)

### Là où ça paie vraiment : à l'échelle, pour une flotte d'agents

C'est le point clé, et il est souvent mal compris. Le vrai intérêt de MCP n'est pas l'économie de
tokens sur un appel (on verra plus bas que c'est parfois même négatif). C'est un gain
**combinatoire**, qui apparaît quand une organisation a **beaucoup d'outils** et veut un **système
agentique avec plusieurs agents**.

<div class="card" data-label="Point clé">

Sans MCP, le coût d'intégration est **N outils fois M agents** : chaque agent (devis, sinistres,
conformité, fraude...) réécrit l'accès à chaque outil. Avec plusieurs modèles (Claude, GPT,
Mistral...), ça devient **N fois M fois K**.

Avec MCP, c'est **N plus M** : chaque outil est écrit **une seule fois**, et tous les agents et
tous les modèles s'y branchent via le même contrat standard.

</div>

Conséquence honnête : pour **un seul outil et un seul agent**, un serveur MCP est presque du
sur-engineering. Mais pour une **flotte d'agents qui partagent un catalogue d'outils**, il devient
la fondation : plus il y a d'outils et d'agents, plus le gain est fort (réutilisation, cohérence,
et une seule porte de sécurité à surveiller au lieu de dix).

### MCP plutôt qu'une API « classique »

Une API est faite pour des **applications** (et des développeurs). MCP est fait pour des
**agents IA** : c'est un **standard**.

> Conséquence : le **même** serveur MCP fonctionne avec différents agents et différents modèles
> (Claude, GPT, Mistral…), sans re-câblage. On ne refait pas l'intégration à chaque nouvel assistant.

### Un seul endroit pour la sécurité et l'authentification

Qui a le droit d'appeler quel outil ? Combien d'appels par minute ? Quelles traces garder ? Et
quand il faut des **clés/identifiants** pour accéder à un système, où les ranger en sécurité ?

<div class="card" data-label="Point clé">

Avec un serveur MCP, tout cela est **centralisé au même endroit** : autorisations, limites,
journal d'audit, et gestion des secrets, au lieu d'être **dispersé (et dupliqué) dans chaque
application**, ce qui multiplie les risques de fuite.

**On sécurise une seule porte, pas dix.**

</div>

## Pourquoi ce n'est pas juste « brancher une API »

### 1. Les API parlent « humain », pas « IA »

Une API classique renvoie de longues réponses techniques, pensées pour des développeurs. Donner
ça brut à une IA, c'est cher et source d'erreurs. Mon serveur **traduit** ces réponses en données
propres, typées et minimales : exactement ce dont l'agent a besoin, et rien de plus.

### 2. Économiser des « tokens » (donc de l'argent)

J’ai comparé la taille des réponses brutes et normalisées avec `o200k_base`. Le géocodage et le change utilisent des réponses d’API réelles. Pour les sanctions, j’ai utilisé un exemple de test local de yente. Ces chiffres portent sur un seul résultat, avant que le client choisisse ce qu’il transmet au modèle.

| Outil | API directe (brut) | Outil MCP (minimisé) | Écart |
|-------|------------------:|-------------:|------:|
| Géocodage (BAN réel) | 220 | 66 | **−70 %** |
| Sanctions (`screen_entity`) | 183 | 87 | **−52 %** |
| Change (`fx_convert`, réel) | 29 | 60 | **+107 %** |

![Comparaison mesurée des tokens : géocodage −70 %, sanctions −52 %, change +107 %](/underwriting-data-tools/proof/tokens-table.png)

Pour le change, l’outil ajoute la source, l’horodatage et les champs typés à une réponse déjà courte. J’ai conservé ces informations pour que le souscripteur puisse vérifier la conversion. Pour le géocodage, le filtrage de la réponse économise 154 tokens. Une fonction Python pourrait réaliser le même filtrage.

### 3. La sécurité d'abord

<div class="card" data-label="Point clé">

**Principe de base : l'IA peut *proposer* une action, mais c'est un logiciel déterministe qui
*décide* si elle est autorisée.** Concrètement :

- tout est refusé par défaut (*deny-by-default*) ;
- les contrôles de sanctions produisent une **alerte pour un humain**, jamais une décision automatique ;
- le filtrage utilise des services locaux, les outils publics peuvent appeler des hôtes autorisés.

</div>

### 4. La conformité, à la bonne couche

Assurance = secteur régulé. Ce composant respecte le **RGPD** et la **lutte anti-blanchiment
(LCB-FT)**. L'*AI Act*, lui, s'applique aux agents qui *utiliseront* ces outils, pas à cette brique
technique, qui ne contient aucune IA.

## Résultats et mesures

Les tests du serveur vérifient les opérations exposées. Les tests de sécurité exercent aussi les refus. La mesure des tokens utilise séparément des réponses brutes et des résultats normalisés.

<figure class="chart"><b>Géocodage BAN · tokens de réponse</b>
<div>API<span><i style="width:100.0%"></i></span><strong>220</strong></div>
<div>MCP<span><i style="width:30.0%"></i></span><strong>66</strong></div>
<figcaption>Sur les réponses mesurées, le change passe au contraire de 29 à 60 tokens. Le coût de déclaration des outils et les appels au modèle sont exclus.</figcaption></figure>

[Consulter les chiffres](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/bench/direct-api-vs-mcp.md) · [Schéma des tests](#arch-evaluation)

### Pourquoi garder MCP si les outils consomment des tokens ?

Mon serveur expose huit outils en lecture seule. Grâce à MCP, plusieurs assistants partagent les mêmes contrats d’appel, contrôles d’autorisation et journaux d’audit. Si une API change, je peux corriger son adaptateur à un seul endroit. **MCP facilite la réutilisation. La quantité de données transmises au modèle détermine le coût en tokens.**

Je distingue trois sources de consommation.

| Que reçoit ou produit le modèle ? | Sur quoi puis-je agir ? |
| --- | --- |
| Noms, descriptions et schémas des arguments | Raccourcir les schémas et proposer uniquement les outils pertinents. |
| Résultats et état intermédiaire | Conserver les champs utiles et leurs sources. Éviter de transmettre deux fois le même résultat en texte et en données structurées. |
| Tours successifs et texte généré | Confier les séquences prévisibles au code applicatif. Compter aussi les nouvelles tentatives et le code généré. |

### Ce que l’assistant de devis envoie à chaque tour

Le client MCP peut découvrir les outils une seule fois par connexion. L’[adaptateur du modèle de Quote Assistant](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/src/quote_assistant/infrastructure/litellm_llm.py) transmet ensuite les définitions retenues à **chaque requête au modèle**. Il résume les champs vérifiés, non résolus ou manquants. Sans nom ni identifiant d’entreprise, la recherche d’entreprise reste indisponible.

Voici [les mesures obtenues](https://github.com/KanmegneTabouguie/quote-assistant/blob/main/bench/TOKENS.md) pour un devis qui exige au départ les cinq outils métier. Le seul raccourcissement des schémas a fait passer leur poids estimé de **778 à 486 tokens par tour**, soit une baisse de 38 %.

| Champs vérifiés | Outils métier proposés | Tokens estimés pour les schémas |
| ---: | ---: | ---: |
| 0 | 5 | 486 |
| 1 | 4 | 386 |
| 2 | 3 | 320 |
| 3 | 2 | 256 |
| 4 | 1 | 162 |
| 5 | 0 | 43 |

Les 43 derniers tokens décrivent l’action de fin. Ces estimations utilisent `o200k_base`. La consommation facturée par le fournisseur peut varier. Additionner ces valeurs aux tailles de réponses présentées plus haut mélangerait deux expériences distinctes.

### Cloudflare Code Mode et les limites du chargement initial

[Cloudflare estime](https://blog.cloudflare.com/code-mode-mcp/) que décrire séparément plus de 2 500 points d’accès de son API demanderait environ **1,17 million de tokens en entrée**. Son serveur MCP expose deux outils, `search()` et `execute()`, pour environ **1 000 tokens**. Le modèle découvre les opérations à la demande et écrit du JavaScript exécuté dans un Worker isolé. Une seule exécution peut parcourir plusieurs pages, enchaîner des requêtes et renvoyer un résultat compact.

Cette **baisse de 99,9 %** concerne les définitions d’outils de Cloudflare. Le coût total d’une tâche inclut aussi les résultats de recherche, le code généré et les tours suivants. Les chiffres de Cloudflare et mes mesures sur cinq outils correspondent à des charges de travail différentes.

**Avec huit outils, je garde les appels explicites.** Chaque opération reste facile à inspecter et à autoriser. Pour une séquence prévisible, je testerais d’abord une opération composée `verify_company()`. Python pourrait coordonner la recherche d’entreprise, l’identification de l’entité juridique et le filtrage, en vérifiant les droits et en journalisant chaque étape. L’application garderait la responsabilité des contrôles obligatoires.

### Quand passer à Code Mode ?

**Je garderais MCP et je changerais la façon dont le modèle l’utilise.** Il n’y a pas de seuil universel en nombre d’outils. Même avec huit outils, un essai se justifierait si une tâche renvoyait régulièrement de gros volumes de données intermédiaires au modèle.

| Ce que j’observe dans les traces | Ce que je testerais en premier |
| --- | --- |
| Les schémas inutilisés consomment plus de tokens en entrée que la demande et ses justificatifs réunis. | Charger les définitions pertinentes à la demande. |
| La même séquence d’appels se répète d’un devis à l’autre. | Regrouper ces appels dans une fonction Python testée. |
| Chaque requête dépend des résultats précédents et le modèle passe plusieurs tours à parcourir des pages, filtrer ou croiser des données. | Tester Code Mode sur ce parcours. |

Imaginons qu’un souscripteur vérifie les filiales d’un groupe dans plusieurs registres. Si le nombre de pages et les recherches complémentaires varient selon l’entreprise, un programme isolé pourrait collecter les fiches, rapprocher les identifiants et renvoyer uniquement les écarts avec leurs sources. Je mesurerais alors les tours de modèle et les tokens intermédiaires économisés.

**Je l’adopterais pour ce parcours uniquement si** des essais répétés montrent un gain face à la meilleure solution plus simple sur le coût par tâche réussie ou sur la latence au 95ᵉ percentile, sans baisse du taux de réussite ni de l’exactitude des citations. J’inclurais les coûts de génération du code, des relances et de l’environnement isolé. L’application doit toujours imposer les contrôles métier obligatoires, les limites réseau et d’exécution, les autorisations et la journalisation de chaque opération. Si un de ces contrôles échoue, je garde le parcours actuel.

<details><summary>Comment je comparerais six architectures</summary>

Je répéterais les mêmes scénarios avec le même modèle, les mêmes droits et les mêmes preuves attendues. Je comparerais l’intégration directe des API, MCP avec les schémas complets, MCP avec schémas réduits et filtrage, la découverte à la demande, les outils composés et Code Mode.

Pour calculer le **coût par tâche réussie**, je diviserais le coût de toutes les tentatives, échecs et relances compris, par le nombre de tâches satisfaisant les mêmes contrôles d’exactitude et de sécurité. Je publierais aussi le taux de réussite, les tokens en entrée et en sortie, les tours du modèle, les appels aux outils et la latence. Cette comparaison reste à mener. Je n’ai pas testé Code Mode sur ce serveur.

</details>

## Sécurité et supervision

Le contrôle associe outil et permission. Les requêtes publiques sont limitées à des destinations HTTPS autorisées. Une alerte de filtrage appelle une revue humaine.

[Explorer les contrôles](#arch-security)

## Observabilité

Pour diagnostiquer un refus, je consulte la décision, le résultat et la durée dans le journal JSON sur stderr. Une empreinte SHA-256 permet de comparer les arguments sans écrire leur contenu brut dans cet événement.

[Implémentation](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/src/underwriting_tools/security/pipeline.py)

## Tests et intégration continue

La CI vérifie aussi le typage et le style. Deux workflows distincts couvrent la sécurité et la chaîne de dépendances. Ces tests vérifient le serveur sans demander à un modèle de choisir les outils.

[GitHub Actions](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/.github/workflows/ci.yml) · [Tests](https://github.com/KanmegneTabouguie/underwriting-data-tools/blob/main/tests/security/test_pipeline.py)

<details><summary>Reproduire le test hors ligne</summary>

<div data-file="tests/security/test_pipeline.py">

```bash
uv run pytest -q tests/security/test_pipeline.py
```

</div>

</details>

### Comment c'est construit (sans jargon)

Comme un vrai logiciel d'entreprise, pas une démo :

- une architecture claire et testable (*hexagonale*) ;
- plus de **100 tests automatisés** qui tournent à chaque modification ;
- une intégration continue : qualité du code, typage, tests, scan de sécurité, inventaire des dépendances ;
- des décisions documentées et vérifiées dans le code.

![La suite de tests : 106 tests passent](/underwriting-data-tools/proof/tests-terminal.png)

## Ce que j'en retire

La différence entre « savoir appeler une IA » et **ingénieur IA**, c'est tout ce qu'il y a autour :
qui a le droit de faire quoi, quelles données, à quel coût, avec quelles preuves, et comment contenir
un agent manipulé. C'est là que convergent l'IA, le génie logiciel, la cybersécurité et le FinOps.

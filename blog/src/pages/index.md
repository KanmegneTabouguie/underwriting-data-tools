---
layout: ../layouts/Post.astro
title: "Donner à un agent IA des outils qu'il peut vraiment utiliser"
description: "Un serveur MCP pour l'assurance, expliqué simplement : accès sûr, économe et fiable à des données (adresses, entreprises, sanctions)."
---

<p class="tag">Ingénierie IA</p> <p class="tag">Assurance</p>

# Donner à un agent IA des outils qu'il peut vraiment utiliser

<p class="lead">J'ai construit un « serveur MCP » : un pont entre un agent IA et le monde réel
(adresses, entreprises, sanctions). Voici pourquoi ce n'est pas juste « brancher une API »,
expliqué simplement, pour tout le monde.</p>

## Le problème, en une phrase

Un agent IA sait **parler**, mais il ne sait rien **faire** tout seul. Pour aider un assureur,
il doit pouvoir vérifier une adresse, retrouver une entreprise, ou contrôler si un client figure
sur une liste de sanctions. Il a donc besoin d'**outils**.

## C'est quoi un « serveur MCP » ?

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

<div class="card">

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

<div class="card">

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

Une IA facture au *token* (morceau de texte) : plus le contexte est gros, plus ça coûte. J'ai
**mesuré** la réponse brute d'une API publique contre la réponse minimisée renvoyée par l'outil
(tokenizer `o200k_base`, vraies réponses) :

| Outil | API directe (brut) | Outil MCP (minimisé) | Écart |
|-------|------------------:|-------------:|------:|
| Géocodage (BAN réel) | 220 | 66 | **−70 %** |
| Sanctions (`screen_entity`) | 183 | 87 | **−52 %** |
| Change (`fx_convert`, réel) | 29 | 60 | **+107 %** |

![Comparaison mesurée des tokens : géocodage −70 %, sanctions −52 %, change +107 %](/underwriting-data-tools/proof/tokens-table.png)

Honnêteté : ça n'économise que si la donnée brute est volumineuse. Pour le géocodage et les
sanctions, l'agent ne voit que les champs utiles et le gain est net. Pour le change, l'API est
déjà minuscule et notre résultat ajoute la provenance (source, horodatage) : là, la vraie valeur
n'est pas le coût mais la **fiabilité** et le **déterminisme**.

### 3. La sécurité d'abord

<div class="card">

**Principe de base : l'IA peut *proposer* une action, mais c'est un logiciel déterministe qui
*décide* si elle est autorisée.** Concrètement :

- tout est refusé par défaut (*deny-by-default*) ;
- les contrôles de sanctions produisent une **alerte pour un humain**, jamais une décision automatique ;
- les données personnelles ne quittent pas la machine (RGPD).

</div>

### 4. La conformité, à la bonne couche

Assurance = secteur régulé. Ce composant respecte le **RGPD** et la **lutte anti-blanchiment
(LCB-FT)**. L'*AI Act*, lui, s'applique aux agents qui *utiliseront* ces outils, pas à cette brique
technique, qui ne contient aucune IA.

## Comment c'est construit (sans jargon)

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

**Prochaine étape :** un agent qui utilise réellement ces outils.

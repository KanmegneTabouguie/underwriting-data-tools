---
layout: ../layouts/Post.astro
title: "Donner à un agent IA des outils qu'il peut vraiment utiliser"
description: "Un serveur MCP pour l'assurance, expliqué simplement : accès sûr, économe et fiable à des données (adresses, entreprises, sanctions)."
---

<p class="tag">Ingénierie IA</p> <p class="tag">Assurance</p>

# Donner à un agent IA des outils qu'il peut vraiment utiliser

<p class="lead">J'ai construit un « serveur MCP » : un pont entre un agent IA et le monde réel
(adresses, entreprises, sanctions). Voici pourquoi ce n'est pas juste « brancher une API » —
expliqué simplement, pour tout le monde.</p>

## Le problème, en une phrase

Un agent IA sait **parler**, mais il ne sait rien **faire** tout seul. Pour aider un assureur,
il doit pouvoir vérifier une adresse, retrouver une entreprise, ou contrôler si un client figure
sur une liste de sanctions. Il a donc besoin d'**outils**.

## C'est quoi un « serveur MCP » ?

MCP (*Model Context Protocol*) est une façon standard de donner des outils à un agent IA.

> Imaginez une prise électrique universelle : n'importe quel agent peut s'y brancher et utiliser
> les mêmes outils, sans câblage sur mesure.

Mon serveur expose **8 outils** pour l'assurance :

- **Géocoder** une adresse française (où se situe le risque ?)
- **Retrouver** une entreprise par nom ou numéro SIREN
- **Estimer** l'exposition météo (inondation, tempête, chaleur)
- **Convertir** un montant entre devises
- **Lister** les jours fériés d'un pays
- **Contrôler** sanctions & personnes politiquement exposées (PEP)
- **Identifier** une entité juridique (code LEI) et sa maison mère
- **Détecter** la presse négative (*adverse media*)

## Pourquoi ce n'est pas juste « brancher une API »

### 1. Les API parlent « humain », pas « IA »

Une API classique renvoie de longues réponses techniques, pensées pour des développeurs. Donner
ça brut à une IA, c'est cher et source d'erreurs. Mon serveur **traduit** ces réponses en données
propres, typées et minimales — exactement ce dont l'agent a besoin, et rien de plus.

### 2. Économiser des « tokens » (donc de l'argent)

Une IA facture au *token* (morceau de texte) : plus le contexte est gros, plus ça coûte. J'ai
**mesuré** : en ne renvoyant qu'une seule représentation du résultat au lieu de deux, on divise par
deux le coût de la réponse. Honnêteté : ça n'économise que si la donnée brute est volumineuse — pour
une API déjà minuscule, la vraie valeur est la fiabilité, pas le coût.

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
(LCB-FT)**. L'*AI Act*, lui, s'applique aux agents qui *utiliseront* ces outils — pas à cette brique
technique, qui ne contient aucune IA.

## Comment c'est construit (sans jargon)

Comme un vrai logiciel d'entreprise, pas une démo :

- une architecture claire et testable (*hexagonale*) ;
- plus de **100 tests automatisés** qui tournent à chaque modification ;
- une intégration continue : qualité du code, typage, tests, scan de sécurité, inventaire des dépendances ;
- des décisions documentées et vérifiées dans le code.

## Ce que j'en retire

La différence entre « savoir appeler une IA » et **ingénieur IA**, c'est tout ce qu'il y a autour :
qui a le droit de faire quoi, quelles données, à quel coût, avec quelles preuves, et comment contenir
un agent manipulé. C'est là que convergent l'IA, le génie logiciel, la cybersécurité et le FinOps.

**Prochaine étape :** un agent qui utilise réellement ces outils.

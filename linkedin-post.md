# Post LinkedIn (à copier)

> Remplace [LIEN] par : https://kanmegnetabouguie.github.io/underwriting-data-tools/

---

Un agent IA sait parler. Mais il ne sait rien faire tout seul.

Pour qu'il aide vraiment un assureur — vérifier une adresse, retrouver une entreprise, contrôler une liste de sanctions — il lui faut des outils fiables, sûrs et économes.

J'ai construit mon premier « serveur MCP » : un pont entre un agent IA et le monde réel. 8 outils pour l'assurance (géocodage, entreprises, sanctions/PEP, change, presse négative…).

La vraie leçon : ingénieur IA, ce n'est pas « brancher une API ». Tout ce qui compte est autour.

Sécurité : l'IA propose, un logiciel déterministe décide. Refus par défaut, zéro décision automatique sur le screening (une alerte part toujours vers un humain).

Coût : j'ai mesuré les tokens — une seule représentation du résultat au lieu de deux, et le coût de la réponse est divisé par deux.

Conformité : RGPD et LCB-FT à la bonne couche (l'AI Act, lui, vise les agents qui utilisent l'outil).

Qualité : architecture hexagonale, plus de 100 tests, CI/CD, scan de sécurité, inventaire des dépendances (SBOM).

Réutilisable : on écrit l'intégration une seule fois, et tous les agents (et tous les modèles : Claude, GPT, Mistral…) l'utilisent. Fini de recopier le même code partout — et on sécurise une seule porte, pas dix.

Le tout en public et open source. Prochaine étape : un agent qui utilise réellement ces outils.

J'explique tout, simplement, ici : [LIEN]

#IngénierieIA #IA #MCP #Assurance #Python #DevSecOps #RGPD #OpenSource

# Post LinkedIn (à copier)

> Remplace [LIEN] par : https://kanmegnetabouguie.github.io/underwriting-data-tools/

---

🤖 Un agent IA sait parler. Mais il ne sait rien FAIRE tout seul.

Pour qu'il aide vraiment un assureur — vérifier une adresse, retrouver une entreprise, contrôler une liste de sanctions — il lui faut des outils fiables, sûrs et économes.

J'ai construit mon premier « serveur MCP » : un pont entre un agent IA et le monde réel. 8 outils pour l'assurance (géocodage, entreprises, sanctions/PEP, change, presse négative…).

La vraie leçon ? 𝗜𝗻𝗴𝗲́𝗻𝗶𝗲𝘂𝗿 𝗜𝗔 ≠ « 𝗯𝗿𝗮𝗻𝗰𝗵𝗲𝗿 𝘂𝗻𝗲 𝗔𝗣𝗜 ». Tout ce qui compte est AUTOUR :

🔒 Sécurité : l'IA *propose*, un logiciel déterministe *décide*. Refus par défaut, zéro décision automatique sur le screening (une alerte → un humain).
💰 Coût : j'ai *mesuré* les tokens — une seule représentation du résultat = coût divisé par 2.
⚖️ Conformité : RGPD + LCB-FT à la bonne couche (l'AI Act, lui, vise les agents qui utilisent l'outil).
🏗️ Qualité : architecture hexagonale, 100+ tests, CI/CD, scan de sécurité, SBOM.
♻️ Réutilisable : on écrit l'intégration UNE fois, tous les agents (et tous les modèles : Claude, GPT, Mistral…) l'utilisent. Fini de recopier le même code partout — et on sécurise une seule porte, pas dix.

Le tout en public et open source. Prochaine étape : un agent qui utilise réellement ces outils.

👉 J'explique tout, simplement, ici : [LIEN]

#IngénierieIA #IA #MCP #Assurance #Python #DevSecOps #RGPD #OpenSource

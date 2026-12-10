import rss from '@astrojs/rss';

// Single-post feed for the underwriting-data-tools article. Consumed by the
// portfolio (kanmegne.com/en/blog), which aggregates this feed alongside others
// and renders each <item> as a card linking back to the full post here.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      "Notes d'ingénierie : IA, génie logiciel, sécurité et plateforme, expliquées simplement.",
    site: context.site,
    items: [
      {
        title: "Donner à un agent IA des outils qu'il peut vraiment utiliser",
        description:
          "Un serveur MCP pour l'assurance, expliqué simplement : accès sûr, économe et fiable à des données (adresses, entreprises, sanctions). Pourquoi MCP paie à l'échelle (N outils x M agents devient N + M), et pourquoi ce n'est pas juste brancher une API.",
        pubDate: new Date('2026-11-29'),
        link: '/underwriting-data-tools/',
        categories: ['mcp', 'ai', 'insurance', 'python', 'security'],
        content: `
          <p>Un agent IA sait parler, mais il ne sait rien faire tout seul. Pour aider
          un assureur, il doit pouvoir verifier une adresse, retrouver une entreprise ou
          controler une liste de sanctions. J'ai construit un serveur MCP qui expose 8 outils
          pour l'assurance, chacun adosse a une source publique officielle.</p>
          <p>Le vrai interet de MCP n'est pas l'economie de tokens sur un appel : c'est un gain
          combinatoire qui apparait a l'echelle. Sans MCP, le cout d'integration est N outils fois
          M agents (voire fois K modeles). Avec MCP, c'est N plus M : chaque outil est ecrit une
          seule fois et tous les agents et modeles s'y branchent via le meme contrat standard.
          Pour une organisation avec beaucoup d'outils qui veut un systeme multi-agents, il devient
          la fondation.</p>
          <p>Ce n'est pas juste brancher une API : les API parlent humain pas IA, il faut minimiser
          les reponses (geocodage -70 pour cent de tokens, sanctions -52 pour cent), placer la
          securite au bon endroit (l'IA propose, un logiciel deterministe decide, refus par defaut,
          alerte pour un humain sur le screening), et la conformite RGPD et LCB-FT a la bonne couche.
          Le tout est public et open source : architecture hexagonale, plus de 100 tests, CI/CD,
          scan de securite et inventaire des dependances.</p>
        `,
      },
    ],
  });
}

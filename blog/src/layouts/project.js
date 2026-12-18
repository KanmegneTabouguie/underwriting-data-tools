export const project = {
  fr: {
    info: [
      [
        'Système',
        'Le client démarre un processus local et communique sur stdio. Les outils de risque interrogent des hôtes autorisés. Le filtrage sensible dépend de services locaux activés séparément. Le cache Redis est facultatif.',
        'src/underwriting_tools/mcp_server/server.py',
      ],
      [
        'Ports et adaptateurs',
        'Chaque colonne relie un adaptateur à son interface. Le domaine reste indépendant des services externes.',
        'src/underwriting_tools/application/ports.py',
      ],
      [
        'Parcours',
        'Sélectionnez une étape. Un appel autorisé passe par ces quatre étapes. Une erreur de permission ou de validation interrompt le parcours.',
        'src/underwriting_tools/security/pipeline.py',
      ],
      [
        'Séquence',
        'Exemple sans réponse en cache. Les contrôles précèdent l’appel réseau. La réponse finale porte une source et peut être mise en forme selon le client.',
        'src/underwriting_tools/tools/geocode.py',
      ],
      [
        'Évaluation',
        'Les tests du serveur vérifient les opérations exposées. Les tests de sécurité exercent aussi les refus. La mesure des tokens utilise séparément des réponses brutes et des résultats normalisés.',
        'tests/security/test_pipeline.py',
      ],
      [
        'Sécurité',
        'Le contrôle associe outil et permission. Les requêtes publiques sont limitées à des destinations HTTPS autorisées. Une alerte de filtrage appelle une revue humaine.',
        'src/underwriting_tools/security/pipeline.py',
      ],
    ],
    steps: [
      [
        'authorize',
        'Le principal local doit disposer de la permission de lecture et de l’outil demandé. Une opération inconnue est refusée.',
        'src/underwriting_tools/security/authz.py',
      ],
      [
        'validate',
        'Le serveur contrôle la taille et la structure des arguments avant de lancer un appel limité en durée.',
        'src/underwriting_tools/security/pipeline.py',
      ],
      [
        'geocode_address',
        'Pour cette adresse, l’outil délègue la recherche à l’adaptateur BAN. Un échec ne fournit aucune coordonnée de substitution.',
        'src/underwriting_tools/tools/geocode.py',
      ],
      [
        'render',
        'Le schéma de sortie filtre la réponse. Le serveur peut livrer le résultat structuré, du texte ou les deux.',
        'src/underwriting_tools/security/pipeline.py',
      ],
    ],
    stats: [
      ['8', 'Outils déclarés'],
      ['2', 'Permissions de lecture'],
      ['5', 'Appels simultanés maximum'],
      ['−70%', 'Tokens sur un géocodage'],
    ],
    tags: ['Python', 'MCP', 'stdio', 'Pydantic', 'Redis'],
    translated: false,
    system: [
      'Client MCP',
      'Underwriting Tools',
      'API publiques',
      'Redis',
      'yente / GDELT',
    ],
    flow: 'Appel MCP en lecture seule',
    ports: [
      ['HttpPort', 'ResilientHttpClient', 'BAN · Frankfurter'],
      ['Cache', 'RedisCache', 'NullCache'],
      ['ScreeningPort', 'YenteAdapter', 'screen_entity'],
    ],
    hero: 'MCP',
    domain: 'Geocode · FX · Screening',
    core: 'SecurityPipeline → tools',
    security: [
      'Principal stdio',
      'Outil + permission',
      'Arguments typés',
      'Sortie filtrée',
    ],
    ev: [
      'Contrat MCP',
      'Sécurité',
      'test_mcp_server',
      'tools/list',
      'tools/call',
      'test_pipeline',
      'permission_denied',
      'timeout',
    ],
    seq: [
      'Client',
      'MCP',
      'BAN',
      'tools/call',
      'geocode_address',
      'Résultat brut',
      'Champs validés',
    ],
    brief:
      'Un agent a besoin de coordonnées fiables, pas de tout le contenu d’une réponse HTTP. Je valide chaque appel, puis je limite la réponse aux champs utiles et à leur provenance. Sur une petite réponse de change, ce contrat peut même coûter plus de tokens.',
    subtitle:
      'Huit outils en lecture seule pour interroger des sources externes et contrôler les réponses.',
    evidence: 'bench/direct-api-vs-mcp.md',
    proof: 'tool-output',
  },
  en: {
    info: [
      [
        'System',
        'The client starts a local process and communicates over stdio. Risk tools use approved hosts. Sensitive screening depends on separately enabled local services. Redis caching is optional.',
        'src/underwriting_tools/mcp_server/server.py',
      ],
      [
        'Ports and adapters',
        'Each column connects an adapter with its interface. Domain rules stay independent of external services.',
        'src/underwriting_tools/application/ports.py',
      ],
      [
        'Workflow',
        'Select a stage. An authorized call goes through these four stages. Permission or validation errors stop it early.',
        'src/underwriting_tools/security/pipeline.py',
      ],
      [
        'Sequence',
        'Example on a cache miss. Checks precede the network request. The final response includes its source and can be formatted for the client.',
        'src/underwriting_tools/tools/geocode.py',
      ],
      [
        'Evaluation',
        'Server tests check the exposed operations. Security tests also exercise denial paths. The token comparison separately measures raw payloads and normalized results.',
        'tests/security/test_pipeline.py',
      ],
      [
        'Security',
        'Access checks bind a tool to a scope. Public requests are restricted to approved HTTPS destinations. A screening alert calls for human review.',
        'src/underwriting_tools/security/pipeline.py',
      ],
    ],
    steps: [
      [
        'authorize',
        'The local principal needs the read scope and access to the named tool. Unknown operations are denied.',
        'src/underwriting_tools/security/authz.py',
      ],
      [
        'validate',
        'The server checks the size and shape of arguments before starting a time-limited call.',
        'src/underwriting_tools/security/pipeline.py',
      ],
      [
        'geocode_address',
        'For this address the tool delegates lookup to the BAN adapter. Failure produces no substitute coordinates.',
        'src/underwriting_tools/tools/geocode.py',
      ],
      [
        'render',
        'The output schema filters the response. The server can return structured data, text or both.',
        'src/underwriting_tools/security/pipeline.py',
      ],
    ],
    stats: [
      ['8', 'Registered tools'],
      ['2', 'Read scopes'],
      ['5', 'Concurrent call limit'],
      ['−70%', 'Tokens on one geocode'],
    ],
    tags: ['Python', 'MCP', 'stdio', 'Pydantic', 'Redis'],
    translated: false,
    system: [
      'MCP client',
      'Underwriting Tools',
      'Public APIs',
      'Redis',
      'yente / GDELT',
    ],
    flow: 'Read-only MCP call',
    ports: [
      ['HttpPort', 'ResilientHttpClient', 'BAN · Frankfurter'],
      ['Cache', 'RedisCache', 'NullCache'],
      ['ScreeningPort', 'YenteAdapter', 'screen_entity'],
    ],
    hero: 'MCP',
    domain: 'Geocode · FX · Screening',
    core: 'SecurityPipeline → tools',
    security: [
      'Principal stdio',
      'Tool + scope',
      'Typed inputs',
      'Filtered output',
    ],
    ev: [
      'MCP contract',
      'Security',
      'test_mcp_server',
      'tools/list',
      'tools/call',
      'test_pipeline',
      'permission_denied',
      'timeout',
    ],
    seq: [
      'Client',
      'MCP',
      'BAN',
      'tools/call',
      'geocode_address',
      'Raw result',
      'Validated fields',
    ],
    brief:
      'An agent needs coordinates and a source. I check each call and return only the useful fields with their provenance. For a small FX payload that contract can actually increase token usage.',
    subtitle:
      'Eight read-only tools for querying external sources and checking their responses.',
    evidence: 'bench/direct-api-vs-mcp.md',
    proof: 'tool-output',
  },
}

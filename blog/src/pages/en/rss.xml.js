import rss from '@astrojs/rss';

// English feed for the underwriting-data-tools article. Consumed by the
// portfolio (kanmegne.com/en/blog) for its English locale; links back to the
// English post. The French feed lives at /rss.xml.
export function GET(context) {
  return rss({
    title: 'Andre Kanmegne — Engineering notes',
    description:
      'Engineering notes: AI, software engineering, security and platform, explained simply.',
    site: context.site,
    items: [
      {
        title: 'Giving an AI agent tools it can actually use',
        description:
          'An MCP server for insurance, explained simply: safe, cheap and reliable access to data (addresses, companies, sanctions). Why MCP pays off at scale (N tools x M agents becomes N + M), and why it is not just plugging in an API.',
        pubDate: new Date('2026-11-29'),
        link: '/underwriting-data-tools/en/',
        categories: ['mcp', 'ai', 'insurance', 'python', 'security'],
        content: `
          <p>An AI agent can talk, but it cannot do anything on its own. To help an insurer, it has
          to verify an address, find a company or screen a sanctions list. I built an MCP server that
          exposes 8 tools for insurance, each backed by an official public source.</p>
          <p>The real value of MCP is not saving tokens on a single call: it is a combinatorial gain
          that appears at scale. Without MCP, the integration cost is N tools times M agents (even
          times K models). With MCP, it is N plus M: each tool is written once and all agents and
          models plug into it through the same standard contract. For an organization with many tools
          that wants a multi-agent system, it becomes the foundation.</p>
          <p>It is not just plugging in an API: APIs speak human not AI, so responses must be
          minimized (geocoding -70 percent of tokens, sanctions -52 percent), security must sit at the
          right layer (the AI proposes, deterministic software decides, deny by default, an alert for a
          human on screening), and GDPR and AML compliance at the right layer. Everything is public and
          open source: hexagonal architecture, more than 100 tests, CI/CD, security scanning and a
          dependency inventory.</p>
        `,
      },
    ],
  });
}

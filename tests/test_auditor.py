from bs4 import BeautifulSoup
from geo_auditor.auditor import extract_schema_types, parse_robots_for_bots


def test_parse_robots_blocks_gptbot():
    robots = """
    User-agent: GPTBot
    Disallow: /

    User-agent: *
    Allow: /
    """
    results = parse_robots_for_bots(robots, ["GPTBot", "ClaudeBot"])
    by_name = {r.bot_name: r for r in results}

    assert by_name["GPTBot"].allowed is False
    assert by_name["ClaudeBot"].allowed is True


def test_extract_schema_types_graph():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@graph": [
        {"@type": "Organization", "name": "Acme"},
        {"@type": "WebSite", "name": "Acme Site"}
      ]
    }
    </script>
    </head><body></body></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    count, types = extract_schema_types(soup)
    assert count == 1
    assert types == ["Organization", "WebSite"]

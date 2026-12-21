#!/usr/bin/env python3
"""Gera SVGs locais de GitHub Analytics (PT-BR e EN) para GabrielalvesOpsec."""
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "GabrielalvesOpsec")
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "analytics"
OUT_DIR.mkdir(parents=True, exist_ok=True)

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_graphql():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "GabrielalvesOpsec-Analytics",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))["data"]["user"]

    gh_bin = os.environ.get("GH_BIN", "gh")
    if not Path(gh_bin).exists() and Path.home().joinpath(".local/bin/gh").exists():
        gh_bin = str(Path.home() / ".local/bin/gh")
    res = subprocess.run(
        [gh_bin, "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={USERNAME}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout)["data"]["user"]


def render_stats_svg(data, lang="pt"):
    repos_count = data["repositories"]["totalCount"]
    followers = data["followers"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in data["repositories"]["nodes"])
    total_contribs = data["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    lang_totals = {}
    lang_colors = {}
    for repo in data["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
            lang_colors[name] = edge["node"]["color"] or "#10B981"

    top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:4]
    total_bytes = sum(v for _, v in top_langs) or 1

    if lang == "pt":
        title = "ESTATÍSTICAS GITHUB"
        l_repos = "Repositórios Públicos"
        l_contribs = "Contribuições (12 meses)"
        l_stars = "Estrelas Recebidas"
        l_followers = "Seguidores"
        l_langs = "Principais Linguagens"
    else:
        title = "GITHUB OVERVIEW"
        l_repos = "Public Repositories"
        l_contribs = "Contributions (12 mo)"
        l_stars = "Total Stars"
        l_followers = "Followers"
        l_langs = "Top Languages"

    bar_x = 24
    bar_w = 432
    bar_parts = []
    legend_parts = []
    cur_x = bar_x
    for idx, (lname, lsize) in enumerate(top_langs):
        pct = (lsize / total_bytes) * 100
        seg_w = max(6.0, (lsize / total_bytes) * bar_w)
        if idx == len(top_langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        color = lang_colors.get(lname, "#10B981")
        bar_parts.append(
            f'<rect x="{cur_x:.1f}" y="152" width="{seg_w:.1f}" height="8" rx="2" fill="{color}"/>'
        )
        cur_x += seg_w + 1.5
        lx = 24 + (idx * 110)
        legend_parts.append(
            f'<circle cx="{lx + 4}" cy="176" r="4" fill="{color}"/>'
            f'<text x="{lx + 13}" y="180" fill="#CBD5E1" font-family="\'Inter\',system-ui,sans-serif" font-size="11">{lname} {pct:.0f}%</text>'
        )

    return f'''<svg width="480" height="205" viewBox="0 0 480 205" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <defs>
    <linearGradient id="bgS" x1="0" y1="0" x2="480" y2="205" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#090E1A"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <linearGradient id="accS" x1="0" y1="0" x2="480" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#10B981"/>
      <stop offset="100%" stop-color="#06B6D4"/>
    </linearGradient>
  </defs>
  <rect width="480" height="205" rx="12" fill="url(#bgS)" stroke="#1E293B" stroke-width="1.5"/>
  <rect x="1" y="1" width="478" height="3" rx="1.5" fill="url(#accS)"/>
  <circle cx="28" cy="28" r="4" fill="#10B981"/>
  <text x="40" y="32" fill="#10B981" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="11.5" font-weight="600" letter-spacing="1.4">{title}</text>
  <text x="456" y="32" text-anchor="end" fill="#64748B" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="10.5">@{USERNAME}</text>
  <line x1="24" y1="46" x2="456" y2="46" stroke="#1E293B" stroke-width="1"/>

  <g transform="translate(24, 60)">
    <rect x="0" y="0" width="208" height="58" rx="8" fill="#0B1324" stroke="#1E293B"/>
    <text x="14" y="23" fill="#94A3B8" font-family="\'Inter\',system-ui,sans-serif" font-size="11">{l_contribs}</text>
    <text x="14" y="46" fill="#F8FAFC" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="20" font-weight="700">{total_contribs}</text>

    <rect x="224" y="0" width="208" height="58" rx="8" fill="#0B1324" stroke="#1E293B"/>
    <text x="238" y="23" fill="#94A3B8" font-family="\'Inter\',system-ui,sans-serif" font-size="11">{l_repos} · {l_followers}</text>
    <text x="238" y="46" fill="#22D3EE" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="20" font-weight="700">{repos_count} <tspan fill="#64748B" font-size="14">/</tspan> <tspan fill="#6EE7B7">{followers}</tspan> <tspan fill="#64748B" font-size="11">({stars}★)</tspan></text>
  </g>

  <text x="24" y="142" fill="#94A3B8" font-family="\'Inter\',system-ui,sans-serif" font-size="11" font-weight="600">{l_langs}</text>
  {"".join(bar_parts)}
  {"".join(legend_parts)}
</svg>
'''


def render_activity_svg(data, lang="pt"):
    weeks = data["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]][-31:]
    counts = [d["contributionCount"] for d in days]
    max_c = max(counts) if counts and max(counts) > 0 else 1
    total_31 = sum(counts)
    active_days = sum(1 for c in counts if c > 0)

    if lang == "pt":
        title = "ATIVIDADE (ÚLTIMOS 31 DIAS)"
        subtitle = f"{total_31} contribuições · {active_days} dias ativos"
        updated = datetime.now(timezone.utc).strftime("Atualizado %d/%m/%Y")
    else:
        title = "ACTIVITY (LAST 31 DAYS)"
        subtitle = f"{total_31} contributions · {active_days} active days"
        updated = datetime.now(timezone.utc).strftime("Updated %Y-%m-%d")

    chart_x = 24
    chart_y = 66
    chart_h = 92
    n = len(days) or 1
    step = 432 / n
    bar_w = max(5.0, step - 4.0)

    bars = []
    for i, day in enumerate(days):
        c = day["contributionCount"]
        h = max(4.0, (c / max_c) * chart_h) if c > 0 else 3.0
        x = chart_x + i * step
        y = chart_y + (chart_h - h)
        fill = "#10B981" if c >= max(2, max_c * 0.6) else ("#06B6D4" if c > 0 else "#1E293B")
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="2.5" fill="{fill}">'
            f'<title>{day["date"]}: {c}</title></rect>'
        )

    start_lbl = days[0]["date"][5:] if days else ""
    mid_lbl = days[len(days) // 2]["date"][5:] if days else ""
    end_lbl = days[-1]["date"][5:] if days else ""

    return f'''<svg width="480" height="205" viewBox="0 0 480 205" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">
  <defs>
    <linearGradient id="bgA" x1="0" y1="0" x2="480" y2="205" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#090E1A"/>
      <stop offset="100%" stop-color="#0F172A"/>
    </linearGradient>
    <linearGradient id="accA" x1="0" y1="0" x2="480" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#06B6D4"/>
      <stop offset="100%" stop-color="#10B981"/>
    </linearGradient>
  </defs>
  <rect width="480" height="205" rx="12" fill="url(#bgA)" stroke="#1E293B" stroke-width="1.5"/>
  <rect x="1" y="1" width="478" height="3" rx="1.5" fill="url(#accA)"/>
  <circle cx="28" cy="28" r="4" fill="#22D3EE"/>
  <text x="40" y="32" fill="#22D3EE" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="11.5" font-weight="600" letter-spacing="1.2">{title}</text>
  <text x="456" y="32" text-anchor="end" fill="#64748B" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="10">{updated}</text>
  <line x1="24" y1="46" x2="456" y2="46" stroke="#1E293B" stroke-width="1"/>

  <line x1="24" y1="96" x2="456" y2="96" stroke="#1E293B" stroke-dasharray="3 3" stroke-width="0.8"/>
  <line x1="24" y1="128" x2="456" y2="128" stroke="#1E293B" stroke-dasharray="3 3" stroke-width="0.8"/>
  {"".join(bars)}
  <line x1="24" y1="160" x2="456" y2="160" stroke="#1E293B" stroke-width="1"/>

  <text x="24" y="176" fill="#64748B" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="10">{start_lbl}</text>
  <text x="240" y="176" text-anchor="middle" fill="#64748B" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="10">{mid_lbl}</text>
  <text x="456" y="176" text-anchor="end" fill="#64748B" font-family="\'JetBrains Mono\',ui-monospace,monospace" font-size="10">{end_lbl}</text>
  <text x="240" y="194" text-anchor="middle" fill="#CBD5E1" font-family="\'Inter\',system-ui,sans-serif" font-size="11">{subtitle}</text>
</svg>
'''


def main():
    data = fetch_graphql()
    (OUT_DIR / "stats.svg").write_text(render_stats_svg(data, "pt"), encoding="utf-8")
    (OUT_DIR / "activity.svg").write_text(render_activity_svg(data, "pt"), encoding="utf-8")
    (OUT_DIR / "stats-en.svg").write_text(render_stats_svg(data, "en"), encoding="utf-8")
    (OUT_DIR / "activity-en.svg").write_text(render_activity_svg(data, "en"), encoding="utf-8")
    print("Analytics SVGs generated successfully.")


if __name__ == "__main__":
    main()

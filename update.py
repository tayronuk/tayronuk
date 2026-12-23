"""Write the project list in README.md and repos.json from the public repos.

The order and the hidden repos come from projects.json. New repos are added
at the end by themselves.
"""
import json
import os
import re
import urllib.request

USER = "tayronuk"
FIELDS = ("name", "html_url", "description", "language", "stargazers_count", "size", "fork", "archived")


def fetch():
    request = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100",
        headers={"Accept": "application/vnd.github+json", "User-Agent": USER},
    )
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(request, timeout=30) as response:
        return [r for r in json.load(response) if not r["private"]]


def choose(repos, config):
    order = [name.lower() for name in config["order"]]
    hide = {name.lower() for name in config["hide"]}
    shown = [r for r in repos if r["name"].lower() not in hide and not r["fork"] and not r["archived"]]

    def rank(repo):
        name = repo["name"].lower()
        return (order.index(name) if name in order else len(order), -repo["size"])

    return sorted(shown, key=rank)


def table(repos):
    lines = ["| Project | What it is | Language |", "|---|---|---|"]
    for r in repos:
        text = (r["description"] or "").replace("|", "\\|")
        lines.append(f"| [{r['name']}]({r['html_url']}) | {text} | {r['language'] or ''} |")
    return "\n".join(lines)


def main():
    with open("projects.json", encoding="utf-8") as file:
        config = json.load(file)
    repos = choose(fetch(), config)
    if not repos:
        raise SystemExit("no repos found, README left as it is")

    with open("repos.json", "w", encoding="utf-8", newline="\n") as file:
        json.dump([{k: r[k] for k in FIELDS} for r in repos], file, ensure_ascii=False, indent=1)
        file.write("\n")

    with open("README.md", encoding="utf-8") as file:
        readme = file.read()
    block = f"<!-- projects -->\n{table(repos)}\n<!-- /projects -->"
    readme, count = re.subn(r"<!-- projects -->.*?<!-- /projects -->", lambda _: block, readme, flags=re.S)
    if count != 1:
        raise SystemExit("project markers not found in README.md")
    with open("README.md", "w", encoding="utf-8", newline="\n") as file:
        file.write(readme)


if __name__ == "__main__":
    main()

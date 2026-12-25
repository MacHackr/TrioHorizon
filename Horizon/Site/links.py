"""Offline checks for project links, pinned code citations and statically referenced assets."""
from collections import Counter
import configparser
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
PROJECT = "MacHackr/TrioHorizon"
BASE = "3491b2b12894cabc5701f9b036be00e25c685485"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True)


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, name, attrs):
        for key, value in attrs:
            if key == "id":
                if value in self.ids:
                    raise ValueError(f"duplicate id {value}")
                self.ids.add(value)
            if key in ("href", "src"):
                if name != "a" and (urlsplit(value).netloc or urlsplit(value).scheme):
                    raise ValueError(f"remote dependency {value}")
                self.urls.append(value)
            if key in ("aria-controls", "aria-describedby", "aria-labelledby", "for"):
                self.urls.extend("#" + item for item in value.split())


def module_sources():
    config = configparser.ConfigParser()
    config.read(ROOT / ".gitmodules")
    mapping = {}
    for section in config.values():
        if "path" in section:
            repo = section["url"].removeprefix("https://github.com/").removesuffix(".git")
            mapping[repo] = ROOT / section["path"]
    return mapping


@lru_cache(maxsize=None)
def pinned(root, ref, path):
    if not re.fullmatch(r"[a-f0-9]{7,40}", ref):
        raise ValueError(f"unpinned revision {ref}")
    if root != ROOT:
        commit = git(ROOT, "rev-parse", f"{BASE}:{root.relative_to(ROOT)}").strip()
        if ref != commit:
            raise ValueError("driver citation differs from the release submodule reference")
        if not (root / ".git").exists():
            raise ValueError(f"submodule {root.name} not initialized")
    git(root, "cat-file", "-e", ref + "^{commit}")
    return git(root, "show", f"{ref}:{path}") if path else ""


def validate(origin, url, pages, modules):
    destination = urlsplit(url)
    path, fragment = unquote(destination.path), unquote(destination.fragment)
    github = re.fullmatch(r"/([^/]+/[^/]+)/(tree|blob|commit)/(.+)", path)
    if destination.netloc == "github.com" and github and github[1] in (PROJECT, *modules):
        repo, _, resource = github.groups()
        if repo == PROJECT and (resource == "custom/development" or resource.startswith("custom/development/")):
            target = ROOT / resource.removeprefix("custom/development").lstrip("/")
        else:
            if repo == PROJECT and resource == "baseline/v1.1.0":
                resource = BASE
            revision, _, filename = resource.partition("/")
            content = pinned(modules.get(repo, ROOT), revision, filename)
            if fragment:
                lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment)
                if not lines or not 1 <= int(lines[1]) <= int(lines[2] or lines[1]) <= len(content.splitlines()):
                    raise ValueError("bad source line range")
            return "pinned"
    elif destination.netloc or destination.scheme:
        return "external (not requested)"
    else:
        if path.startswith("/"):
            raise ValueError("absolute site path")
        target = (origin.parent / path if path else origin).resolve()
        if origin.is_relative_to(DOCS) and not target.is_relative_to(DOCS):
            raise ValueError("site dependency outside docs/")
    if not target.is_relative_to(ROOT) or not target.exists():
        raise ValueError("missing local target")
    if fragment:
        if target in pages:
            ids = pages[target].ids
        elif target.suffix == ".md":
            # Limited to the simple section headings used by Horizon's own fragment links.
            headings = re.findall(r"^#+ (.+)$", target.read_text(), re.MULTILINE)
            ids = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
        else:
            raise ValueError("unknown fragment type")
        if fragment not in ids:
            raise ValueError(f"missing fragment {fragment}")
    return "local"


def main():
    pages = {path: Document(path) for path in DOCS.glob("*.html")}
    urls = {path: page.urls for path, page in pages.items()}
    for css in DOCS.rglob("*.css"):
        urls[css] = re.findall(r"""url\(["']?([^)"']+)""", css.read_text())
    for doc in [ROOT / "AGENTS.md", ROOT / "DEVELOPMENT_LOG.md", ROOT / "README.md", ROOT / "NOTICE.md",
                *(ROOT / "Horizon").glob("*.md"), *(ROOT / "Horizon").glob("[A-Z]*/*.md")]:
        text = doc.read_text()
        if doc in (ROOT / "README.md", ROOT / "NOTICE.md"):
            original = subprocess.check_output(["git", "show", f"{BASE}:{doc.name}"], cwd=ROOT)
            content = doc.read_bytes()
            if not content.endswith(original):
                raise ValueError(f"{doc.name}: original release notice or instructions changed")
            text = content.removesuffix(original).decode()
        urls[doc] = re.findall(r"\]\(([^)\s]+)\)", text)
    modules = module_sources()
    results = Counter()
    failures = []
    for path, links in urls.items():
        for link in links:
            try:
                results[validate(path, link, pages, modules)] += 1
            except (ValueError, subprocess.CalledProcessError) as error:
                failures.append(f"{path.relative_to(ROOT)}: {link} ({error})")
    if failures:
        raise SystemExit("\n".join(failures))
    print("Link targets:", dict(results))


if __name__ == "__main__":
    main()

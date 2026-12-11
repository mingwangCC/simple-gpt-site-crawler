import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from html.parser import HTMLParser

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript'):
            self.skip += 1
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.links.append(href)

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript') and self.skip:
            self.skip -= 1
        if tag in ('p', 'div', 'br', 'li', 'h1', 'h2', 'h3'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.skip:
            text = ' '.join(data.split())
            if text:
                self.parts.append(text)

def crawl(url, max_pages=3, max_chars=8000):
    seen, queue, out = set(), [url], []
    while queue and len(seen) < max_pages and sum(map(len, out)) < max_chars:
        current = queue.pop(0)
        if current in seen:
            continue
        seen.add(current)
        try:
            req = Request(current, headers={'User-Agent': 'SimpleKnowledgeCrawler/1.0'})
            with urlopen(req, timeout=10) as resp:
                html = resp.read().decode('utf-8', errors='ignore')
        except Exception as exc:
            print(f'Skip {current}: {exc}')
            continue
        parser = TextExtractor()
        parser.feed(html)
        text = ' '.join(parser.parts).strip()
        out.append(f'\n# Source: {current}\n\n{text}\n')
        for href in parser.links:
            nxt = urljoin(current, href)
            if urlparse(nxt).netloc == urlparse(url).netloc and nxt not in seen:
                queue.append(nxt)
    return ''.join(out)[:max_chars]

if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else 'https://example.com'
    knowledge = crawl(target)
    Path('knowledge.md').write_text(knowledge, encoding='utf-8')
    print(f'Saved {len(knowledge)} chars to knowledge.md')
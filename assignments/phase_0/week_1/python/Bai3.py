import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import deque


def crawl(
    url: str,
    strategy: str = "BFS",   
    max_depth: int = 2,
    max_pages: int = 50,
    include_external: bool = False
):
    visited = set()
    results = []

    domain = urlparse(url).netloc

    # BFS dùng queue, DFS dùng stack
    if strategy == "BFS":
        structure = deque()
        structure.append((url, 0))
    else:
        structure = [(url, 0)]

    while structure and len(visited) < max_pages:
        if strategy == "BFS":
            current_url, depth = structure.popleft()
        else:
            current_url, depth = structure.pop()

        if current_url in visited or depth > max_depth:
            continue

        print(f"Crawling: {current_url} | Depth: {depth}")

        try:
            response = requests.get(current_url, timeout=5)
            if response.status_code != 200:
                continue
        except:
            continue

        visited.add(current_url)
        results.append(current_url)

        soup = BeautifulSoup(response.text, "html.parser")

        for link in soup.find_all("a", href=True):
            href = link.get("href")

            # Chuẩn hóa URL
            next_url = urljoin(current_url, href)
            parsed = urlparse(next_url)

            # Bỏ link không hợp lệ
            if not parsed.scheme.startswith("http"):
                continue

            # Filter external domain
            if not include_external and parsed.netloc != domain:
                continue

            if next_url not in visited:
                if strategy == "BFS":
                    structure.append((next_url, depth + 1))
                else:
                    structure.append((next_url, depth + 1))

    return results


# =========================
# INPUT
# =========================
start_url = input("Nhập URL bắt đầu: ")
strategy = input("Chọn strategy (BFS/DFS): ")
max_depth = int(input("Nhập max_depth: "))
max_pages = int(input("Nhập max_pages: "))
include_external = input("Include external? (y/n): ").lower() == "y"

# =========================
# RUN
# =========================
urls = crawl(
    url=start_url,
    strategy=strategy,
    max_depth=max_depth,
    max_pages=max_pages,
    include_external=include_external
)

# =========================
# OUTPUT
# =========================
print("\nCác URL đã crawl:")
for u in urls:
    print(u)
import json
import asyncio
from urllib.parse import urljoin
import aiohttp
from bs4 import BeautifulSoup



class ChiakiCrawler:
    def __init__(self):
        self.base_url = "https://chiaki.vn"
        self.category_url = "https://chiaki.vn/thuc-pham-chuc-nang"
        self.output_file = "chiaki_products.json"
        self.max_pages = 10
        self.max_products = None
        self.delay = 1.0
        self.concurrency = 10
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
            "Referer": "https://chiaki.vn/",
        }

    async def fetch_page(self, session, url):
        """Tải trang HTML"""
        try:
            async with session.get(url, headers=self.headers, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                resp.raise_for_status()
                return await resp.text()
        except Exception as e:
            print(f"Lỗi tải {url}: {e}")
            return None

    def parse_listing(self, html):
        """Parse danh sách sản phẩm từ trang"""
        soup = BeautifulSoup(html, "html.parser")
        products = []
        
        for item in soup.select("div.product-item"):
            title_el = item.select_one("h3.product-title a")
            if not title_el:
                continue
                
            name = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            url = urljoin(self.base_url, href) if href else ""
            
            price_el = item.select_one("div.product-price")
            price = "".join(price_el.get_text(separator="", strip=True).split()) if price_el else ""
            
            old_el = item.select_one("div.product-price-old")
            price_old = "".join(old_el.get_text(separator="", strip=True).split()) if old_el else ""
            
            products.append({
                "name": name,
                "url": url,
                "price": price,
                "price_old": price_old,
            })
        
        return products

    def parse_breadcrumb(self, soup):
        """Lấy danh mục sản phẩm"""
        for row in soup.select("div.product-specs-row"):
            label = row.select_one("div.product-specs-label")
            if label and "Danh mục" in label.get_text():
                links = row.select("a.breadcrums-link")
                if links:
                    return " > ".join(a.get_text(strip=True) for a in links)
        
        items = soup.select("ul.breadcrumb-nav li")
        texts = [i.get_text(strip=True) for i in items if i.get_text(strip=True)]
        if texts and texts[0].lower() in ("trang chủ", "home"):
            texts = texts[1:]
        if len(texts) > 1:
            texts = texts[:-1]
        return " > ".join(texts)

    def parse_description(self, soup):
        """Lấy mô tả sản phẩm"""
        el = soup.select_one("div#content-product")
        if el:
            return el.get_text(separator="\n", strip=True)
        el = soup.select_one("div#product-detail .tab-content")
        if el:
            return el.get_text(separator="\n", strip=True)
        return ""

    def parse_comments(self, soup):
        """Lấy bình luận sản phẩm"""
        comments = []
        seen = set()
        
        for block in soup.select("div.main_show_comment"):
            for item in block.select("div.d-flex.flex-col.gap8"):
                author_el = item.select_one("div.nickname")
                content_el = item.select_one("span.content.comment-content")
                if not content_el:
                    continue
                    
                content = content_el.get_text(strip=True)
                if not content or content in seen:
                    continue
                seen.add(content)
                
                rating_el = item.select_one("span.ount-comment")
                rating = len(rating_el.select("span.star-on")) if rating_el else 0
                
                date_el = item.select_one("div.days.time")
                date = date_el.get_text(strip=True) if date_el else ""
                
                comments.append({
                    "author": author_el.get_text(strip=True) if author_el else "",
                    "rating": rating,
                    "content": content,
                    "date": date,
                })
        
        return comments

    async def get_listing_urls(self, session):
        """Thu thập URL sản phẩm từ tất cả trang"""
        all_items = []
        seen_urls = set()
        
        for page in range(1, self.max_pages + 1):
            url = self.category_url if page == 1 else f"{self.category_url}?page={page}"
            print(f"Crawl trang {page}: {url}")
            
            html = await self.fetch_page(session, url)
            if not html:
                break
            
            items = self.parse_listing(html)
            if not items:
                break
            
            new_count = 0
            for item in items:
                if item["url"] and item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    all_items.append(item)
                    new_count += 1
            
            print(f"  → {new_count} sản phẩm mới (tổng: {len(all_items)})")
            
            if self.max_products and len(all_items) >= self.max_products:
                all_items = all_items[:self.max_products]
                break
            
            await asyncio.sleep(self.delay)
        
        return all_items

    async def get_product_detail(self, session, stub, semaphore):
        """Lấy chi tiết sản phẩm"""
        async with semaphore:
            url = stub["url"]
            html = await self.fetch_page(session, url)
            
            if not html:
                return {
                    "name": stub["name"],
                    "url": url,
                    "price": stub["price"],
                    "category": "",
                    "description": "",
                    "comments": [],
                    "source": "chiaki.vn",
                }
            
            soup = BeautifulSoup(html, "html.parser")
            
            h1 = soup.select_one("h1.product-name, h1[itemprop='name'], h1")
            name = h1.get_text(strip=True) if h1 else stub["name"]
            
            price = stub["price"]
            if not price:
                price_el = soup.select_one(".product-price, [itemprop='price']")
                if price_el:
                    price = "".join(price_el.get_text(separator="", strip=True).split())
            
            return {
                "name": name,
                "url": url,
                "price": price,
                "category": self.parse_breadcrumb(soup),
                "description": self.parse_description(soup),
                "comments": self.parse_comments(soup),
                "source": "chiaki.vn",
            }

    async def crawl(self):
        """Chạy quá trình crawl"""
        connector = aiohttp.TCPConnector(limit=self.concurrency, limit_per_host=self.concurrency)
        timeout = aiohttp.ClientTimeout(total=300)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            # Bước 1: Thu thập URL
            print("\n=== Bước 1: Lấy danh sách sản phẩm ===")
            stubs = await self.get_listing_urls(session)
            print(f"Tổng: {len(stubs)} sản phẩm\n")
            
            if not stubs:
                print("Không tìm thấy sản phẩm")
                return
            
            # Bước 2: Crawl chi tiết
            print("=== Bước 2: Lấy chi tiết sản phẩm ===")
            semaphore = asyncio.Semaphore(self.concurrency)
            tasks = [self.get_product_detail(session, stub, semaphore) for stub in stubs]
            
            products = []
            for i, task in enumerate(asyncio.as_completed(tasks), 1):
                product = await task
                products.append(product)
                print(f"[{i}/{len(stubs)}] {product['name'][:60]}")
            
            # Bước 3: Lưu file
            with open(self.output_file, "w", encoding="utf-8") as f:
                json.dump(products, f, ensure_ascii=False, indent=2)
            
            print(f"\n✓ Lưu {len(products)} sản phẩm → {self.output_file}")
            
            # In mẫu
            if products:
                print("\nMẫu sản phẩm đầu tiên:")
                sample = {k: (v[:80] + "..." if isinstance(v, str) and len(v) > 80 else v) 
                         for k, v in products[0].items()}
                print(json.dumps(sample, ensure_ascii=False, indent=2))


async def main():
    crawler = ChiakiCrawler()
    await crawler.crawl()


if __name__ == "__main__":
    asyncio.run(main())
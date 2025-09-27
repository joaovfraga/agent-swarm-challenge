import asyncio
import json
from pathlib import Path
from typing import List, Dict, Optional
import aiohttp
from bs4 import BeautifulSoup
from datetime import datetime
import hashlib
import time

URLS = [
    "https://www.infinitepay.io",
    "https://www.infinitepay.io/maquininha",
    "https://www.infinitepay.io/maquininha-celular",
    "https://www.infinitepay.io/tap-to-pay",
    "https://www.infinitepay.io/pdv",
    "https://www.infinitepay.io/receba-na-hora",
    "https://www.infinitepay.io/gestao-de-cobranca",
    "https://www.infinitepay.io/gestao-de-cobranca-2",
    "https://www.infinitepay.io/link-de-pagamento",
    "https://www.infinitepay.io/loja-online",
    "https://www.infinitepay.io/boleto",
    "https://www.infinitepay.io/conta-digital",
    "https://www.infinitepay.io/conta-pj",
    "https://www.infinitepay.io/pix",
    "https://www.infinitepay.io/pix-parcelado",
    "https://www.infinitepay.io/emprestimo",
    "https://www.infinitepay.io/cartao",
    "https://www.infinitepay.io/rendimento"
]


class InfinitePayScraper:
    def __init__(self):
        self.output_dir = Path("data/raw/infinitepay_pages")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (compatible; InfinitePayBot/1.0)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
        }

    async def fetch_page(self, session: aiohttp.ClientSession, url: str, max_retries: int = 3) -> Optional[Dict]:
        for attempt in range(max_retries):
            try:
                print(f"Scraping: {url}")
                
                async with session.get(url, headers=self.headers, timeout=30) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self.parse_html(html, url)
                    else:
                        print(f"HTTP {response.status} for {url}")
                        
            except Exception as e:
                print(f"Error: {url} - {e}")
            
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
        
        return None

    def parse_html(self, html: str, url: str) -> Dict:
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove non-content elements
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()
        
        title = soup.find('title')
        title_text = title.text.strip() if title else url.split('/')[-1].replace('-', ' ').title()
        
        # Focus on main content
        main_content = (
            soup.find('main') or 
            soup.find('article') or 
            soup.find('div', class_=['content', 'main-content']) or
            soup.find('body')
        )
        
        text_content = main_content.get_text(separator=' ', strip=True) if main_content else ""
        text_content = ' '.join(text_content.split())
        
        product_type = self._identify_product_type(url)
        doc_id = hashlib.md5(url.encode()).hexdigest()[:8]
        
        return {
            "doc_id": doc_id,
            "url": url,
            "title": title_text,
            "product_type": product_type,
            "content": text_content,
            "timestamp": datetime.now().isoformat()
        }

    def _identify_product_type(self, url: str) -> str:
        url_lower = url.lower()
        
        if "maquininha-celular" in url_lower:
            return "maquininha_mobile"
        elif "maquininha" in url_lower:
            return "maquininha_smart"
        elif "tap-to-pay" in url_lower:
            return "tap_to_pay"
        elif "pix-parcelado" in url_lower:
            return "pix_parcelado"
        elif "pix" in url_lower:
            return "pix"
        elif "conta-pj" in url_lower:
            return "conta_pj"
        elif "conta" in url_lower:
            return "conta_digital"
        elif "pdv" in url_lower:
            return "pdv"
        elif "cartao" in url_lower:
            return "cartao"
        elif "emprestimo" in url_lower:
            return "emprestimo"
        elif "boleto" in url_lower:
            return "boleto"
        elif "link" in url_lower:
            return "link_pagamento"
        elif "loja" in url_lower:
            return "loja_online"
        elif "gestao" in url_lower:
            return "gestao_cobranca"
        elif "receba" in url_lower:
            return "receba_na_hora"
        elif "rendimento" in url_lower:
            return "rendimento"
        else:
            return "homepage"

    async def scrape_all(self) -> List[Dict]:
        documents = []
        
        connector = aiohttp.TCPConnector(limit=5)
        async with aiohttp.ClientSession(connector=connector) as session:
            for url in URLS:
                doc = await self.fetch_page(session, url)
                if doc:
                    documents.append(doc)
                
                await asyncio.sleep(1)  # Rate limiting
        
        return documents

    def save_documents(self, documents: List[Dict]):
        output_file = self.output_dir / "infinitepay_docs.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, ensure_ascii=False, indent=2)
        
        print(f"Saved {len(documents)} documents to {output_file}")


async def main():
    scraper = InfinitePayScraper()
    
    print(f"Scraping {len(URLS)} InfinitePay URLs...")
    start_time = time.time()
    
    documents = await scraper.scrape_all()
    
    if documents:
        scraper.save_documents(documents)
        print(f"Completed in {time.time() - start_time:.2f}s")
    else:
        print("No documents scraped")


if __name__ == "__main__":
    asyncio.run(main())
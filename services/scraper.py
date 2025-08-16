import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
import json
import re
import time
from urllib.parse import urljoin, urlparse
import logging

logger = logging.getLogger(__name__)

class ShopifyScraper:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a webpage"""
        try:
            time.sleep(1)  # Rate limiting
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'html.parser')
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            return None
    
    def extract_products_from_json(self) -> List[Dict[str, Any]]:
        """Extract products from /products.json endpoint"""
        try:
            products_url = f"{self.base_url}/products.json"
            response = self.session.get(products_url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            products = []
            
            for product in data.get('products', []):
                products.append({
                    'name': product.get('title', ''),
                    'description': BeautifulSoup(product.get('body_html', ''), 'html.parser').get_text().strip(),
                    'price': self._extract_price(product.get('variants', [])),
                    'image_url': self._extract_image(product.get('images', [])),
                    'product_url': f"{self.base_url}/products/{product.get('handle', '')}",
                    'availability': 'In Stock' if any(v.get('available') for v in product.get('variants', [])) else 'Out of Stock'
                })
            
            return products[:50]  # Limit for performance
        except Exception as e:
            logger.error(f"Error fetching products.json: {e}")
            return []
    
    def extract_hero_products(self) -> List[Dict[str, Any]]:
        """Extract hero products from homepage"""
        soup = self.fetch_page(self.base_url)
        if not soup:
            return []
        
        hero_products = []
        
        # Common selectors for hero products
        selectors = [
            '.hero-product',
            '.featured-product',
            '.homepage-product',
            '.product-card',
            '[data-product-id]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)[:5]  # Top 5 hero products
            for i, element in enumerate(elements):
                product = self._extract_product_from_element(element, i)
                if product and product not in hero_products:
                    hero_products.append(product)
        
        return hero_products
    
    def extract_brand_info(self) -> Dict[str, Any]:
        """Extract brand information from various pages"""
        brand_info = {
            'brand_name': None,
            'about_text': None,
            'contact_email': None,
            'contact_phone': None,
            'social_handles': {},
            'important_links': {}
        }
        
        # Extract from homepage
        soup = self.fetch_page(self.base_url)
        if soup:
            brand_info['brand_name'] = self._extract_brand_name(soup)
            brand_info['social_handles'] = self._extract_social_handles(soup)
            brand_info['important_links'] = self._extract_important_links(soup)
        
        # Extract about page
        about_soup = self.fetch_page(f"{self.base_url}/pages/about")
        if about_soup:
            brand_info['about_text'] = self._extract_about_text(about_soup)
        
        # Extract contact info
        contact_soup = self.fetch_page(f"{self.base_url}/pages/contact")
        if contact_soup:
            contact_info = self._extract_contact_info(contact_soup)
            brand_info.update(contact_info)
        
        return brand_info
    
    def extract_policies(self) -> Dict[str, str]:
        """Extract privacy policy and return/refund policies"""
        policies = {
            'privacy_policy': '',
            'return_refund_policy': ''
        }
        
        # Privacy Policy
        privacy_soup = self.fetch_page(f"{self.base_url}/policies/privacy-policy")
        if privacy_soup:
            policies['privacy_policy'] = self._extract_policy_text(privacy_soup)
        
        # Return/Refund Policy
        refund_soup = self.fetch_page(f"{self.base_url}/policies/refund-policy")
        if not refund_soup:
            refund_soup = self.fetch_page(f"{self.base_url}/policies/terms-of-service")
        
        if refund_soup:
            policies['return_refund_policy'] = self._extract_policy_text(refund_soup)
        
        return policies
    
    def extract_faqs(self) -> List[Dict[str, Any]]:
        """Extract FAQs from the website"""
        faqs = []
        
        # Try different FAQ page URLs
        faq_urls = [
            f"{self.base_url}/pages/faq",
            f"{self.base_url}/pages/frequently-asked-questions",
            f"{self.base_url}/pages/help"
        ]
        
        for url in faq_urls:
            soup = self.fetch_page(url)
            if soup:
                page_faqs = self._extract_faq_from_page(soup)
                faqs.extend(page_faqs)
                if faqs:  # If found FAQs, stop searching
                    break
        
        return faqs
    
    # Helper methods
    def _extract_price(self, variants: List[Dict]) -> str:
        """Extract price from product variants"""
        if not variants:
            return "Price not available"
        
        prices = [float(v.get('price', 0)) for v in variants if v.get('price')]
        if prices:
            min_price = min(prices)
            max_price = max(prices)
            if min_price == max_price:
                return f"${min_price:.2f}"
            else:
                return f"${min_price:.2f} - ${max_price:.2f}"
        return "Price not available"
    
    def _extract_image(self, images: List[Dict]) -> str:
        """Extract main product image"""
        if images:
            return images[0].get('src', '')
        return ''
    
    def _extract_product_from_element(self, element, position: int) -> Dict[str, Any]:
        """Extract product info from HTML element"""
        name_elem = element.select_one('.product-title, .product-name, h3, h2')
        price_elem = element.select_one('.price, .product-price, .money')
        img_elem = element.select_one('img')
        link_elem = element.select_one('a')
        
        return {
            'name': name_elem.get_text().strip() if name_elem else 'Product',
            'description': '',
            'price': price_elem.get_text().strip() if price_elem else '',
            'image_url': img_elem.get('src', '') if img_elem else '',
            'position': position
        }
    
    def _extract_brand_name(self, soup: BeautifulSoup) -> str:
        """Extract brand name from homepage"""
        # Try multiple selectors
        selectors = ['title', '.site-title', '.brand-name', '.logo']
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text().strip()
                if text and len(text) < 100:
                    return text.split('|')[0].strip()  # Remove site suffix
        
        return urlparse(self.base_url).netloc
    
    def _extract_social_handles(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract social media handles"""
        social_handles = {}
        
        # Find social links
        social_links = soup.select('a[href*="instagram"], a[href*="facebook"], a[href*="twitter"], a[href*="tiktok"]')
        
        for link in social_links:
            href = link.get('href', '')
            if 'instagram' in href:
                social_handles['instagram'] = href
            elif 'facebook' in href:
                social_handles['facebook'] = href
            elif 'twitter' in href:
                social_handles['twitter'] = href
            elif 'tiktok' in href:
                social_handles['tiktok'] = href
        
        return social_handles
    
    def _extract_important_links(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract important links like contact, order tracking, etc."""
        important_links = {}
        
        # Common important link patterns
        link_patterns = {
            'contact': ['contact', 'contact-us'],
            'order_tracking': ['track', 'order-status', 'tracking'],
            'blog': ['blog', 'news'],
            'shipping': ['shipping', 'delivery'],
            'size_guide': ['size-guide', 'sizing']
        }
        
        for category, patterns in link_patterns.items():
            for pattern in patterns:
                link = soup.select_one(f'a[href*="{pattern}"]')
                if link:
                    important_links[category] = urljoin(self.base_url, link.get('href', ''))
                    break
        
        return important_links
    
    def _extract_about_text(self, soup: BeautifulSoup) -> str:
        """Extract about text from about page"""
        # Remove navigation, footer, header
        for element in soup.select('nav, footer, header, .navbar'):
            element.decompose()
        
        # Find main content
        content_selectors = ['.page-content', '.main-content', '.content', 'main', '.about-content']
        
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                return content.get_text().strip()[:2000]  # Limit length
        
        # Fallback to body text
        return soup.get_text()[:2000]
    
    def _extract_contact_info(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract contact information"""
        contact_info = {}
        
        # Email regex
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, soup.get_text())
        if emails:
            contact_info['contact_email'] = emails[0]
        
        # Phone regex (basic pattern)
        phone_pattern = r'[\+]?[\d\s\-\(\)]{10,}'
        phones = re.findall(phone_pattern, soup.get_text())
        if phones:
            contact_info['contact_phone'] = phones[0].strip()
        
        return contact_info
    
    def _extract_policy_text(self, soup: BeautifulSoup) -> str:
        """Extract policy text from policy pages"""
        # Remove navigation, footer, header
        for element in soup.select('nav, footer, header, .navbar'):
            element.decompose()
        
        # Find main content
        content_selectors = ['.policy-content', '.page-content', '.main-content', 'main']
        
        for selector in content_selectors:
            content = soup.select_one(selector)
            if content:
                return content.get_text().strip()[:5000]  # Limit length
        
        return soup.get_text()[:5000]
    
    def _extract_faq_from_page(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract FAQs from FAQ page"""
        faqs = []
        
        # Look for FAQ patterns
        faq_containers = soup.select('.faq-item, .question, .accordion-item, .faq-question')
        
        for container in faq_containers:
            question_elem = container.select_one('.question, .faq-question, h3, h4, .title')
            answer_elem = container.select_one('.answer, .faq-answer, .content, p')
            
            if question_elem and answer_elem:
                faqs.append({
                    'question': question_elem.get_text().strip(),
                    'answer': answer_elem.get_text().strip(),
                    'category': 'General'
                })
        
        # If no structured FAQs found, look for Q&A patterns
        if not faqs:
            text = soup.get_text()
            qa_patterns = re.findall(r'Q[:\s]*(.+?)\s*A[:\s]*(.+?)(?=Q:|$)', text, re.DOTALL | re.IGNORECASE)
            
            for question, answer in qa_patterns[:10]:  # Limit to 10
                faqs.append({
                    'question': question.strip(),
                    'answer': answer.strip(),
                    'category': 'General'
                })
        
        return faqs
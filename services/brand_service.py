from sqlalchemy.orm import Session
from models.brand import Brand, Product, HeroProduct, FAQ
from schemas.brand import BrandCreate
from services.scraper import ShopifyScraper
from utils.exceptions import BrandNotFoundError, ScrapingError
from typing import List, Optional

class BrandService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_brand(self, brand_data: BrandCreate) -> Brand:
        """Create a new brand and scrape its data"""
        # Check if brand already exists
        existing_brand = self.db.query(Brand).filter(
            Brand.website_url == str(brand_data.website_url)
        ).first()
        
        if existing_brand:
            raise ValueError("Brand with this URL already exists")
        
        # Create brand record
        brand = Brand(website_url=str(brand_data.website_url))
        self.db.add(brand)
        self.db.commit()
        self.db.refresh(brand)
        
        # Scrape and populate data
        try:
            self._scrape_and_populate_brand(brand)
            return brand
        except Exception as e:
            # Rollback if scraping fails
            self.db.delete(brand)
            self.db.commit()
            raise ScrapingError(f"Failed to scrape brand data: {str(e)}")
    
    def get_brand(self, brand_id: int) -> Brand:
        """Get brand by ID with all related data"""
        brand = self.db.query(Brand).filter(Brand.id == brand_id).first()
        if not brand:
            raise BrandNotFoundError(f"Brand with ID {brand_id} not found")
        return brand
    
    def get_all_brands(self, skip: int = 0, limit: int = 100) -> List[Brand]:
        """Get all brands with pagination"""
        return self.db.query(Brand).offset(skip).limit(limit).all()
    
    def update_brand(self, brand_id: int) -> Brand:
        """Re-scrape and update brand data"""
        brand = self.get_brand(brand_id)
        
        # Clear existing related data
        self.db.query(Product).filter(Product.brand_id == brand_id).delete()
        self.db.query(HeroProduct).filter(HeroProduct.brand_id == brand_id).delete()
        self.db.query(FAQ).filter(FAQ.brand_id == brand_id).delete()
        
        # Re-scrape
        self._scrape_and_populate_brand(brand)
        return brand
    
    def delete_brand(self, brand_id: int) -> bool:
        """Delete brand and all related data"""
        brand = self.get_brand(brand_id)
        self.db.delete(brand)
        self.db.commit()
        return True
    
    def _scrape_and_populate_brand(self, brand: Brand):
        """Scrape and populate all brand data"""
        scraper = ShopifyScraper(brand.website_url)
        
        # Scrape brand info
        brand_info = scraper.extract_brand_info()
        for key, value in brand_info.items():
            if hasattr(brand, key) and value:
                setattr(brand, key, value)
        
        # Scrape policies
        policies = scraper.extract_policies()
        brand.privacy_policy = policies.get('privacy_policy')
        brand.return_refund_policy = policies.get('return_refund_policy')
        
        # Scrape products
        products_data = scraper.extract_products_from_json()
        for product_data in products_data:
            product = Product(brand_id=brand.id, **product_data)
            self.db.add(product)
        
        # Scrape hero products
        hero_products_data = scraper.extract_hero_products()
        for hero_data in hero_products_data:
            hero_product = HeroProduct(brand_id=brand.id, **hero_data)
            self.db.add(hero_product)
        
        # Scrape FAQs
        faqs_data = scraper.extract_faqs()
        for faq_data in faqs_data:
            faq = FAQ(brand_id=brand.id, **faq_data)
            self.db.add(faq)
        
        self.db.commit()
from pydantic import BaseModel, HttpUrl, validator
from typing import List, Optional, Dict, Any
from datetime import datetime

# Base schemas
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Optional[str] = None
    image_url: Optional[str] = None
    product_url: Optional[str] = None
    availability: Optional[str] = None

class HeroProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: Optional[str] = None
    image_url: Optional[str] = None
    position: Optional[int] = None

class FAQBase(BaseModel):
    question: str
    answer: str
    category: Optional[str] = None

# Create schemas
class ProductCreate(ProductBase):
    pass

class HeroProductCreate(HeroProductBase):
    pass

class FAQCreate(FAQBase):
    pass

class BrandCreate(BaseModel):
    website_url: HttpUrl
    
    @validator('website_url')
    def validate_shopify_url(cls, v):
        url_str = str(v)
        if not any(domain in url_str for domain in ['.myshopify.com', 'shopify']):
            # Allow any URL for flexibility, but could add stricter validation
            pass
        return v

# Response schemas
class Product(ProductBase):
    id: int
    brand_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class HeroProduct(HeroProductBase):
    id: int
    brand_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class FAQ(FAQBase):
    id: int
    brand_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class Brand(BaseModel):
    id: int
    website_url: str
    brand_name: Optional[str] = None
    about_text: Optional[str] = None
    privacy_policy: Optional[str] = None
    return_refund_policy: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    social_handles: Optional[Dict[str, Any]] = None
    important_links: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Related data
    products: List[Product] = []
    hero_products: List[HeroProduct] = []
    faqs: List[FAQ] = []
    
    class Config:
        from_attributes = True

class BrandSummary(BaseModel):
    id: int
    website_url: str
    brand_name: Optional[str] = None
    created_at: datetime
    total_products: int
    total_hero_products: int
    total_faqs: int
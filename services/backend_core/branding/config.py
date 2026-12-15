from pydantic import BaseModel

class Branding(BaseModel):
    company_name_ar: str = "HSAAI"
    company_name_en: str = "HSAAI"
    platform_name: str = "HSAAI"
    ownership_scope: str = "Internal enterprise AI platform"
    primary_color: str = "#FFC901"
    secondary_color: str = "#050505"
    internal_only: bool = True
    logo_asset: str = "/brand/hsaai_official_logo.png"

branding = Branding()

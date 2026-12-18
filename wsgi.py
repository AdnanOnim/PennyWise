from config import ProductionConfig
from pennywise import create_app

app = create_app(ProductionConfig)

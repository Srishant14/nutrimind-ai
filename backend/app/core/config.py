"""
Application configuration loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # IBM watsonx.ai
    ibm_watsonx_api_key: str = ""
    ibm_watsonx_project_id: str = ""
    ibm_watsonx_url: str = "https://us-south.ml.cloud.ibm.com"
    ibm_granite_model_id: str = "ibm/granite-3-8b-instruct"

    # IBM Cloudant
    cloudant_url: str = ""
    cloudant_apikey: str = ""

    # USDA
    usda_api_key: str = "DEMO_KEY"

    # App
    secret_key: str = "dev-secret-key-change-in-prod"
    frontend_url: str = "http://localhost:5173"
    environment: str = "development"

    # Paths
    chroma_db_path: str = "./data/chroma_db"
    nutrition_data_path: str = "./data/nutrition_docs"

    @property
    def watsonx_configured(self) -> bool:
        return bool(self.ibm_watsonx_api_key and self.ibm_watsonx_project_id)

    @property
    def cloudant_configured(self) -> bool:
        return bool(self.cloudant_url and self.cloudant_apikey)

    @property
    def usda_configured(self) -> bool:
        return self.usda_api_key not in ("", "DEMO_KEY")


settings = Settings()

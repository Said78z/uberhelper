"""
Placeholder pour l'automatisation via Selenium / Playwright.
Ne pas utiliser sans validation légale et respect des CGU d'Uber.
"""

# Exemple minimal: initialiser un driver Selenium (nécessite chrome driver et selenium installés)
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def init_driver(proxy: Optional[str] = None):
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    if proxy:
        options.add_argument(f'--proxy-server={proxy}')
    driver = webdriver.Chrome(options=options)
    return driver

# TODO: implémenter les flows d'inscription en dernier recours

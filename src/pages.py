from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from config import TIMEOUT_SECONDS

class BasePage:
    def __init__(self, driver:WebDriver, timeout: int = TIMEOUT_SECONDS):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)
    def _scroll_to(self, element):
        self.driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
            element,
        )
        return element
    def _find_visible(self, locator: tuple[str, str]):
        element = self.wait.until(EC.visibility_of_element_located(locator))
        return self._scroll_to(element)
    def _click(self, locator: tuple[str, str]):
        element = self.wait.until(EC.element_to_be_clickable(locator))
        self._scroll_to(element)
        element.click()
    def _type(self, locator: tuple[str,str], text: str):
        element = self._find_visible(locator)
        element.clear()
        element.send_keys(text)
   
    
class LoginPage(BasePage):
    USERNAME = (By.ID, "user-name")
    PASSWORD = (By.ID, "password")
    LOGIN_BTN = (By.ID, "login-button")
    INVENTORY_CONTAINER = (By.ID, "inventory_container")

    def open(self, url: str):
        self.driver.get(url)
    def login(self, username: str, password: str):
        self._type(self.USERNAME, username)
        self._type(self.PASSWORD, password)
        self._click(self.LOGIN_BTN)
        self._find_visible(self.INVENTORY_CONTAINER)

class OrderPage(BasePage):
    CART_LINK = (By.CLASS_NAME, "shopping_cart_link")
    CHECKOUT_BTN = (By.ID, "checkout")
    FIRST_NAME = (By.ID, "first-name")
    LAST_NAME = (By.ID, "last-name")
    POSTAL_CODE = (By.ID, "postal-code")
    CONTINUE_BTN = (By.ID, "continue")
    FINISH_BTN = (By.ID, "finish")
    COMPLETE_HEADER = (By.CLASS_NAME, "complete-header")
    BACK_HOME_BTN = (By.ID, "back-to-products")
    ERROR_MSG = (By.CSS_SELECTOR, "[data-test='error']")

    def reset_to_inventory(self, base_url: str):
        self.driver.get(f"{base_url}/inventory.html")
    def add_product_by_name(self, product_name: str):
        locator = (
            By.XPATH, 
            f"//div[@class='inventory_item_name ' and text()='{product_name}']"
            "/ancestor::div[@class='inventory_item']//button",
        )
        self._click(locator)

    def submit_checkout(self, first_name: str, last_name: str, postal_code: str) -> str:
        self._click(self.CART_LINK)
        self._click(self.CHECKOUT_BTN)

        self._type(self.FIRST_NAME, first_name)
        self._type(self.LAST_NAME, last_name)
        self._type(self.POSTAL_CODE, postal_code)
        self._click(self.CONTINUE_BTN)

        errors = self.driver.find_elements(*self.ERROR_MSG)
        if errors:
            raise ValueError(f"Erro de validação no formulario: {errors[0].text}")
        
        self._click(self.FINISH_BTN)
        confirmation = self._find_visible(self.COMPLETE_HEADER).text
        self._click(self.BACK_HOME_BTN)
        return confirmation
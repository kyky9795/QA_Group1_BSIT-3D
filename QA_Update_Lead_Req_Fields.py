from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ==========================================
# SCENARIO: UPDATE LEAD WITH ONE EMPTY FIELD PER ITERATION (9 ITERATIONS)
# ==========================================

URL = "https://sortrleaddistribution-client.onrender.com/"
EMAIL = "rio@gmail.com"
PASSWORD = "ABCabc123!"

TEXT_AND_TEXTAREA_FIELDS = [
    ("name", "Southern Cross Logistics Demo", "Lead Name", "input"),
    ("phonenumber", "0412345678", "Phone Number", "input"),
    ("streetaddress", "145 Queen Street", "Street Address", "input"),
    ("city", "Brisbane", "City", "input"),
    ("postcode", "4000", "Postcode", "input"),
    ("emailaddress", "contact@southerncross-demo.example.com.au", "Email Address", "input"),
    (
        "remarks",
        "Spoke with decision-maker and confirmed updated contact details.",
        "Remarks",
        "textarea",
    ),
]

EMPTY_FIELD_CASES = [
    (attr_name, label) for attr_name, _, label, _ in TEXT_AND_TEXTAREA_FIELDS
] + [
    ("type", "Type"),
    ("callDisposition", "Call Disposition"),
]

DEFAULT_LEAD_TYPE = "Automotive"
EMPTY_LEAD_TYPE_VALUE = ""
DEFAULT_CALL_DISPOSITION = "Warm Lead"


def get_field_locator(attr_name, tag_type="input"):
    if tag_type == "textarea":
        return (By.CSS_SELECTOR, f'textarea[name="{attr_name}"]')
    return (By.NAME, attr_name)


def clear_field_value(driver, field):
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field)
    try:
        field.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", field)
    field.send_keys(Keys.CONTROL, "a")
    field.send_keys(Keys.BACKSPACE)
    field.clear()


def set_field_value(driver, field, value):
    clear_field_value(driver, field)
    if value:
        field.send_keys(value)


def select_mui_option_by_locator(driver, wait, combobox_locator, option_value):
    dropdown = wait.until(EC.element_to_be_clickable(combobox_locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", dropdown)

    try:
        dropdown.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", dropdown)

    listbox = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[role="listbox"]'))
    )
    option_locator = (
        By.CSS_SELECTOR,
        f'ul[role="listbox"] li[role="option"][data-value="{option_value}"]',
    )
    option_el = wait.until(EC.visibility_of_element_located(option_locator))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", option_el)

    try:
        wait.until(EC.element_to_be_clickable(option_locator)).click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", option_el)

    wait.until(EC.invisibility_of_element(listbox))

    def _is_selected(drv):
        els = drv.find_elements(*combobox_locator)
        if not els:
            return False
        try:
            if option_value == "":
                return (
                    "choose one" in (els[0].text or "").lower()
                    or not (els[0].text or "").strip()
                )
            return option_value.lower() in (els[0].text or "").lower()
        except StaleElementReferenceException:
            return False

    wait.until(_is_selected)


def open_leads_section(driver, wait):
    if "/AgentLeads" in driver.current_url:
        return

    leads_label = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//span[contains(@class, 'ps-menu-label') and normalize-space()='Leads']",
            )
        )
    )
    clickable_targets = leads_label.find_elements(
        By.XPATH, "./ancestor::*[self::a or self::button or @role='button'][1]"
    )
    target = clickable_targets[0] if clickable_targets else leads_label

    wait.until(EC.visibility_of(target))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
    try:
        target.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", target)

    wait.until(EC.url_contains("AgentLeads"))


def open_first_lead_editor(driver, wait):
    edit_icon = wait.until(
        EC.visibility_of_element_located((By.XPATH, "(//*[@data-testid='EditIcon'])[1]"))
    )
    clickable_parents = edit_icon.find_elements(
        By.XPATH, "./ancestor::*[self::button or self::a or @role='button'][1]"
    )
    edit_trigger = clickable_parents[0] if clickable_parents else edit_icon

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", edit_trigger)
    try:
        wait.until(EC.element_to_be_clickable(edit_trigger)).click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", edit_trigger)

    wait.until(EC.visibility_of_element_located((By.NAME, "name")))


def ensure_edit_modal_open(driver, wait):
    # Never call driver.refresh() on /AgentLeads (SPA direct reload returns Not Found).
    name_inputs = driver.find_elements(By.NAME, "name")
    if name_inputs and name_inputs[0].is_displayed():
        return
    open_first_lead_editor(driver, wait)


driver = webdriver.Chrome()
driver.maximize_window()

wait = WebDriverWait(driver, 90)
short_wait = WebDriverWait(driver, 3)

accepted_when_empty = []
blocked_when_empty = []
current_step = "Init"

try:
    current_step = "Open URL"
    print("UPDATE LEAD: ONE EMPTY FIELD PER ITERATION")
    print("-----------------------------------")

    driver.get(URL)
    print("Website opened.")

    current_step = "Login"
    email_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    )
    email_field.send_keys(EMAIL)

    password_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
    )
    password_field.send_keys(PASSWORD)

    login_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']"))
    )
    login_button.click()

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[normalize-space()='DASHBOARD']")
        )
    )
    print("Login successful.")

    current_step = "Navigate to Leads (/AgentLeads)"
    open_leads_section(driver, wait)
    print("Navigated to Leads.")

    for idx, (empty_attr, empty_label) in enumerate(EMPTY_FIELD_CASES, start=1):
        current_step = f"Iter {idx} ({empty_label}): ensure modal open"
        print(
            f"\n=== Iteration {idx}/{len(EMPTY_FIELD_CASES)}: Empty = '{empty_label}' ({empty_attr}) ==="
        )
        ensure_edit_modal_open(driver, wait)

        for attr_name, sample_val, label, tag_type in TEXT_AND_TEXTAREA_FIELDS:
            current_step = f"Iter {idx} ({empty_label}): field '{attr_name}'"
            field = wait.until(
                EC.visibility_of_element_located(get_field_locator(attr_name, tag_type))
            )
            if attr_name == empty_attr:
                clear_field_value(driver, field)
                print(f"  - Left '{label}' ({attr_name}) EMPTY")
            else:
                set_field_value(driver, field, sample_val)
                print(f"  - Filled '{label}' ({attr_name})")

        current_step = f"Iter {idx} ({empty_label}): Type dropdown"
        if empty_attr == "type":
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-type"),
                EMPTY_LEAD_TYPE_VALUE,
            )
            print("  - Left 'Type' EMPTY ('Choose One')")
        else:
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-type"),
                DEFAULT_LEAD_TYPE,
            )
            print(f"  - Set Type -> '{DEFAULT_LEAD_TYPE}'")

        current_step = f"Iter {idx} ({empty_label}): Call Disposition dropdown"
        if empty_attr == "callDisposition":
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-callDisposition"),
                "",
            )
            print("  - Left 'Call Disposition' EMPTY ('Choose One')")
        else:
            select_mui_option_by_locator(
                driver,
                wait,
                (By.ID, "mui-component-select-callDisposition"),
                DEFAULT_CALL_DISPOSITION,
            )
            print(f"  - Set Call Disposition -> '{DEFAULT_CALL_DISPOSITION}'")

        current_step = f"Iter {idx} ({empty_label}): click UPDATE"
        update_button = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[@type='submit' or normalize-space()='UPDATE']")
            )
        )
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", update_button
        )
        try:
            update_button.click()
        except ElementClickInterceptedException:
            driver.execute_script("arguments[0].click();", update_button)
        print("  - Clicked UPDATE.")

        current_step = f"Iter {idx} ({empty_label}): check modal state after UPDATE"
        try:
            short_wait.until(EC.invisibility_of_element_located((By.NAME, "name")))
            print(f"  - [ACCEPTED] Update went through when '{empty_label}' was empty.")
            accepted_when_empty.append(empty_label)
        except TimeoutException:
            print(
                f"  - [BLOCKED] Update did not close modal when '{empty_label}' was empty."
            )
            blocked_when_empty.append(empty_label)

    print("\n-----------------------------------")
    print(f"Total iterations: {len(EMPTY_FIELD_CASES)}")
    print(
        f"Accepted when empty ({len(accepted_when_empty)}): {', '.join(accepted_when_empty) or 'None'}"
    )
    print(
        f"Blocked when empty ({len(blocked_when_empty)}): {', '.join(blocked_when_empty) or 'None'}"
    )
    print("-----------------------------------")

except TimeoutException as err:
    driver.save_screenshot("update_lead_empty_field_timeout.png")
    print("-----------------------------------")
    print("TEST ERROR: TIMEOUT")
    print("Failed at:", current_step)
    print("Current URL:", driver.current_url)
    print("Details:", err)
    print("-----------------------------------")
    raise

except Exception as error:
    driver.save_screenshot("update_lead_empty_field_error.png")
    print("-----------------------------------")
    print("TEST ERROR")
    print("Failed at:", current_step)
    print(error)
    print("-----------------------------------")
    raise

finally:
    try:
        input("\nPress Enter to close the browser...")
    except EOFError:
        pass
    driver.quit()

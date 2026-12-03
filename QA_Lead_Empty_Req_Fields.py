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
# SCENARIO 2: TEST EMPTY REQUIRED FIELDS
# ==========================================

EMAIL = "kcl.dizon@gmail.com"
PASSWORD = "ABCabc123!"

LEAD_TYPE = "Schools"

TEXT_FIELDS = [
    ("name", "Pineda, Rio N.", "Lead Name"),
    ("phonenumber", "0412345678", "Phone Number"),
    ("streetaddress", "Sindalan", "Street Address"),
    ("city", "San Fernando", "City"),
    ("postcode", "2000", "Postcode"),
    ("emailaddress", "riopineda@gmail.com", "Lead Email"),
]

# Test every text field one by one, plus one dedicated run where Type ("leadtype") is left empty
REQUIRED_CASES = [field_name for field_name, _, _ in TEXT_FIELDS] + ["leadtype"]


def select_lead_type(driver, wait, option_value):
    print(f"  - Selecting Lead Type: {option_value}...")

    type_dropdown = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, '[role="combobox"]'))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", type_dropdown)
    type_dropdown.click()

    listbox = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[role="listbox"]'))
    )
    option_locator = (By.CSS_SELECTOR, f'li[role="option"][data-value="{option_value}"]')
    type_option = wait.until(EC.visibility_of_element_located(option_locator))

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", type_option)

    try:
        wait.until(EC.element_to_be_clickable(option_locator)).click()
    except ElementClickInterceptedException:
        print("    Option click intercepted, trying JS click...")
        driver.execute_script("arguments[0].click();", type_option)

    wait.until(EC.invisibility_of_element(listbox))

    def _is_selected(drv):
        for el in drv.find_elements(By.CSS_SELECTOR, '[role="combobox"]'):
            try:
                if option_value.lower() in (el.text or "").lower():
                    return True
            except StaleElementReferenceException:
                continue
        return False

    wait.until(_is_selected)
    print(f"    [PASS] Lead type selected: {option_value}.")


def verify_lead_type_empty(driver, wait, option_value):
    dropdown = wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, '[role="combobox"]'))
    )
    current_text = (dropdown.text or "").strip()
    if option_value.lower() in current_text.lower():
        raise AssertionError(
            f"Expected Type to be empty, but '{option_value}' is currently selected ('{current_text}')."
        )
    print(f"  - [TESTED EMPTY] Lead Type left unselected (text: '{current_text or 'empty'}').")


def clear_and_fill_text_fields(driver, wait, skip_field=None):
    for attr_name, value, label in TEXT_FIELDS:
        field = wait.until(EC.visibility_of_element_located((By.NAME, attr_name)))
        field.click()
        field.send_keys(Keys.CONTROL, "a")
        field.send_keys(Keys.BACKSPACE)
        field.clear()

        if attr_name == skip_field:
            print(f"  - Leaving '{label}' ({attr_name}) EMPTY")
        else:
            field.send_keys(value)
            print(f"  - Filled '{label}' ({attr_name})")


def reopen_add_new_lead_form(driver, wait):
    # Re-click "Add New Lead" if available so React/MUI resets form state cleanly
    links = driver.find_elements(By.XPATH, "//*[normalize-space()='Add New Lead']")
    for link in links:
        if link.is_displayed():
            try:
                link.click()
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", link)
            break
    wait.until(EC.visibility_of_element_located((By.NAME, "name")))


driver = webdriver.Chrome()
driver.maximize_window()

wait = WebDriverWait(driver, 60)
short_wait = WebDriverWait(driver, 3)

blocked_count = 0
unblocked_fields = []

try:
    print("SCENARIO 2B: EMPTY REQUIRED FIELD ITERATIONS")
    print("-----------------------------------")

    driver.get("https://sortrleaddistribution-client.onrender.com/")
    print("Website opened.")

    email_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="email"]'))
    )
    email_field.send_keys(EMAIL)
    print("Email entered.")

    password_field = wait.until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[type="password"]'))
    )
    password_field.send_keys(PASSWORD)
    print("Password entered.")

    login_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Log In']"))
    )
    login_button.click()
    print("Log In button clicked.")

    wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//*[normalize-space()='DASHBOARD']")
        )
    )
    print("Login successful.")

    reopen_add_new_lead_form(driver, wait)
    print("Form opened.")

    for index, empty_target in enumerate(REQUIRED_CASES, start=1):
        display_target = "Type (leadtype)" if empty_target == "leadtype" else empty_target
        print(
            f"\n=== Iteration {index}/{len(REQUIRED_CASES)}: Empty = '{display_target}' ==="
        )

        reopen_add_new_lead_form(driver, wait)
        clear_and_fill_text_fields(driver, wait, skip_field=empty_target)

        if empty_target == "leadtype":
            select_lead_type(driver, wait, "")
        else:
            select_lead_type(driver, wait, LEAD_TYPE)

        submit_button = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", submit_button
        )
        submit_button.click()
        print("  - Submit button clicked.")

        try:
            short_wait.until(
                EC.visibility_of_element_located(
                    (By.XPATH, "//*[normalize-space()='New lead added!']")
                )
            )
            print(
                f"  - [WARNING] 'New lead added!' appeared when '{display_target}' was empty."
            )
            unblocked_fields.append(display_target)
        except TimeoutException:
            print(
                f"  - [PASS] Submission blocked when '{display_target}' was empty."
            )
            blocked_count += 1

    print("\n-----------------------------------")
    print(f"Blocked submissions: {blocked_count}/{len(REQUIRED_CASES)}")
    if unblocked_fields:
        print("Fields that did not block submission:", ", ".join(unblocked_fields))
    else:
        print("All empty-field iterations blocked submission.")
    print("-----------------------------------")

except TimeoutException:
    print("-----------------------------------")
    print("SCENARIO 2B: TEST ERROR (TIMEOUT)")
    print("A required element did not appear in time.")
    print("Current URL:", driver.current_url)
    print("-----------------------------------")

except Exception as error:
    print("-----------------------------------")
    print("SCENARIO 2B: TEST ERROR")
    print("An unexpected error occurred:")
    print(error)
    print("-----------------------------------")

finally:
    try:
        input("\nPress Enter to close the browser...")
    except EOFError:
        pass
    driver.quit()

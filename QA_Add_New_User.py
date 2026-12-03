from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ==========================================
# SCENARIO: LOGIN -> ADD NEW USER (/AdminSignup)
# ==========================================

URL = "https://sortrleaddistribution-client.onrender.com/"
EMAIL = "luis@gmail.com"
PASSWORD = "ABCabc123!"

FULL_NAME = "Demo Agent"
NEW_USER_EMAIL = "demo.agent@example.com"
NEW_USER_PASSWORD = "ABCabc123!"
NEW_USER_ROLE = None  # Set to a role string (e.g. "Telemarketer") or None to pick the first valid role option


def normalize_spaces(text):
    return " ".join((text or "").split()).strip()


def wait_for_backdrop_clear(driver, wait):
    for bd in driver.find_elements(By.CSS_SELECTOR, ".MuiBackdrop-root, .MuiModal-backdrop"):
        try:
            if bd.is_displayed():
                wait.until(EC.invisibility_of_element(bd))
        except StaleElementReferenceException:
            continue


def fill_input_by_label_or_candidates(driver, wait, label_text, css_selectors, value):
    def _find_field(drv):
        for css in css_selectors:
            for el in drv.find_elements(By.CSS_SELECTOR, css):
                try:
                    if el.is_displayed() and el.is_enabled():
                        return el
                except StaleElementReferenceException:
                    continue

        xpath = (
            f"//label[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{label_text.lower()}')]"
            f"/following::input[1]"
        )
        for el in drv.find_elements(By.XPATH, xpath):
            try:
                if el.is_displayed() and el.is_enabled():
                    return el
            except StaleElementReferenceException:
                continue
        return False

    field = wait.until(_find_field)
    wait_for_backdrop_clear(driver, wait)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field)
    try:
        field.click()
    except ElementClickInterceptedException:
        wait_for_backdrop_clear(driver, wait)
        driver.execute_script("arguments[0].click();", field)

    field.send_keys(Keys.CONTROL, "a")
    field.send_keys(Keys.BACKSPACE)
    field.clear()
    field.send_keys(value)
    print(f"  - Filled '{label_text}' -> '{value}'")


def select_role(driver, wait, desired_role):
    wait_for_backdrop_clear(driver, wait)

    # Case 1: Native <select>
    select_els = [
        el for el in driver.find_elements(By.TAG_NAME, "select") if el.is_displayed() and el.is_enabled()
    ]
    if select_els:
        sel = Select(select_els[0])
        if desired_role:
            target = normalize_spaces(desired_role).lower()
            for opt in sel.options:
                if target in normalize_spaces(opt.text).lower() or target in normalize_spaces(opt.get_attribute("value") or "").lower():
                    sel.select_by_visible_text(opt.text)
                    print(f"  - Selected role -> '{opt.text}'")
                    return
        for opt in sel.options:
            val = (opt.get_attribute("value") or "").strip()
            txt = normalize_spaces(opt.text).lower()
            if val and "select role" not in txt and "choose" not in txt:
                sel.select_by_visible_text(opt.text)
                print(f"  - Selected first available role -> '{opt.text}'")
                return
        print("  - No selectable role option found in <select>.")
        return

    # Case 2: MUI / custom combobox ("Select Role *")
    role_trigger = wait.until(
        lambda d: next(
            (
                el
                for el in d.find_elements(
                    By.XPATH,
                    "//*[contains(normalize-space(.), 'Select Role') and (@role='combobox' or contains(@class, 'MuiSelect-select'))] "
                    "| //*[@role='combobox' or contains(@class, 'MuiSelect-select')]",
                )
                if el.is_displayed() and el.get_attribute("aria-disabled") != "true"
            ),
            False,
        )
    )

    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", role_trigger)
    try:
        role_trigger.click()
    except ElementClickInterceptedException:
        wait_for_backdrop_clear(driver, wait)
        driver.execute_script("arguments[0].click();", role_trigger)

    listbox = WebDriverWait(driver, 15).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "[role='listbox'], ul.MuiMenu-list"))
    )
    options = [
        opt for opt in listbox.find_elements(By.CSS_SELECTOR, "[role='option'], li.MuiMenuItem-root")
        if opt.is_displayed()
    ]

    chosen = None
    if desired_role:
        target = normalize_spaces(desired_role).lower()
        for opt in options:
            combined = normalize_spaces((opt.get_attribute("data-value") or "") + " " + (opt.text or "")).lower()
            if target in combined:
                chosen = opt
                break

    if chosen is None:
        for opt in options:
            raw_val = (opt.get_attribute("data-value") or "").strip()
            raw_txt = normalize_spaces(opt.text).lower()
            if raw_val != "" and "select role" not in raw_txt and "choose" not in raw_txt:
                chosen = opt
                break

    if chosen is None and options:
        chosen = options[0]

    if chosen is None:
        raise TimeoutException("Role menu opened, but no role options were found.")

    picked_label = normalize_spaces(chosen.text or chosen.get_attribute("data-value"))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", chosen)
    try:
        chosen.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", chosen)

    wait.until(EC.invisibility_of_element(listbox))
    wait_for_backdrop_clear(driver, wait)
    print(f"  - Selected role -> '{picked_label}'")


def open_add_new_user_menu(driver, wait):
    wait_for_backdrop_clear(driver, wait)
    menu_label = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                "//span[contains(@class, 'ps-menu-label') and normalize-space()='Add New User']",
            )
        )
    )
    clickable_targets = menu_label.find_elements(
        By.XPATH, "./ancestor::*[self::a or self::button or @role='button'][1]"
    )
    target = clickable_targets[0] if clickable_targets else menu_label

    wait.until(EC.visibility_of(target))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target)
    try:
        target.click()
    except ElementClickInterceptedException:
        wait_for_backdrop_clear(driver, wait)
        driver.execute_script("arguments[0].click();", target)

    wait.until(EC.url_contains("AdminSignup"))


driver = webdriver.Chrome()
driver.maximize_window()

wait = WebDriverWait(driver, 90)
current_step = "Init"

try:
    current_step = "1. Open URL"
    print("ADD NEW USER TEST")
    print("-----------------------------------")
    driver.get(URL)
    print("Website opened.")

    current_step = "2. Log in"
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

    current_step = "3. Navigate to Add New User (/AdminSignup)"
    open_add_new_user_menu(driver, wait)
    print("Navigated to Create New User (/AdminSignup).")

    current_step = "4. Fill Full Name"
    fill_input_by_label_or_candidates(
        driver,
        wait,
        "Full Name",
        ["input[name='name']", "input[name='fullName']", "input[name='fullname']"],
        FULL_NAME,
    )

    current_step = "5. Fill Email"
    fill_input_by_label_or_candidates(
        driver,
        wait,
        "Email",
        ["input[name='email']", "input[type='email']"],
        NEW_USER_EMAIL,
    )

    current_step = "6. Fill Password"
    fill_input_by_label_or_candidates(
        driver,
        wait,
        "Password",
        ["input[name='password']", "input[type='password']"],
        NEW_USER_PASSWORD,
    )

    current_step = "7. Select Role"
    select_role(driver, wait, NEW_USER_ROLE)

    current_step = "8. Click ADD NEW USER"
    wait_for_backdrop_clear(driver, wait)
    add_user_btn = wait.until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                "//button[normalize-space()='ADD NEW USER' or @type='submit']",
            )
        )
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", add_user_btn)
    try:
        add_user_btn.click()
    except ElementClickInterceptedException:
        wait_for_backdrop_clear(driver, wait)
        driver.execute_script("arguments[0].click();", add_user_btn)
    print("Clicked ADD NEW USER.")

except TimeoutException as err:
    driver.save_screenshot("add_new_user_timeout.png")
    print("-----------------------------------")
    print("TEST ERROR: TIMEOUT")
    print("Failed at:", current_step)
    print("Current URL:", driver.current_url)
    print("Details:", err)
    print("-----------------------------------")
    raise

except Exception as error:
    driver.save_screenshot("add_new_user_error.png")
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

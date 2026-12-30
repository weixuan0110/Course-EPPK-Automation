import time
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def get_creds(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    email = re.search(r'email:\s*(.*)', content).group(1).strip()
    password = re.search(r'password:\s*(.*)', content).group(1).strip()
    return email, password

def run_automation():
    email, password = get_creds('creds.txt')
    
    chrome_options = Options()
    # chrome_options.add_argument("--headless") # Uncomment to run in headless mode
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    wait = WebDriverWait(driver, 15)

    try:
        # 1. Login
        print("Logging in...")
        driver.get("https://studentportal.utm.my/login")
        
        email_field = wait.until(EC.presence_of_element_located((By.ID, "inputEmailAddress")))
        password_field = driver.find_element(By.ID, "inputPassword")
        
        email_field.send_keys(email)
        password_field.send_keys(password)
        
        print(f"Page Title: {driver.title}")
        login_button = driver.find_element(By.CSS_SELECTOR, "button.btn-orange")
        driver.execute_script("arguments[0].click();", login_button)
        
        # Wait for redirection to complete or URL to change
        try:
            wait.until(EC.url_changes("https://studentportal.utm.my/login"))
        except:
            pass
        
        if "login" in driver.current_url.lower():
            print("Still on login page. Trying to navigate to ePPPK directly anyway...")
        
        # 2. Navigate to ePPPK and Discover Surveys
        print(f"Navigating to ePPPK dashboard...")
        driver.get("https://studentportal.utm.my/ePPPK")
        
        print(f"Current URL: {driver.current_url}")
        
        # Wait for at least one assessment link to appear
        try:
            wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/ePPPK/assessment/')]")))
        except:
            print("Timed out waiting for survey links. Checking page content anyway...")

        survey_links = []
        # Find all assessment links
        links = driver.find_elements(By.XPATH, "//a[contains(@href, '/ePPPK/assessment/')]")
        for link in links:
            href = link.get_attribute('href')
            if href and href not in survey_links:
                survey_links.append(href)
        
        print(f"Found {len(survey_links)} surveys to complete.")

        for url in survey_links:
            print(f"Starting survey: {url}")
            driver.get(url)
            
            while True:
                time.sleep(1) # Small delay for page stability
                
                # General Radio Button Filling - Pick the highest value in each group
                radios = driver.find_elements(By.CSS_SELECTOR, "input[type='radio']")
                if radios:
                    groups = {}
                    for r in radios:
                        name = r.get_attribute('name')
                        val = r.get_attribute('value')
                        if name not in groups:
                            groups[name] = r
                        else:
                            # Compare values to find the "best" (highest)
                            try:
                                current_best_val = int(groups[name].get_attribute('value'))
                                new_val = int(val)
                                if new_val > current_best_val:
                                    groups[name] = r
                            except:
                                pass # Non-numeric values, stick with first one
                    
                    print(f"Filling {len(groups)} radio groups with best values...")
                    for name, element in groups.items():
                        driver.execute_script("arguments[0].click();", element)
                
                # Check for Textareas (Comments) - Page 3, 6
                textareas = driver.find_elements(By.TAG_NAME, "textarea")
                if textareas:
                    print("Filling comments with '-'...")
                    for area in textareas:
                        try:
                            driver.execute_script("arguments[0].value = '-';", area)
                        except:
                            pass
                
                # Check for NALI (Checkboxes) - Page 5
                checkboxes = driver.find_elements(By.CSS_SELECTOR, "input[type='checkbox']")
                if checkboxes:
                    print("Ticking checkboxes...")
                    for cb in checkboxes:
                        if not cb.is_selected():
                            driver.execute_script("arguments[0].click();", cb)
                
                time.sleep(1.5) # Extra time for user to see the clicks
                
                # Find buttons - More robust search
                all_buttons = driver.find_elements(By.CSS_SELECTOR, "button[name='btnSubmit'], .next")
                next_btn = None
                submit_btn = None
                
                for btn in all_buttons:
                    txt = btn.get_attribute('value') or btn.text
                    if "Next" in txt:
                        next_btn = btn
                    elif "Submit" in txt:
                        submit_btn = btn
                
                if next_btn:
                    print("Clicking Next...")
                    driver.execute_script("arguments[0].click();", next_btn)
                    wait.until(EC.staleness_of(next_btn))
                elif submit_btn:
                    print("Clicking Submit!")
                    driver.execute_script("arguments[0].click();", submit_btn)
                    time.sleep(3) # Wait for submission
                    break 
                else:
                    print("No navigation buttons found. Moving to next survey.")
                    break

    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        print("Automation finished.")
        driver.quit()

if __name__ == "__main__":
    run_automation()

"""
Pixel 6a IMEI Checker - Simple Working Script
"""

import csv
import time
import os
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException

# Configuration
WORKFLOW_URL = "https://support.google.com/pixelphone?p=pixel6a_battery_help"
START_IMEI = 350629648100000
END_IMEI = 350629648199999
RESULTS_FILE = "results.csv"
PROGRESS_FILE = "progress.txt"
AUTOMATION_PROFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chrome_profile")

def setup_driver():
    options = Options()
    options.add_argument(f"--user-data-dir={AUTOMATION_PROFILE}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    
    driver = webdriver.Chrome(options=options)
    driver.implicitly_wait(5)
    return driver

def save_result(imei, price):
    file_exists = os.path.exists(RESULTS_FILE)
    with open(RESULTS_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['IMEI', 'Price'])
        writer.writerow([imei, price])
    print(f"✅ SAVED: {imei} - {price}")

def save_progress(imei):
    with open(PROGRESS_FILE, 'w') as f:
        f.write(str(imei))

def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r') as f:
            try:
                return int(f.read().strip())
            except:
                return START_IMEI
    return START_IMEI

def check_imei(driver, imei):
    """Check single IMEI"""
    imei_str = str(imei)
    
    try:
        # Navigate to workflow
        driver.get(WORKFLOW_URL)
        time.sleep(3)
        
        page_source = driver.page_source
        
        # Check for login needed (no Confirm button visible)
        if "sign in" in page_source.lower() and "Confirm" not in page_source:
            print("\n⚠️ LOGIN REQUIRED! Sign in and press ENTER...")
            input()
            driver.get(WORKFLOW_URL)
            time.sleep(3)
        
        # Click Confirm button
        driver.execute_script("""
            document.querySelectorAll('button').forEach(b => { 
                if (b.textContent.includes('Confirm')) b.click(); 
            });
        """)
        time.sleep(3)
        
        # Enter IMEI
        driver.execute_script(f"""
            const input = document.querySelector('input.widget__text-input');
            if (input) {{
                input.value = '{imei_str}';
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                input.dispatchEvent(new Event('change', {{ bubbles: true }}));
            }}
        """)
        time.sleep(1)
        
        # Click Continue
        driver.execute_script("""
            document.querySelectorAll('button').forEach(b => { 
                if (b.textContent.trim() === 'Continue') b.click(); 
            });
        """)
        time.sleep(4)
        
        page_source = driver.page_source
        
        # Error = not eligible
        if "We could not complete your request" in page_source or "We couldn't complete your request" in page_source:
            print(f"❌ {imei_str} - Not eligible")
            return (False, None, False)
        
        # Country selection
        if "What country are you currently in" in page_source:
            driver.execute_script("""
                const options = document.querySelectorAll('option');
                if (options.length > 1) {
                    options[1].selected = true;
                    const select = document.querySelector('select');
                    if (select) select.dispatchEvent(new Event('change', { bubbles: true }));
                }
            """)
            time.sleep(1)
            driver.execute_script("""
                document.querySelectorAll('button').forEach(b => { 
                    if (b.textContent.trim() === 'Continue') b.click(); 
                });
            """)
            time.sleep(4)
            page_source = driver.page_source
        
        # Check error after country
        if "We could not complete your request" in page_source or "We couldn't complete your request" in page_source:
            print(f"❌ {imei_str} - Not eligible")
            return (False, None, False)
        
        # Check for success (price)
        if "$" in page_source and "USD" in page_source:
            match = re.search(r'\$(\d+)\s*USD', page_source)
            if match:
                price = f"${match.group(1)}"
                print(f"💰 {imei_str} - ELIGIBLE: {price}")
                return (True, price, False)
        
        print(f"❓ {imei_str} - Unknown")
        return (False, None, False)
        
    except WebDriverException as e:
        print(f"💥 Browser error - restarting...")
        return (False, None, True)
    except Exception as e:
        print(f"💥 Error: {str(e)[:30]}")
        return (False, None, False)

def main():
    print("=" * 50)
    print("🔍 Pixel 6a IMEI Checker")
    print("=" * 50)
    
    current_imei = load_progress()
    print(f"📍 Starting: {current_imei}")
    print(f"🏁 Target: {END_IMEI}")
    print("=" * 50)
    print("\n🚀 Starting Chrome...")
    
    driver = None
    checked = 0
    found = 0
    
    try:
        driver = setup_driver()
        
        for imei in range(current_imei, END_IMEI + 1):
            checked += 1
            
            if checked % 10 == 0:
                print(f"\n📈 {checked} checked, {found} found")
            
            success, price, need_restart = check_imei(driver, imei)
            
            if need_restart:
                try: driver.quit()
                except: pass
                time.sleep(2)
                driver = setup_driver()
                continue
            
            if success and price:
                save_result(imei, price)
                found += 1
            
            save_progress(imei + 1)
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ Stopped. Progress saved!")
    finally:
        if driver:
            try: driver.quit()
            except: pass
        print(f"\n📊 Final: {checked} checked, {found} found")

if __name__ == "__main__":
    main()

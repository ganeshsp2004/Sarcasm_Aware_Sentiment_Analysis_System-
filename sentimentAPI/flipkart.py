from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
import csv

# === SETUP SELENIUM DRIVER ===
options = Options()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# === LOAD ALL PRODUCT LINKS FROM CSV ===
product_links = []
with open("product_links.csv", "r", encoding='utf-8') as file:
    reader = csv.reader(file)
    next(reader)  # Skip header
    for row in reader:
        if row:
            product_links.append(row[0])  # collect all links

print(f" Loaded {len(product_links)} product links.\n")

# === STORAGE FOR REVIEWS ===
all_reviews = []

# === PROCESS EACH PRODUCT LINK ===
for link in product_links:
    try:
        print(f" Scraping: {link}")
        driver.get(link)
        time.sleep(3)

        # === GET PRODUCT NAME ===
        try:
            product_name = driver.find_element(By.CSS_SELECTOR, "div.cPHDOP.col-12-12 div.C7fEHH h1._6EBuvT span.VU-ZEz").text
        except:
            product_name = "Unknown"

        # === CLICK 'ALL REVIEWS' BUTTON ===
        try:
            all_reviews_btn = driver.find_element(By.XPATH, '//div[@class="_23J90q RcXBOT" and span[contains(text(), "All")]]')
            all_reviews_btn.click()
            print(" Clicked on 'All reviews'")
            time.sleep(3)
        except:
            print(" 'All reviews' button not found. Skipping this product...")
            continue

        # === LOOP THROUGH FIRST 5 PAGES MAX ===
        for page in range(1, 6):
            print(f"     Scraping page {page}")
            time.sleep(2)

            # === SCRAPE REVIEWS ON CURRENT PAGE ===
            review_blocks = driver.find_elements(By.CSS_SELECTOR, 'div.cPHDOP.col-12-12')

            for block in review_blocks:
                try:
                    rating = block.find_element(By.CSS_SELECTOR, 'div.XQDdHH.Ga3i8K').text
                except:
                    rating = ""

                try:
                    review = block.find_element(By.CSS_SELECTOR, 'div.ZmyHeo > div > div').text
                except:
                    review = ""

                all_reviews.append({
                    "Product": product_name,
                    "Rating": rating,
                    "Review": review,
                    "Product Link": link
                })

            # === CLICK NEXT IF AVAILABLE ===
            try:
                next_btn = driver.find_element(By.XPATH, '//a[contains(@class, "_9QVEpD") and span[text()="Next"]]')
                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                time.sleep(1)
                next_btn.click()
                time.sleep(2)
            except:
                print(" No more pages for this product.")
                break

    except Exception as e:
        print(f" Error with {link}: {e}")
        continue

# === SAVE TO CSV ===
df = pd.DataFrame(all_reviews)
df.to_csv("flipkart_reviews_test.csv", index=False, encoding="utf-8-sig")
print(f"\n DONE: Scraped {len(all_reviews)} reviews. Saved to 'flipkart_reviews_test.csv'.")

# === CLOSE DRIVER ===
driver.quit()

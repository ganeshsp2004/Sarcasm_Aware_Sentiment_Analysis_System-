import pandas as pd
import requests
import time

API_URL = "http://127.0.0.1:5555/analyze"

# 1. Load your scraped data from the CSV file
df = pd.read_csv("flipkart_reviews_test.csv")

# --- ADD THIS LINE TO SEE THE ACTUAL COLUMN NAMES ---
print("Columns found in CSV:", df.columns.tolist())
# ---------------------------------------------------

results = []

# 2. Loop through each review. 
# !!! IMPORTANT: Check the printed list of columns in your terminal and
# change 'Review Body' below to the correct column name if it's different.
REVIEW_COLUMN_NAME = 'Review' 

print(f"Starting sentiment analysis for {len(df)} reviews...")
for review_text in df[REVIEW_COLUMN_NAME]:
    if not isinstance(review_text, str) or not review_text.strip():
        results.append({"label": "Invalid Text", "score": 0})
        continue

    try:
        data_to_send = {"message": review_text}
        response = requests.post(API_URL, json=data_to_send)
        
        if response.status_code == 200:
            results.append(response.json())
        else:
            print(f"Error processing review. Status Code: {response.status_code}")
            results.append({"label": "Error", "score": 0})
    
    except requests.exceptions.RequestException as e:
        print(f"A network error occurred: {e}")
        results.append({"label": "Network Error", "score": 0})
    
    time.sleep(0.1)

df['sentiment_label'] = [res.get('label', 'N/A') for res in results]
df['sentiment_score'] = [res.get('score', 0) for res in results]

df.to_csv("flipkart_reviews_with_sentiment.csv", index=False)

print("\nAnalysis complete! Results saved to flipkart_reviews_with_sentiment.csv")
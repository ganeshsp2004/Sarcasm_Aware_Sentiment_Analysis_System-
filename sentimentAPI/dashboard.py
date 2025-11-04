import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
import numpy as np

# Set page configuration
st.set_page_config(layout="wide")

# --- 1. CONSUMER FEATURE: ASPECT-BASED ANALYSIS ---
ASPECT_KEYWORDS = {
    'Camera': ['camera', 'photo', 'video', 'lens', 'pictures', 'image', 'selfie'],
    'Battery': ['battery', 'charging', 'power', 'charger', 'backup', 'lasts'],
    'Performance': ['performance', 'speed', 'fast', 'slow', 'lag', 'hang', 'smooth'],
    'Display': ['screen', 'display', 'brightness', 'amoled', 'touch'],
    'Heating': ['heat', 'hot', 'warm', 'overheating'],
    'Sound': ['sound', 'speaker', 'audio', 'earphone', 'jack']
}

# --- [MODIFIED] --- Added a map to convert sentiment labels to numbers
SENTIMENT_MAP = {
    '1 star': 1,
    '2 stars': 2,
    '3 stars': 3,
    '4 stars': 4,
    '5 stars': 5
}

def tag_aspects(review_text):
    """Tags a review with its mentioned aspects."""
    if not isinstance(review_text, str):
        return []
    review_lower = review_text.lower()
    found_aspects = []
    for aspect, keywords in ASPECT_KEYWORDS.items():
        if any(keyword in review_lower for keyword in keywords):
            found_aspects.append(aspect)
    return found_aspects if found_aspects else ['General']

# --- 2. BRAND FEATURE: SARCASM CLUSTER FORMATION ---
@st.cache_data
def get_complaint_clusters(df_negative):
    """Runs K-Means clustering on negative and sarcastic reviews."""
    if df_negative.empty or len(df_negative.dropna(subset=['Review'])) < 5:
        return "Not enough negative reviews to form clusters."
    df_clean = df_negative.dropna(subset=['Review'])
    vectorizer = TfidfVectorizer(max_features=100, stop_words='english', max_df=0.8, min_df=2)
    try:
        tfidf_matrix = vectorizer.fit_transform(df_clean['Review'])
    except ValueError:
        return "Could not process review text for clustering."
    num_clusters = 5
    if tfidf_matrix.shape[0] < num_clusters:
        return "Not enough review data to split into 5 clusters."
    kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init=10)
    kmeans.fit(tfidf_matrix)
    df_clean['cluster'] = kmeans.labels_
    terms = vectorizer.get_feature_names_out()
    cluster_keywords = []
    order_centroids = kmeans.cluster_centers_.argsort()[:, ::-1]
    for i in range(num_clusters):
        top_terms = [terms[ind] for ind in order_centroids[i, :5]]
        count = (kmeans.labels_ == i).sum()
        if count > 0:
            cluster_keywords.append({
                'Complaint Cluster': f"Topic {i+1}",
                'Top Keywords': ", ".join(top_terms),
                'Number of Reviews': count
            })
    return pd.DataFrame(cluster_keywords).sort_values(by='Number of Reviews', ascending=False)

# --- [NEW] 3. BRAND FEATURE: ASPECT SENTIMENT CALCULATION ---
def calculate_aspect_sentiment(df):
    """Calculates the average sentiment for each aspect."""
    # Explode the 'Aspects' list into individual rows
    df_exploded = df.explode('Aspects')
    
    # Filter out 'General' aspect
    df_specific = df_exploded[df_exploded['Aspects'] != 'General'].copy()
    
    # Calculate the mean sentiment for each aspect
    if df_specific.empty:
        return pd.DataFrame(columns=['Aspects', 'Average Sentiment'])

    # Group by aspect and calculate mean of the numeric sentiment
    aspect_sentiment = df_specific.groupby('Aspects')['sentiment_numeric'].mean().reset_index()
    aspect_sentiment = aspect_sentiment.sort_values(by='sentiment_numeric', ascending=False)
    aspect_sentiment.columns = ['Aspects', 'Average Sentiment']
    
    return aspect_sentiment

# --- DATA LOADING ---
@st.cache_data
def load_data():
    """Loads and processes the CSV file."""
    try:
        df = pd.read_csv("flipkart_reviews_with_sentiment.csv")
        df['Aspects'] = df['Review'].apply(tag_aspects)
        df['Rating'] = pd.to_numeric(df['Rating'], errors='coerce')
        df = df.dropna(subset=['Rating'])
        df['Rating'] = df['Rating'].astype(int)
        
        # --- [NEW] --- Add numeric sentiment column for calculations
        df['sentiment_numeric'] = df['sentiment_label'].map(SENTIMENT_MAP)
        # Drop rows where mapping failed (e.g., 'Invalid Text' label)
        df = df.dropna(subset=['sentiment_numeric'])
        df['sentiment_numeric'] = df['sentiment_numeric'].astype(int)
        
        return df
    except FileNotFoundError:
        return None

df_original = load_data()

# --- PAGE TITLE ---
st.title("Sentiment & Aspect Analysis of Smartphone Reviews 📱")
st.markdown("A complete dashboard for analyzing customer reviews.")

if df_original is None:
    st.error("Error: 'flipkart_reviews_with_sentiment.csv' not found. Please run process_reviews.py first.")
else:
    # --- SIDEBAR FILTERS ---
    st.sidebar.header("Consumer Filters")
    df_filtered = df_original.copy()
    
    # --- 1. CONSUMER FEATURE: Filter by Aspect ---
    all_aspects = list(ASPECT_KEYWORDS.keys())
    selected_aspects = st.sidebar.multiselect(
        "Filter by review topic:",
        options=all_aspects
    )
    if selected_aspects:
        df_filtered = df_filtered[df_filtered['Aspects'].apply(lambda aspects: any(a in aspects for a in selected_aspects))]
    
    # Product filter
    all_products = ['All Products'] + df_original['Product'].unique().tolist()
    selected_product = st.sidebar.selectbox("Filter by Product", all_products)
    if selected_product and selected_product != 'All Products':
        df_filtered = df_filtered[df_filtered['Product'] == selected_product]

    # --- BRAND INSIGHTS (Sidebar) ---
    st.sidebar.header("Brand Insights")
    show_sarcasm = st.sidebar.checkbox("Show Potentially Sarcastic Reviews")
    show_clusters = st.sidebar.checkbox("Show Top Complaint Clusters", value=True)
    
    # --- Sarcasm/Mismatch calculation ---
    sarcastic_positive = df_original[(df_original['Rating'].isin([1, 2])) & (df_original['sentiment_label'].isin(['4 stars', '5 stars']))]
    sarcastic_negative = df_original[(df_original['Rating'].isin([4, 5])) & (df_original['sentiment_label'].isin(['1 star', '2 stars']))]
    sarcastic_reviews = pd.concat([sarcastic_positive, sarcastic_negative])

    # --- [NEW] --- ORGANIZE MAIN PAGE WITH TABS ---
    
    tab1, tab2, tab3 = st.tabs(["📈 Overall Insights", "🔬 Brand Analysis", "Explore All Reviews"])

    with tab1:
        st.header("Overall Insights for Filtered Reviews")
        st.markdown("*(Based on sidebar filters)*")
        
        # --- Key Metrics ---
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Reviews Shown", len(df_filtered))
        if not df_filtered.empty:
            col2.metric("Average Rating (Original)", f"{df_filtered['Rating'].mean():.2f} / 5")
        else:
            col2.metric("Average Rating (Original)", "N/A")
        col3.metric("Sarcastic Reviews (Total)", len(sarcastic_reviews))

        # --- Visualizations ---
        st.subheader("Sentiment Distribution")
        col_pie, col_bar = st.columns(2)
        if not df_filtered.empty:
            sentiment_counts = df_filtered['sentiment_label'].value_counts().reset_index()
            sentiment_counts.columns = ['sentiment_label', 'count']
            fig_pie = px.pie(sentiment_counts, names='sentiment_label', values='count', title='Distribution of Predicted Sentiment', color_discrete_sequence=px.colors.sequential.RdBu)
            col_pie.plotly_chart(fig_pie, use_container_width=True)
            
            rating_counts = df_filtered['Rating'].value_counts().sort_index().reset_index()
            rating_counts.columns = ['Rating', 'count']
            fig_bar = px.bar(rating_counts, x='Rating', y='count', title='Distribution of Original Star Ratings', color_discrete_sequence=['skyblue'])
            col_bar.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.warning("No reviews match the current filters.")

    with tab2:
        st.header("Brand Analysis")
        st.markdown("Analysis of product strengths, weaknesses, and customer complaints.")
        
        # --- [NEW] Aspect Sentiment Chart ---
        st.subheader("Product Strengths & Weaknesses")
        st.markdown("Average predicted sentiment for each product feature. This chart respects the filters in the sidebar.")
        if not df_filtered.empty:
            aspect_sentiment_df = calculate_aspect_sentiment(df_filtered)
            if not aspect_sentiment_df.empty:
                fig_aspect = px.bar(aspect_sentiment_df, 
                                    x='Average Sentiment', 
                                    y='Aspects', 
                                    orientation='h', 
                                    title='Average Sentiment by Aspect',
                                    color='Average Sentiment',
                                    color_continuous_scale=px.colors.sequential.RdBu,
                                    range_color=[1, 5])
                st.plotly_chart(fig_aspect, use_container_width=True)
            else:
                st.info("No specific aspects (like 'Camera' or 'Battery') were mentioned in the filtered reviews.")
        else:
            st.warning("No reviews to analyze for aspect sentiment.")
        
        st.divider()

        # --- 2. BRAND FEATURE: Show Complaint Clusters ---
        if show_clusters:
            st.subheader("🔥 Top Complaint Clusters")
            st.markdown("Common topics from all negative (1-2 star) and sarcastic reviews. *(This is based on the full dataset, not filters)*")
            with st.spinner("Clustering complaints..."):
                negative_reviews = df_original[(df_original['Rating'].isin([1, 2])) | (df_original.index.isin(sarcastic_reviews.index))].copy()
                cluster_df = get_complaint_clusters(negative_reviews)
                if isinstance(cluster_df, str):
                    st.warning(cluster_df)
                else:
                    st.dataframe(cluster_df)

        # --- Sarcasm/Mismatch ---
        if show_sarcasm:
            st.subheader("🚨 Potentially Sarcastic/Mismatch Reviews")
            st.markdown("Reviews where the user's **Rating** strongly disagrees with the AI's **Sentiment**. *(This is based on the full dataset)*")
            st.dataframe(sarcastic_reviews[['Product', 'Rating', 'Review', 'sentiment_label']])

    with tab3:
        st.header("Explore All Filtered Reviews")
        st.markdown("Use the checkboxes to see the raw data table for your filtered selection.")
        
        if st.checkbox("Show Filtered Review Data Table"):
            st.dataframe(df_filtered[['Product', 'Rating', 'Review', 'sentiment_label', 'Aspects']])
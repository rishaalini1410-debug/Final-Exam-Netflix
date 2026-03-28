from unittest import case

import streamlit as st
import pandas as pd

#Load Dataset
movie_df = pd.read_csv("movie_database.csv")
user_df = pd.read_csv("users.csv")
stream_activity_df = pd.read_csv("WatchHistory&Rating.csv")

#allow user login
credentials = dict(zip(user_df['user_id'], zip(user_df['password'], user_df['name'], user_df['role'])))


#Sidebar and User
st.sidebar.title("🎥🍿 Netflix")
st.sidebar.markdown("---")


#USER OR ADMIN LOGIN
user_login = st.sidebar.text_input("Enter ID:")
user_password = st.sidebar.text_input("Enter Password:", type="password")

if user_login and user_password:
    if user_login in credentials:
        stored_password, stored_username, stored_role = credentials[user_login]
        if user_password == stored_password:
            st.success(f"Welcome {stored_username}!")
            if stored_role.lower() == "admin":
                page = st.sidebar.radio("🛠️ Admin Actions", [
                    "💻 Manage Movie Database",
                    "📶 View Engagement Trends"
                ])
            else:
                page = st.sidebar.radio("👤 User Navigations", [
                    "🏠 Home Page",
                    "📱 Dashboard"
                ])

                if page == "🏠 Home Page":
                    st.title("Home Page")
                    st.divider()
                    st.subheader(" 🔎 Search Movie")
                    movie_name = st.text_input("Search by Movie Title")
                    all_genres = set()
                    for g in movie_df['Genre']:
                        for item in g.split(";"):
                            all_genres.add(item.strip())
                    genre_list = ["All"] + sorted(all_genres)
                    genre = st.selectbox("Select Genre", genre_list)

                    if movie_name or genre != "All":
                        filtered_df = movie_df.copy()
                        if movie_name:
                            filtered_df = filtered_df[filtered_df['Title'].str.contains(movie_name, case=False)]
                        if genre != "All":
                            filtered_df = filtered_df[filtered_df['Genre'].str.contains(genre, case=False)]

                        st.write("Search Results")
                        for i, row in filtered_df.iterrows():
                            st.write(f"**{row['Title']}** Genre:[{row['Genre']}] Year:[{row['Year']}] Rating: ⭐{row['Rating']}")

                            rating = st.slider(
                              f"Rate {row['Title']}",
                              1, 5, 3,
                              key=f"rating_{i}"
                            )

                            if st.button("Submit rating", key=f"btn_{i}"):
                                new_entry = pd.DataFrame({
                                    "user_id": ['user_id'],
                                    "title": [row['title']],
                                    "rating": [rating]
                                })

                                stream_activity_df = pd.concat([stream_activity_df, new_entry], ignore_index=True)
                                stream_activity_df.to_csv("WatchHistory&Rating.csv", index=False)
                                st.success(f"Thanks for rating {row['title']}!")
        else:
            st.error("Incorrect Password! Try Again!")
    else:
        st.warning("User not found.")


#---------------------------------------------------------
# Function to Recommend Top 3 Movie based on Watch History
#---------------------------------------------------------

def recommend_movie(user, movie_df, stream_activity_df):
    user_movie_history = stream_activity_df[stream_activity_df['user_id'] == user & (stream_activity_df['watched'] == 1)] # get movies with "1" indicating watched

    if user_movie_history.empty:
        return pd.DataFrame()

    watched_titles = user_movie_history['title'].tolist()
    watched_movies = movie_df[movie_df['title'].isin(watched_titles)] #get movies from the movie database
    genres = set()   #get genres of the movies watched by users
    for g in watched_movies['Genre']:
        for item in g.split(";"):
            genres.add(item.strip())
    suggest_candidates = movie_df[~movie_df['Title'].isin(watched_titles)]

    def match_genre(genre_str):
        movie_genres = [x.strip() for x in genre_str.split(";")]
        return any(g in genres for g in movie_genres)
    recommendation = suggest_candidates[suggest_candidates['Genre'].apply(match_genre)]

    recommendation = recommendation.sort_values(by='Rating', ascending=False)
    return recommendation.head(3)

#-------------------------------------
# Update Movies Average Rating
#-------------------------------------
def update_rating(user, title, rating, movie_df, stream_activity_df):
    existing = (
    (stream_activity_df['user_id'] == user) & (stream_activity_df['title'] == title)
    )
    if existing.any():
        stream_activity_df.loc[existing, 'rating'] = rating
        stream_activity_df.loc[existing, 'watched'] = 1
    else:
        new_entry = pd.DataFrame({
            "user_id": ['user_id'],
            "title": [title],
            "rating": [rating],
            "watched": [1]
        })
        stream_activity_df = pd.concat([stream_activity_df, new_entry], ignore_index=True)

        base_rating = movie_df.loc[movie_df['Title'] == title, 'rating'].values[0]
        movie_rating = stream_activity_df.loc[(stream_activity_df['title'] == title) & (stream_activity_df['watched'] == 1)]['rating']
        all_ratings = list(movie_rating) + [base_rating]
        final_avg_rating = sum(all_ratings)/len(all_ratings)
        movie_df.loc[movie_df['Title'] == title, 'Rating'] = round(final_avg_rating, 2)

        return movie_df, stream_activity_df
        
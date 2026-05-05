import psycopg2
from config.db_config import DB_CONFIG
import math

conn = psycopg2.connect(**DB_CONFIG)
cur = conn.cursor()

def load_ratings():
    cur.execute("SELECT * FROM ratings;")
    rows = cur.fetchall()
    return rows

def load_items():
    cur.execute("SELECT id, title, genre, year, popularity FROM items;")
    rows = cur.fetchall()

    items = {}

    for row in rows:
        item_id = row[0]

        items[item_id] = {
            "title": row[1],
            "genre": row[2],
            "year": row[3],
            "popularity": row[4]
        }

    return items

def build_user_item_matrix(ratings):

    matrix = {}

    for row in ratings:
        rating_id = row[0]
        user_id = row[1]
        item_id = row[2]
        rating = row[3]

        if user_id not in matrix:
            matrix[user_id] = {}

        matrix[user_id][item_id] = rating

    return matrix


def cosine_similarity(user_a, user_b):

    common_items = []

    for item_id in user_a:
        if item_id in user_b:
            common_items.append(item_id)

    if len(common_items) == 0:
        return 0

    dot = 0
    norm_a = 0
    norm_b = 0

    for item_id in common_items:
        a = user_a[item_id]
        b = user_b[item_id]

        dot += a * b
        norm_a += a * a
        norm_b += b * b

    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


def find_similar_users(user_id, matrix):
    target_user = matrix[user_id]  # берём целевого пользователя
    similarities = [] # список результатов

    for other_user_id in matrix:       # перебор всех пользователей
        if other_user_id == user_id:
            continue

        sim = cosine_similarity(target_user, matrix[other_user_id])  # считаем похожесть

        similarities.append((other_user_id, sim))

    similarities.sort(key=lambda x: x[1], reverse=True) # Сортировка схожести, сначлаа самые похожие

    return similarities


def build_user_genre_profile(user_id, matrix, items):
    profile = {}

    for item_id, rating in matrix[user_id].items():
        genre = items[item_id]["genre"]

        if genre not in profile:
            profile[genre] = 0

        profile[genre] += rating

    return profile


def get_content_score(item_id, genre_profile, items):
    genre = items[item_id]["genre"]

    if genre in genre_profile:
        return genre_profile[genre]

    return 0



def get_recommendations(user_id, top_n=5):
     ratings = load_ratings()
     matrix = build_user_item_matrix(ratings)

     target_items = matrix[user_id]

     similar_users = find_similar_users(user_id, matrix)

     scores = {}

     for other_user_id, sim in similar_users:
        other_items = matrix[other_user_id]

        for item_id, rating in other_items.items():

            if item_id in target_items:
                continue

            if item_id not in scores:
                scores[item_id] = 0

            scores[item_id] += rating * sim

     recommendations = sorted(
        scores.items(),
        key=lambda x: x[1],
        reverse=True
     )

     items = load_items()

     genre_profile = build_user_genre_profile(user_id, matrix, items)

     final_recommendations = []

     for item_id, collaborative in recommendations[:top_n]:
        movie = items[item_id]

        content = get_content_score(item_id, genre_profile, items)
        popularity = movie["popularity"]

        final_score = (
           0.70 * collaborative +
           0.20 * content +
           0.10 * popularity
      )

        reason = "Liked by similar users"

        if content > 0:
            reason += " + matches your favorite genres"

        if popularity >= 9:
            reason += " + popular movie"

        final_recommendations.append({
            "id": item_id,
            "title": movie["title"],
            "genre": movie["genre"],
            "year": movie["year"],
            "score": round(final_score, 2),
            "reason": reason
        })
 
     return final_recommendations



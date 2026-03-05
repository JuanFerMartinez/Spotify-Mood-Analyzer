FEATURE_COLUMNS = [
    "tempo",
    "valence",
    "energy",
    "danceability",
    "acousticness",
    "instrumentalness",
    "liveness",
    "speechiness",
]

DATASET_COLUMNS = [
    "track_id",
    "track_name",
    "artist_name",
    "popularity",
    *FEATURE_COLUMNS,
    "mood",
]


import os
import pickle
from django.shortcuts import render
from django.conf import settings
from django.http import JsonResponse

# Path to your pickles folder (relative to BASE_DIR)
PICKLE_DIR = os.path.join(settings.BASE_DIR, "models")

# Load artifacts at import time so they persist for server lifetime
try:
    df = pickle.load(open(os.path.join(PICKLE_DIR, "movies.pkl"), "rb"))
    similarity = pickle.load(open(os.path.join(PICKLE_DIR, "similarity.pkl"), "rb"))
except Exception as e:
    # If loading fails, provide helpful error in views
    df = None
    similarity = None
    load_error = str(e)
else:
    load_error = None

def index(request):
    """Home page with search form and a few sample titles for convenience."""
    sample_titles = []
    if df is not None:
        sample_titles = list(df['title'].sample(8).values)  # random sample of 8 titles
    context = {"load_error": load_error, "sample_titles": sample_titles}
    return render(request, "recommender/index.html", context)

def recommend_view(request):
    """
    AJAX endpoint or form submission: expects 'title' POST or GET param.
    Returns top 5 recommended titles.
    """
    if df is None or similarity is None:
        return JsonResponse({"error": "Model artifacts not loaded. " + (load_error or "")}, status=500)

    title = request.GET.get("title") or request.POST.get("title")
    if not title:
        return JsonResponse({"error": "No title provided."}, status=400)

    # basic exact-match lookup (case-sensitive titles in dataset). Try case-insensitive fallback.
    matches = df[df['title'].str.lower() == title.strip().lower()]
    if matches.empty:
        # try fuzzy-ish contains fallback
        candidates = df[df['title'].str.lower().str.contains(title.strip().lower())]
        if not candidates.empty:
            idx = candidates.index[0]
        else:
            return JsonResponse({"error": f"Movie '{title}' not found in dataset."}, status=404)
    else:
        idx = matches.index[0]

    # compute distances and get top 5
    distances = list(enumerate(similarity[idx]))
    distances = sorted(distances, key=lambda x: x[1], reverse=True)[1:6]
    recommendations = [{"title": df.iloc[i[0]]['title'], "score": float(i[1])} for i in distances]

    return JsonResponse({"input": df.iloc[idx]['title'], "recommendations": recommendations})

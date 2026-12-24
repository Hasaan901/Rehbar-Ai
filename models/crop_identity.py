"""Single source for persisted recommendation crop IDs and English names."""
CROP_IDENTITIES = {
    "wheat": "Wheat", "chickpea": "Chickpea", "mustard": "Mustard",
    "rice": "Rice", "maize": "Maize", "mung_bean": "Mung bean",
}
RECOMMENDATION_CROP_IDS = tuple(CROP_IDENTITIES)
FARM_CONTEXT_CROPS = {
    "fallow": "Fallow / No previous crop", "other": "Other", "unknown": "Unknown",
}

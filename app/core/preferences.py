import os
import json

PREFS_PATH = os.path.join(os.path.expanduser("~"), ".aandc_graphgen_prefs.json")

def save_preferences(prefs):
    try:
        with open(PREFS_PATH, "w", encoding="utf-8") as f:
            json.dump(prefs, f)
    except Exception:
        pass  # Non bloquant

def load_preferences():
    try:
        if os.path.exists(PREFS_PATH):
            with open(PREFS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}

# ----- AJOUTS POUR GÉRER L'ÉTAT DES FENÊTRES -----
def save_window_state(widget, prefs_key="window_state"):
    """Sauvegarde l'état et la géométrie de la fenêtre PyQt."""
    prefs = load_preferences()
    try:
        prefs[prefs_key] = {
            "state": int(widget.windowState()),
            "geometry": bytes(widget.saveGeometry()).hex()
        }
        save_preferences(prefs)
    except Exception:
        pass

def restore_window_state(widget, prefs_key="window_state"):
    """Restaure l'état et la géométrie de la fenêtre PyQt."""
    prefs = load_preferences()
    st = prefs.get(prefs_key, {})
    if "state" in st and "geometry" in st:
        try:
            widget.restoreGeometry(bytes.fromhex(st["geometry"]))
            widget.setWindowState(int(st["state"]))
        except Exception:
            pass

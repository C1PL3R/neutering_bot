import random

SUCCESS_EFFECT_IDS = {
    "fire": "5104841245755180586",
    "like": "5107584321108051014",
    "heart": "5159385139981059251",
    "confetti": "5046509860389126442",
}

FAIL_EFFECT_IDS = {
    "dislike": "5104858069142078462",
    "poop": "5046589136895476101",
}

def get_random_success_effect():
    """
    Повертає випадковий успішний ефект

    Args:
        None

    Returns:
        str: ID ефекту
    """
    
    return random.choice(list(SUCCESS_EFFECT_IDS.values()))

def get_random_fail_effect():
    """
    Повертає випадковий неуспішний ефект

    Args:
        None

    Returns:
        str: ID ефекту
    """

    return random.choice(list(FAIL_EFFECT_IDS.values()))

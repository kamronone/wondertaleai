"""Local relevance bonus for unambiguous, curated story events."""

# Index order matches the immutable SCENES catalog. These terms never enter
# provider prompts. The legacy personal-character plan does not use them.
ANCHORS = (
    ("flowering path", "тропинка", "yo'l"),
    ("lantern", "фонар", "chiroq"),
    ("bird", "птиц", "qush"),
    ("bridge", "мост", "ko'prik"),
    ("library", "библиот", "kutubxona"),
    ("picnic", "пикник", "sayl"),
    ("butterfly", "бабоч", "kapalak"),
    ("star", "звезд", "yulduz"),
    ("orchard", "fruit garden", "фруктовый сад", "mevali bog'"),
    ("map", "карт", "xarita"),
    ("waterfall", "водопад", "sharshara"),
    ("tortoise", "черепах", "toshbaqa"),
    ("locked gate", "закрытые ворота", "qulflangan darvoza"),
    ("puzzle", "загад", "topishmoq", "jumboq"),
    ("built bridge", "построили мост", "ko'prik qurdilar"),
    ("bell", "колокол", "qo'ng'iroq"),
    ("mural", "роспись", "devoriy rasm"),
    ("sunlit gate", "солнечные ворота", "quyoshli darvoza"),
    ("celebration", "праздник", "bayram"),
    ("returned home", "вернулся домой", "вернулась домой", "uyga qaytdi"),
)


def anchor_bonus(tokens, scene_index, tokenize):
    """Count a specific event once; normalize with the existing tokenizer.

    A multiword anchor requires all its words, not their adjacency or order.
    This is a relevance heuristic, not a semantic or safety classifier.
    """
    best = 0
    for anchor in ANCHORS[scene_index]:
        terms = tokenize(anchor)
        if terms and all(any(word == term or (len(term) >= 4 and word.startswith(term))
                             for word in tokens) for term in terms):
            # A specific action (building a bridge) outranks its generic object.
            best = max(best, 80 if len(terms) > 1 else 40)
    return best

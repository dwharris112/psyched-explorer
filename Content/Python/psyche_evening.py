"""Light that a story brings: an afternoon whose shadows stand still, and an evening. psyche_logic.py works out the light of the
transformation and then calls tint, which bends it. The numbers belong to psyche_quest.py.
"""


def tint(b):
    # In the eternal afternoon the shadows come to rest at their trees and stay there.
    b.set("ShadowDrift", b.mul(b.get("ShadowDrift"), b.sub(1.0, b.get("Still"))))

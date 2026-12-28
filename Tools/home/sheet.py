"""Where every little picture lies on T_HomeArt, in pixels: x, y, width, height."""
SIZE = 2048
PLACES = {
    "rug": (0, 0, 640, 448), "rug_small": (640, 0, 384, 224), "blanket": (1024, 0, 512, 640), "map": (1536, 0, 512, 384),
    "cork": (0, 448, 640, 448), "calendar": (640, 224, 192, 256), "clock": (832, 224, 192, 192), "journal": (640, 480, 384, 512),
    "sketch1": (1536, 384, 240, 300), "sketch2": (1780, 384, 240, 300), "sketch3": (1536, 688, 240, 300), "sketch4": (1780, 688, 240, 300),
    "note1": (1024, 640, 160, 200), "note2": (1188, 640, 160, 200), "note3": (1352, 640, 160, 200), "note4": (1024, 844, 160, 200), "note5": (1188, 844, 160, 200), "note6": (1352, 844, 160, 200),
    "towel": (832, 416, 96, 64), "page": (0, 896, 384, 288), "leaf1": (384, 896, 160, 128), "leaf2": (544, 896, 96, 128),
    "linen": (0, 1184, 512, 512), "quilt_back": (512, 1184, 256, 256), "curtain": (768, 1184, 256, 512), "label": (384, 1024, 128, 64), "label2": (512, 1024, 128, 64), "label3": (384, 1088, 128, 64),
    "sign": (1024, 1184, 256, 96),
    "souvenir": (1536, 992, 256, 256),
}


def at(name, flip=False, inset=2):
    """u0, v0, u1, v1 of a picture. v counts down from the top edge, as Unreal does."""
    x, y, w, h = PLACES[name]
    box = ((x + inset) / SIZE, (y + inset) / SIZE, (x + w - inset) / SIZE, (y + h - inset) / SIZE)
    return (box[0], box[3], box[2], box[1]) if flip else box

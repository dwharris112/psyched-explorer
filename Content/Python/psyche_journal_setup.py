"""The journal's own material. psyche_setup.py calls it."""
import unreal

import psyche_home_setup
import psyche_journal
import psyche_setup as s


def make_materials(books, look):
    text = psyche_journal.shader_text(s.shader("JournalColor.hlsl"))
    recipe = s.recipe(make_materials, "JournalColor.hlsl", "JournalOffset.hlsl", "PsycheCommon.hlsl") + s.psyche_parts.digest(text, s.inspect.getsource(psyche_home_setup.in_view))
    journal, g = s.new_material("M_PsycheJournal", books, True, recipe)
    if not g:
        return
    rest = g.interpolate(g.simple(unreal.MaterialExpressionPreSkinnedPosition))
    inputs = {
        "UV0": g.uv(0), "Where": g.uv(1), "Art": g.uv(2), "Look": g.uv(3), "VColor": g.tint(), "Along": g.custom("Across the book", "return RestPos.x / 20.0;", {"RestPos": rest}, 4, 1),
        "HatchTex": g.texture("HatchTex", "T_InkCloth"), "ArtTex": g.texture("ArtTex", "T_HomeArt"), "WordsTex": g.texture("WordsTex", "T_Words"),
        **{name: g.texture(name, asset) for name, asset in psyche_journal.pictures().items()}, "PageBlur": g.scalar("PageBlur", 0.5), **g.values("SunTint", "PlayerPos", "Facing", *psyche_journal.shader_values()),
    }
    s.finish(journal, g.custom("Journal colour", text, inputs, 5), psyche_home_setup.in_view(g, "Journal in her hands", "JournalOffset.hlsl"))

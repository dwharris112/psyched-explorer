"""Unreal runs this file every time the editor opens. It makes the project's assets if any are missing."""
import unreal

_handle = None


def _when_ready(_delta):
    global _handle
    if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
        return
    unreal.unregister_slate_post_tick_callback(_handle)
    import psyche_setup
    psyche_setup.ensure()


if "-run=" not in unreal.SystemLibrary.get_command_line().lower():
    _handle = unreal.register_slate_post_tick_callback(_when_ready)
